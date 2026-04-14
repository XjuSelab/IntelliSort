from __future__ import annotations

import time

import cv2
import cv2.aruco as aruco

from ..config import AppConfig
from ..vision.openni_camera import (
    configure_depth_stream,
    convert_depth_to_xyz,
    create_depth_colormap,
    initialize_openni,
    read_depth_frame,
    unload_openni,
)


def run_depth_aruco_viewer(config: AppConfig) -> None:
    device = initialize_openni(config.openni_redist)
    depth_stream = configure_depth_stream(device, config.depth_width, config.depth_height, config.depth_fps)
    capture = cv2.VideoCapture(config.camera_index)
    cv2.namedWindow("depth")
    cv2.namedWindow("color")

    def mouse_callback(event, x, y, flags, param):
        del flags, param
        if event == cv2.EVENT_LBUTTONDBLCLK:
            print(x, y, depth_image[y, x])
            print(
                "三维坐标：",
                convert_depth_to_xyz(
                    x,
                    y,
                    depth_image[y, x],
                    config.fx,
                    config.fy,
                    config.cx,
                    config.cy,
                    depth_scale=0.1,
                ),
            )

    cv2.setMouseCallback("color", mouse_callback)
    aruco_dict = aruco.getPredefinedDictionary(aruco.DICT_7X7_100)
    parameters = aruco.DetectorParameters()
    fps = 0.0

    try:
        while True:
            started_at = time.time()
            depth_image = read_depth_frame(depth_stream)
            depth_colormap = create_depth_colormap(depth_image)

            ok, color_frame = capture.read()
            if not ok:
                raise RuntimeError("Failed to read from RGB camera.")

            color_frame = cv2.resize(color_frame, (config.depth_width, config.depth_height))
            color_frame = cv2.flip(color_frame, 1)
            gray = cv2.cvtColor(color_frame, cv2.COLOR_BGR2GRAY)
            detector = aruco.ArucoDetector(aruco_dict, parameters)
            corners, ids, _ = detector.detectMarkers(gray)
            if len(corners) > 0:
                aruco.drawDetectedMarkers(color_frame, corners, ids)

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
            cv2.imshow("color", color_frame)
            cv2.imshow("depth", depth_colormap)

            if cv2.waitKey(10) & 0xFF == ord("q"):
                break
    finally:
        capture.release()
        device.close()
        unload_openni()
        cv2.destroyAllWindows()
