from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from intellisort.tools.aruco_dictionary_probe import probe_aruco_dictionary


def main() -> None:
    probe_aruco_dictionary(PROJECT_ROOT / "test_aruco5-5-50.jpg")


if __name__ == "__main__":
    main()
