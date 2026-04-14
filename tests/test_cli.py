from __future__ import annotations

from pathlib import Path

from intellisort.cli import build_parser


def test_cli_arguments_override_defaults():
    parser = build_parser()
    args = parser.parse_args(
        [
            "sort",
            "--model-path",
            "override.pt",
            "--serial-port",
            "/dev/ttyUSB5",
            "--camera-index",
            "3",
        ]
    )

    assert args.model_path == Path("override.pt")
    assert args.serial_port == "/dev/ttyUSB5"
    assert args.camera_index == 3
