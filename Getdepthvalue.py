from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.config import AppConfig
from intellisort.tools.depth_aruco_viewer import run_depth_aruco_viewer


def main() -> None:
    run_depth_aruco_viewer(AppConfig.from_env())


if __name__ == "__main__":
    main()
