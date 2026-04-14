from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.config import AppConfig
from intellisort.pipelines.camera_robot_calibration import (
    CameraRobotCalibrator as Calibration,
    run_legacy_calibration_script,
)
from intellisort.robot.serial_arm_controller import SerialArmController as Ser
from intellisort.vision.openni_camera import configure_depth_stream, initialize_openni


def main() -> None:
    run_legacy_calibration_script(AppConfig.from_env())


if __name__ == "__main__":
    main()
