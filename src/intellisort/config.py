from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_str(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


@dataclass(slots=True)
class AppConfig:
    model_path: Path
    serial_port: str
    camera_index: int
    openni_redist: str | None
    image_to_arm_path: Path
    arm_to_image_path: Path
    baudrate: int
    serial_timeout: float
    depth_width: int
    depth_height: int
    depth_fps: int
    fx: float
    fy: float
    cx: float
    cy: float
    confidence_threshold: float

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            model_path=Path(_env_str("INTELLISORT_MODEL_PATH", "best.pt")),
            serial_port=_env_str("INTELLISORT_SERIAL_PORT", "/dev/ttyUSB0") or "/dev/ttyUSB0",
            camera_index=_env_int("INTELLISORT_CAMERA_INDEX", 0),
            openni_redist=_env_str("INTELLISORT_OPENNI_REDIST"),
            image_to_arm_path=Path(_env_str("INTELLISORT_IMAGE_TO_ARM", "save_parms/image_to_arm.npy")),
            arm_to_image_path=Path(_env_str("INTELLISORT_ARM_TO_IMAGE", "save_parms/arm_to_image.npy")),
            baudrate=_env_int("INTELLISORT_BAUDRATE", 115200),
            serial_timeout=_env_float("INTELLISORT_SERIAL_TIMEOUT", 1.0),
            depth_width=_env_int("INTELLISORT_DEPTH_WIDTH", 640),
            depth_height=_env_int("INTELLISORT_DEPTH_HEIGHT", 400),
            depth_fps=_env_int("INTELLISORT_DEPTH_FPS", 30),
            fx=_env_float("INTELLISORT_FX", 524.382751),
            fy=_env_float("INTELLISORT_FY", 524.382751),
            cx=_env_float("INTELLISORT_CX", 324.768829),
            cy=_env_float("INTELLISORT_CY", 212.350189),
            confidence_threshold=_env_float("INTELLISORT_CONFIDENCE", 0.62),
        )
