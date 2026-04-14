from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.config import AppConfig
from intellisort.pipelines.sorting_pipeline import (
    run_robot_grasp_loop as robot_grasp,
    run_sorting_pipeline,
    run_sorting_vision_loop as orbbec_video,
)


def main() -> None:
    run_sorting_pipeline(AppConfig.from_env())


if __name__ == "__main__":
    main()
