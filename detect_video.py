from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.config import AppConfig
from intellisort.pipelines.sorting_pipeline import run_yolo_detection_demo


def main() -> None:
    config = AppConfig.from_env()
    run_yolo_detection_demo(
        model_path=config.model_path,
        camera_index=config.camera_index,
        confidence_threshold=config.confidence_threshold,
    )


if __name__ == "__main__":
    main()
