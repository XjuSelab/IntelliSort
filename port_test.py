from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.config import AppConfig
from intellisort.robot.serial_arm_controller import SerialArmController

Ser = SerialArmController


def main() -> None:
    config = AppConfig.from_env()
    controller = SerialArmController(
        config.serial_port,
        baudrate=config.baudrate,
        timeout=config.serial_timeout,
    )
    try:
        print(f"Serial port open: {controller.port}")
        print("Received:", controller.receive_lines())
    finally:
        controller.close()


if __name__ == "__main__":
    main()
