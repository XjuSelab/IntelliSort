from __future__ import annotations

import time


class SerialArmController:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.0) -> None:
        import serial

        self.port = port
        self.ser = serial.Serial(port, baudrate=baudrate, timeout=timeout)
        time.sleep(1)

    @property
    def is_open(self) -> bool:
        return bool(self.ser.isOpen())

    def send_gcode(self, command: str, pause_seconds: float = 1.0) -> None:
        if not self.is_open:
            raise RuntimeError(f"Serial port {self.port} is not open.")
        if not command:
            return
        self.ser.write((command + "\r").encode("utf-8"))
        time.sleep(pause_seconds)

    def receive_lines(self) -> list[str]:
        if not self.is_open:
            raise RuntimeError(f"Serial port {self.port} is not open.")
        return [line.decode("utf-8", errors="replace").rstrip() for line in self.ser.readlines()]

    def close(self) -> None:
        if self.is_open:
            self.ser.close()
