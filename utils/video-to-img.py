from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.tools.video_to_images import extract_frames


def main() -> None:
    extract_frames(PROJECT_ROOT / "output1.mp4", 20, PROJECT_ROOT / "output_dir2")


if __name__ == "__main__":
    main()
