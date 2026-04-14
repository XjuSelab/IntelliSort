from __future__ import annotations

from pathlib import Path

from intellisort.config import AppConfig


def test_app_config_reads_environment(monkeypatch):
    monkeypatch.setenv("INTELLISORT_MODEL_PATH", "custom.pt")
    monkeypatch.setenv("INTELLISORT_SERIAL_PORT", "/dev/ttyUSB9")
    monkeypatch.setenv("INTELLISORT_CAMERA_INDEX", "2")

    config = AppConfig.from_env()

    assert config.model_path == Path("custom.pt")
    assert config.serial_port == "/dev/ttyUSB9"
    assert config.camera_index == 2
