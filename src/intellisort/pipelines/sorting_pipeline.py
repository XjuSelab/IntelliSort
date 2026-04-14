from __future__ import annotations

import ctypes
import multiprocessing
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..config import AppConfig
from ..robot.serial_arm_controller import SerialArmController
from ..vision.openni_camera import (
    configure_depth_stream,
    convert_depth_to_xyz,
    create_depth_colormap,
    initialize_openni,
    read_depth_frame,
    unload_openni,
)

WASTE_CATEGORY_MAP = {
    "plastic bottle": 0,
    "glass bottle": 0,
    "mask": 1,
    "gauze": 1,
    "injector": 2,
}


@dataclass(slots=True)
class DetectionTarget:
    confidence: float
    pixel_x: int
    pixel_y: int
    category_id: int
    label: str
    camera_xyz: tuple[float, float, float]


def _ensure_model_exists(model_path: Path) -> None:
    if not model_path.exists():
        raise FileNotFoundError(f"Model not found: {model_path}")


def select_highest_confidence_detection(
    result_rows: list[list[float]],
    class_names: dict[int, str],
    depth_image: np.ndarray,
    config: AppConfig,
) -> DetectionTarget | None:
    best_target: DetectionTarget | None = None
    for row in result_rows:
        xmin = int(row[0])
        ymin = int(row[1])
        xmax = int(row[2])
        ymax = int(row[3])
        confidence = float(row[4])
        class_index = int(row[5])
        label = class_names[class_index]
        if label not in WASTE_CATEGORY_MAP:
            continue

        pixel_x = int((xmax - xmin) / 2 + xmin)
        pixel_y = int((ymax - ymin) / 2 + ymin)
        if pixel_y >= depth_image.shape[0] or pixel_x >= depth_image.shape[1]:
            continue

        camera_xyz = convert_depth_to_xyz(
            pixel_x,
            pixel_y,
            depth_image[pixel_y, pixel_x],
            config.fx,
            config.fy,
            config.cx,
            config.cy,
        )
        target = DetectionTarget(
            confidence=confidence,
            pixel_x=pixel_x,
            pixel_y=pixel_y,
            category_id=WASTE_CATEGORY_MAP[label],
            label=label,
            camera_xyz=camera_xyz,
        )
        if best_target is None or target.confidence > best_target.confidence:
            best_target = target
    return best_target


