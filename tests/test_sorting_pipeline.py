from __future__ import annotations

import numpy as np

from intellisort.config import AppConfig
from intellisort.pipelines.sorting_pipeline import WASTE_CATEGORY_MAP, select_highest_confidence_detection
from intellisort.vision.openni_camera import convert_depth_to_xyz


def test_convert_depth_to_xyz():
    x, y, z = convert_depth_to_xyz(10, 20, 1000, 500, 500, 0, 0)

    assert x == 20.0
    assert y == -40.0
    assert z == 1000.0


def test_select_highest_confidence_detection_prefers_supported_class():
    config = AppConfig.from_env()
    depth_image = np.full((400, 640), 1000, dtype=np.uint16)
    rows = [
        [0, 0, 10, 10, 0.9, 0],
        [0, 0, 20, 20, 0.95, 1],
    ]
    class_names = {0: "unknown", 1: "mask"}

    target = select_highest_confidence_detection(rows, class_names, depth_image, config)

    assert target is not None
    assert target.label == "mask"
    assert target.category_id == WASTE_CATEGORY_MAP["mask"]
