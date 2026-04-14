from __future__ import annotations

from pathlib import Path

import cv2


def extract_frames(video_path: Path, frame_interval: int, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    video = cv2.VideoCapture(str(video_path))
    frame_count = 0

    try:
        while True:
            ok, frame = video.read()
            if not ok:
                break
            if frame_count % frame_interval == 0:
                cv2.imwrite(str(output_dir / f"frame_{frame_count}.jpg"), frame)
            frame_count += 1
    finally:
        video.release()
