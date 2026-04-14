from __future__ import annotations

import time

import cv2
import cv2.aruco as aruco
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

DEFAULT_CALIBRATION_POINTS = [
    [0, 170, 10, 0],
    [0, 160, 20, 0],
    [0, 170, 10, 0],
    [-10, 180, 15, 0],
    [-10, 190, 0, 0],
    [-10, 200, 10, 0],
    [-10, 230, -5, 0],
    [-20, 230, 0, 0],
    [-20, 250, 70, 0],
    [10, 180, 20, 0],
    [30, 170, 10, 0],
    [60, 160, 0, 0],
    [40, 170, -5, 0],
    [5, 180, 0, 0],
    [-15, 180, 10, 0],
    [-25, 180, 10, 0],
    [-35, 180, 0, 0],
    [-50, 180, 10, 0],
    [120, 240, 0, 0],
    [125, 230, 10, 0],
    [110, 220, 0, 0],
    [100, 200, 5, 0],
    [90, 180, -10, 0],
    [70, 160, 0, 0],
    [80, 150, -15, 0],
    [60, 250, -10, 0],
    [50, 240, 0, 0],
    [40, 230, 5, 0],
    [30, 220, 10, 0],
    [10, 210, 20, 0],
    [0, 200, -10, 0],
    [0, 180, 0, 0],
    [0, 180, 10, 0],
    [-10, 170, 10, 0],
    [-20, 200, 10, 0],
    [-30, 210, -5, 0],
    [-30, 220, -10, 0],
    [-30, 240, -5, 0],
    [-40, 250, -5, 0],
    [-50, 250, -10, 0],
    [-60, 250, -5, 0],
    [-70, 240, -10, 0],
    [-80, 230, 0, 0],
    [-90, 230, -15, 0],
    [-100, 210, -15, 0],
    [-110, 200, 0, 0],
    [-120, 190, -15, 0],
    [-120, 240, 0, 0],
    [-30, 180, 10, 0],
    [-20, 170, 20, 0],
    [-10, 180, 0, 0],
    [0, 180, 10, 0],
]


