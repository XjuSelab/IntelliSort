from __future__ import annotations

from typing import Any

import numpy as np


def _import_openni() -> tuple[Any, Any]:
    from openni import _openni2 as c_api
    from openni import openni2

    return openni2, c_api


def initialize_openni(redist_path: str | None = None):
    openni2, _ = _import_openni()
    if redist_path:
        openni2.initialize(redist_path)
    else:
        openni2.initialize()
    return openni2.Device.open_any()


def unload_openni() -> None:
    openni2, _ = _import_openni()
    openni2.unload()


def configure_depth_stream(device, width: int, height: int, fps: int):
    _, c_api = _import_openni()
    depth_stream = device.create_depth_stream()
    depth_stream.set_video_mode(
        c_api.OniVideoMode(
            pixelFormat=c_api.OniPixelFormat.ONI_PIXEL_FORMAT_DEPTH_1_MM,
            resolutionX=width,
            resolutionY=height,
            fps=fps,
        )
    )
    depth_stream.start()
    return depth_stream


def convert_depth_to_xyz(
    u: int,
    v: int,
    depth_value: float,
    fx: float,
    fy: float,
    cx: float,
    cy: float,
    *,
    depth_scale: float = 1.0,
) -> tuple[float, float, float]:
    z = float(depth_value) * depth_scale
    x = float((u - cx) * z) / fx
    y = float((v - cy) * z) / fy
    return x, -y, z


def read_depth_frame(depth_stream) -> np.ndarray:
    frame = depth_stream.read_frame()
    frame_data = frame.get_buffer_as_uint16()
    return np.ndarray((frame.height, frame.width), dtype=np.uint16, buffer=frame_data)


def create_depth_colormap(depth_image: np.ndarray, alpha: float = 0.17, kernel_size: int = 5) -> np.ndarray:
    import cv2

    dim_gray = cv2.convertScaleAbs(depth_image, alpha=alpha)
    dim_gray = cv2.medianBlur(dim_gray, kernel_size)
    return cv2.applyColorMap(dim_gray, cv2.COLORMAP_JET)
