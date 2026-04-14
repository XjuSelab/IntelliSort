from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .config import AppConfig


def _add_config_arguments(parser: argparse.ArgumentParser) -> None:
    defaults = AppConfig.from_env()
    parser.add_argument("--model-path", type=Path, default=defaults.model_path)
    parser.add_argument("--serial-port", default=defaults.serial_port)
    parser.add_argument("--camera-index", type=int, default=defaults.camera_index)
    parser.add_argument("--openni-redist", default=defaults.openni_redist)
    parser.add_argument("--image-to-arm", type=Path, default=defaults.image_to_arm_path)
    parser.add_argument("--arm-to-image", type=Path, default=defaults.arm_to_image_path)
    parser.add_argument("--baudrate", type=int, default=defaults.baudrate)
    parser.add_argument("--serial-timeout", type=float, default=defaults.serial_timeout)
    parser.add_argument("--depth-width", type=int, default=defaults.depth_width)
    parser.add_argument("--depth-height", type=int, default=defaults.depth_height)
    parser.add_argument("--depth-fps", type=int, default=defaults.depth_fps)
    parser.add_argument("--fx", type=float, default=defaults.fx)
    parser.add_argument("--fy", type=float, default=defaults.fy)
    parser.add_argument("--cx", type=float, default=defaults.cx)
    parser.add_argument("--cy", type=float, default=defaults.cy)
    parser.add_argument("--confidence-threshold", type=float, default=defaults.confidence_threshold)


def _config_from_args(args: argparse.Namespace) -> AppConfig:
    return AppConfig(
        model_path=args.model_path,
        serial_port=args.serial_port,
        camera_index=args.camera_index,
        openni_redist=args.openni_redist,
        image_to_arm_path=args.image_to_arm,
        arm_to_image_path=args.arm_to_image,
        baudrate=args.baudrate,
        serial_timeout=args.serial_timeout,
        depth_width=args.depth_width,
        depth_height=args.depth_height,
        depth_fps=args.depth_fps,
        fx=args.fx,
        fy=args.fy,
        cx=args.cx,
        cy=args.cy,
        confidence_threshold=args.confidence_threshold,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="intellisort",
        description="Ubuntu-first sorting pipeline for Orbbec depth camera and robot arm control.",
    )
    subparsers = parser.add_subparsers(dest="command")

    sort_parser = subparsers.add_parser("sort", help="Run the full detection and grasp pipeline.")
    _add_config_arguments(sort_parser)

    calibrate_parser = subparsers.add_parser("calibrate", help="Generate image/robot transform matrices.")
    _add_config_arguments(calibrate_parser)

    aruco_demo_parser = subparsers.add_parser("aruco-demo", help="Show depth and ArUco marker visualization.")
    _add_config_arguments(aruco_demo_parser)

    probe_parser = subparsers.add_parser("aruco-probe", help="Probe which ArUco dictionary matches an image.")
    probe_parser.add_argument("--image-path", type=Path, default=Path("test_aruco5-5-50.jpg"))

    extract_parser = subparsers.add_parser("extract-frames", help="Extract frames from a video file.")
    extract_parser.add_argument("video_path", type=Path)
    extract_parser.add_argument("output_dir", type=Path)
    extract_parser.add_argument("--frame-interval", type=int, default=20)

    detect_parser = subparsers.add_parser("detect-video", help="Run plain YOLO detection from the RGB camera.")
    detect_parser.add_argument("--model-path", type=Path, default=AppConfig.from_env().model_path)
    detect_parser.add_argument("--camera-index", type=int, default=AppConfig.from_env().camera_index)
    detect_parser.add_argument("--confidence-threshold", type=float, default=AppConfig.from_env().confidence_threshold)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    argv_list = list(argv) if argv is not None else list(sys.argv[1:])
    if not argv_list:
        argv_list = ["sort"]

    args = parser.parse_args(argv_list)
    command = args.command or "sort"

    if command == "sort":
        from .pipelines.sorting_pipeline import run_sorting_pipeline

        run_sorting_pipeline(_config_from_args(args))
        return 0

    if command == "calibrate":
        from .pipelines.camera_robot_calibration import run_calibration_workflow

        run_calibration_workflow(_config_from_args(args))
        return 0

    if command == "aruco-demo":
        from .tools.depth_aruco_viewer import run_depth_aruco_viewer

        run_depth_aruco_viewer(_config_from_args(args))
        return 0

    if command == "aruco-probe":
        from .tools.aruco_dictionary_probe import probe_aruco_dictionary

        probe_aruco_dictionary(args.image_path)
        return 0

    if command == "extract-frames":
        from .tools.video_to_images import extract_frames

        extract_frames(args.video_path, args.frame_interval, args.output_dir)
        return 0

    if command == "detect-video":
        from .pipelines.sorting_pipeline import run_yolo_detection_demo

        run_yolo_detection_demo(
            model_path=args.model_path,
            camera_index=args.camera_index,
            confidence_threshold=args.confidence_threshold,
        )
        return 0

    parser.print_help()
    return 1