def run_sorting_vision_loop(center_point_queue, robot_status, config: AppConfig) -> None:
    import cv2
    from ultralytics import YOLO

    _ensure_model_exists(config.model_path)
    model = YOLO(str(config.model_path))
    device = initialize_openni(config.openni_redist)
    depth_stream = configure_depth_stream(device, config.depth_width, config.depth_height, config.depth_fps)
    color_capture = cv2.VideoCapture(config.camera_index)
    fps = 0.0

    cv2.namedWindow("color")
    cv2.namedWindow("depth")

    try:
        while True:
            started_at = time.time()
            depth_image = read_depth_frame(depth_stream)
            depth_colormap = create_depth_colormap(depth_image)

            ok, color_frame = color_capture.read()
            if not ok:
                raise RuntimeError("Failed to read from RGB camera.")

            color_frame = cv2.resize(color_frame, (config.depth_width, config.depth_height))
            color_frame = cv2.flip(color_frame, 1)
            results = model.predict(
                source=color_frame,
                save=False,
                conf=config.confidence_threshold,
                verbose=False,
            )
            result_rows = results[0].boxes.data.tolist()
            target = select_highest_confidence_detection(result_rows, model.names, depth_image, config)

            for row in result_rows:
                xmin = int(row[0])
                ymin = int(row[1])
                xmax = int(row[2])
                ymax = int(row[3])
                class_index = int(row[5])
                label = model.names[class_index]
                cv2.rectangle(color_frame, (xmin, ymin), (xmax, ymax), (0, 255, 0), 2)
                cv2.putText(
                    color_frame,
                    label,
                    (xmin, ymin + 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2,
                )

            if target is not None:
                x_cam, y_cam, z_cam = target.camera_xyz
                cv2.circle(color_frame, (target.pixel_x, target.pixel_y), 3, (0, 0, 255), -1)
                cv2.putText(color_frame, f"x: {x_cam:.3f}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(color_frame, f"y: {y_cam:.3f}", (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                cv2.putText(color_frame, f"z: {z_cam:.3f}", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

                if robot_status.value == 0 and target.confidence > 0.25:
                    center_point_queue.put([x_cam, y_cam, z_cam, target.category_id])
                    robot_status.value = 1

            fps = (fps + (1.0 / max(time.time() - started_at, 1e-6))) / 2
            cv2.putText(
                depth_colormap,
                f"fps= {fps:.2f}",
                (0, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2,
            )
            status_text = "Status: Searching" if robot_status.value == 0 else "Status: Running"
            status_color = (0, 255, 0) if robot_status.value == 0 else (0, 0, 255)
            cv2.putText(color_frame, status_text, (360, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)

            cv2.imshow("color", color_frame)
            cv2.imshow("depth", depth_colormap)
            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        color_capture.release()
        device.close()
        unload_openni()
        cv2.destroyAllWindows()


def run_robot_grasp_loop(center_point_queue, robot_status, config: AppConfig) -> None:
    if not config.image_to_arm_path.exists():
        raise FileNotFoundError(f"Transform matrix not found: {config.image_to_arm_path}")

    image_to_arm = np.load(config.image_to_arm_path)
    controller = SerialArmController(config.serial_port, baudrate=config.baudrate, timeout=config.serial_timeout)
    controller.send_gcode("G28")

    try:
        while True:
            if not robot_status.value:
                time.sleep(3)
                continue

            center_point = center_point_queue.get()
            image_position = np.ones(4)
            image_position[0:3] = center_point[0:3]
            arm_position = np.dot(image_to_arm, np.array(image_position))

            controller.send_gcode("G1 X0 Y185 Z160")
            controller.send_gcode(f"G1 X{arm_position[0]} Y{arm_position[1]} Z{arm_position[2] + 80}")
            controller.send_gcode(f"G1 X{arm_position[0]} Y{arm_position[1]} Z{arm_position[2] - 25}")
            controller.send_gcode("M5")
            time.sleep(5)
            controller.send_gcode(f"G1 X{arm_position[0]} Y{arm_position[1]} Z{arm_position[2] + 80}")

            if center_point[3] == 0:
                controller.send_gcode("G1 X170 Y0 Z160")
            elif center_point[3] == 1:
                controller.send_gcode("G1 X170 Y120 Z160")
            elif center_point[3] == 2:
                controller.send_gcode("G1 X-170 Y30 Z160")

            controller.send_gcode("M3")
            time.sleep(4)
            robot_status.value = 0
    finally:
        controller.close()


def run_sorting_pipeline(config: AppConfig) -> None:
    center_point_queue = multiprocessing.Queue()
    robot_status = multiprocessing.Value(ctypes.c_int8, 0)
    process = multiprocessing.Process(target=run_sorting_vision_loop, args=(center_point_queue, robot_status, config))
    process.start()
    try:
        run_robot_grasp_loop(center_point_queue, robot_status, config)
    finally:
        process.join()


def run_yolo_detection_demo(model_path: Path, camera_index: int, confidence_threshold: float) -> None:
    import cv2
    from ultralytics import YOLO

    _ensure_model_exists(model_path)
    model = YOLO(str(model_path))
    capture = cv2.VideoCapture(camera_index)

    while capture.isOpened():
        loop_start = cv2.getTickCount()
        success, frame = capture.read()
        if not success:
            break

        results = model.predict(source=frame, conf=confidence_threshold, verbose=False)
        annotated_frame = results[0].plot()
        elapsed = (cv2.getTickCount() - loop_start) / cv2.getTickFrequency()
        fps = 1 / elapsed if elapsed > 0 else 0.0
        cv2.putText(
            annotated_frame,
            f"FPS: {fps:.2f}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2,
        )
        cv2.imshow("img", annotated_frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    capture.release()
    cv2.destroyAllWindows()