class CameraRobotCalibrator:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.device = initialize_openni(config.openni_redist)
        self.depth_stream = configure_depth_stream(
            self.device,
            config.depth_width,
            config.depth_height,
            config.depth_fps,
        )
        self.capture = cv2.VideoCapture(config.camera_index)
        self.dictionary = aruco.getPredefinedDictionary(aruco.DICT_7X7_100)
        self.parameters = aruco.DetectorParameters()

    def close(self) -> None:
        self.capture.release()
        self.device.close()
        unload_openni()
        cv2.destroyAllWindows()

    def get_aruco_center(self, calibrating: bool = True) -> tuple[np.ndarray, list[float] | None]:
        depth_image = read_depth_frame(self.depth_stream)
        depth_colormap = create_depth_colormap(depth_image)
        ok, frame = self.capture.read()
        if not ok:
            raise RuntimeError("Failed to read from RGB camera.")

        color_image = cv2.resize(frame, (self.config.depth_width, self.config.depth_height))
        color_image = cv2.flip(color_image, 1)
        cv2.putText(color_image, "Status: Calibrating", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        intr_matrix = np.array(
            [
                [self.config.fx, 0, self.config.cx],
                [0, self.config.fy, self.config.cy],
                [0, 0, 1],
            ]
        )
        intr_coeffs = np.array([0, 0, 0, 0, 0], dtype=np.float64).reshape(1, -1)
        corners, ids, _ = aruco.detectMarkers(color_image, self.dictionary, parameters=self.parameters)
        center = None

        if ids is not None and len(corners) > 0:
            rvec, tvec, _ = aruco.estimatePoseSingleMarkers(corners, 0.05, intr_matrix, intr_coeffs)
            aruco.drawDetectedMarkers(color_image, corners)
            cv2.drawFrameAxes(color_image, intr_matrix, intr_coeffs, rvec, tvec, 0.05)

            for corner in corners:
                if calibrating:
                    x = (corner[0][0][0] + corner[0][3][0]) / 2
                    y = (corner[0][0][1] + corner[0][3][1]) / 2
                else:
                    x = (corner[0][0][0] + corner[0][2][0]) / 2
                    y = (corner[0][0][1] + corner[0][2][1]) / 2

                cv2.circle(color_image, (int(x), int(y)), 3, (0, 0, 255), -1)
                x_cam, y_cam, z_cam = convert_depth_to_xyz(
                    int(x),
                    int(y),
                    depth_image[int(y), int(x)],
                    self.config.fx,
                    self.config.fy,
                    self.config.cx,
                    self.config.cy,
                )
                cv2.putText(color_image, f"x: {x_cam:.3f}mm", (int(x) + 50, int(y)), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(color_image, f"y: {y_cam:.3f}mm", (int(x) + 50, int(y) + 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(color_image, f"z: {z_cam:.3f}mm", (int(x) + 50, int(y) + 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                center = [x_cam, y_cam, z_cam]
                break

        cv2.imshow("image", color_image)
        cv2.imshow("depth", depth_colormap)
        cv2.waitKey(1)
        return color_image, center

    def run_calibration(self, controller: SerialArmController) -> tuple[np.ndarray, np.ndarray]:
        self.config.image_to_arm_path.parent.mkdir(parents=True, exist_ok=True)

        arm_coordinates = np.column_stack(
            (np.array(DEFAULT_CALIBRATION_POINTS)[:, 0:3], np.ones(len(DEFAULT_CALIBRATION_POINTS)))
        ).T
        centers = np.ones(arm_coordinates.shape)

        print("Please put the ArUco marker on the robot end effector.")
        time.sleep(30)

        for index, point in enumerate(DEFAULT_CALIBRATION_POINTS):
            print(f"Moving robot to calibration point {index}: {point[:3]}")
            controller.send_gcode(f"G1 X{point[0]} Y{point[1]} Z{point[2]}")
            time.sleep(0.5)
            arm_coordinates.T[index][1] = arm_coordinates.T[index][1] + 35
            _, center = self.get_aruco_center()
            time.sleep(0.5)
            if center is None:
                print("No ArUco marker detected, skipping point.")
                continue
            centers[0:3, index] = center
            time.sleep(1)

        image_to_arm = np.dot(arm_coordinates, np.linalg.pinv(centers))
        arm_to_image = np.linalg.pinv(image_to_arm)
        np.save(self.config.image_to_arm_path, image_to_arm)
        np.save(self.config.arm_to_image_path, arm_to_image)
        return image_to_arm, arm_to_image

    def run_recognition(self, controller: SerialArmController) -> None:
        if not self.config.image_to_arm_path.exists():
            raise FileNotFoundError(f"Transform matrix not found: {self.config.image_to_arm_path}")
        image_to_arm = np.load(self.config.image_to_arm_path)
        time.sleep(3)

        while True:
            images, center = self.get_aruco_center(calibrating=False)
            if center is None:
                continue

            cv2.imwrite("save.jpg", images)
            image_position = np.ones(4)
            image_position[0:3] = center
            arm_position = np.dot(image_to_arm, np.array(image_position))
            print(arm_position)
            user_input = input("输入 q 跳过本次抓取，直接回到检测: ")
            if user_input == "q":
                time.sleep(3)
                continue

            controller.send_gcode(f"G1 X{arm_position[0]} Y{arm_position[1]} Z{arm_position[2] + 20}")
            controller.send_gcode("G1 X0 Y185 Z160")
            time.sleep(5)


def run_calibration_workflow(config: AppConfig) -> None:
    controller = SerialArmController(config.serial_port, baudrate=config.baudrate, timeout=config.serial_timeout)
    calibrator = CameraRobotCalibrator(config)
    try:
        controller.send_gcode("G28")
        calibrator.run_calibration(controller)
    finally:
        calibrator.close()
        controller.close()


def run_legacy_calibration_script(config: AppConfig) -> None:
    controller = SerialArmController(config.serial_port, baudrate=config.baudrate, timeout=config.serial_timeout)
    calibrator = CameraRobotCalibrator(config)
    try:
        controller.send_gcode("G28")
        if not config.image_to_arm_path.exists() or not config.arm_to_image_path.exists():
            calibrator.run_calibration(controller)
        calibrator.run_recognition(controller)
    finally:
        calibrator.close()
        controller.close()
