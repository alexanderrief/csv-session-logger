import time
from datetime import datetime

import pandas as pd
from pathlib import Path


class Logger:

    def __init__(self, session: str, output_dir: str = "logs/"):
        self.session = session
        self.output_dir = output_dir
        self._created_at = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self._buffer: dict = {}

    def register(self, key: str, unit: str | None = None) -> None:
        if key in self._buffer:
            raise ValueError(f"Key '{key}' is already registered.")
        self._buffer[key] = {"values": [], "unit": unit, "t_wall": []}
