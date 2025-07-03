import time
from datetime import datetime

import pandas as pd
from pathlib import Path


class Logger:

    def __init__(self, session: str, output_dir: str = "logs/", fill: str = "none"):
        if fill not in ("none", "ffill", "mean"):
            raise ValueError(
                f"Invalid fill strategy: '{fill}'. Must be 'none', 'ffill' or 'mean'."
            )

        self.session = session
        self.output_dir = output_dir
        self._fill = fill
        self._created_at = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self._buffer: dict = {}

    def __repr__(self) -> str:
        return f"Logger(session='{self.session}', channels={len(self._buffer)})"       
        

    def register(self, key: str | list[str], unit: str | list[str] | None = None) -> None:
        if isinstance(unit, list) and len(unit) != len(key):
            raise ValueError(...)
        
        if isinstance(key, str):
            key = [key]
        
        for i, k in enumerate(key):
            u = unit[i] if isinstance(unit, list) else unit
            if k in self._buffer:
                raise ValueError(f"Key '{k}' is already registered.")
            self._buffer[k] = {"values": [], "unit": u, "t_wall": []}

    def log(self, key: str, value: float) -> None:
        if key not in self._buffer:
            raise ValueError(f"Key '{key}' is not registered. Call register() first.")

        self._buffer[key]["values"].append(float(value))
        self._buffer[key]["t_wall"].append(time.time())

    def log_many(self, data: dict[str, float]) -> None:
        t_wall = time.time()
        for k in data:
            if k not in self._buffer:
                raise ValueError(f"Key '{k}' is not registered. Call register() first.")
            self._buffer[k]["values"].append(float(data[k]))
            self._buffer[k]["t_wall"].append(t_wall)

    def save(self, filename: str | None = None) -> Path:

        if not any(self._buffer[k]["values"] for k in self._buffer):
            raise RuntimeError("Buffer is empty. Nothing to save.")

        if filename is not None:
            if not filename.endswith(".csv"):
                raise ValueError(f"filename must end with '.csv', got '{filename}'")
            path = Path(self.output_dir) / filename
        else:
            path = Path(self.output_dir) / f"{self.session}_{self._created_at}.csv"

        path.parent.mkdir(parents=True, exist_ok=True)

        concat: dict = {}
        for key in self._buffer:
            unit = self._buffer[key]["unit"]
            label = f"{key} [{unit}]" if unit is not None else key
            concat[label] = pd.Series(
                data=self._buffer[key]["values"],
                index=self._buffer[key]["t_wall"],
            )

        df = pd.DataFrame(concat)
        df.index.name = "t_wall"

        if self._fill == "ffill":
            df = df.ffill()
        elif self._fill == "mean":
            df = df.interpolate()

        df.to_csv(path, float_format="%.8f")

        return path.resolve()

    def reset(self) -> None:
        self._created_at = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        for key in self._buffer:
            self._buffer[key]["values"] = []
            self._buffer[key]["t_wall"] = []

    def summary(self) -> None:
        labels = []
        for k in self._buffer:
            unit = self._buffer[k]["unit"]
            label = f"{k} [{unit}]" if unit is not None else k
            labels.append(label)
        
        samples = list(map(lambda k: len(self._buffer[k]["values"]), self._buffer))

        all_t = []
        for k in self._buffer:
            for t in self._buffer[k]["t_wall"]:
                all_t.append(t)
        duration = max(all_t) - min(all_t)
        
        print(
            "=" * 35,
            f"Session:  {self.session}",
            f"Channels: {', '.join(labels)}",
            f"Samples:  {samples}",
            f"Duration: {duration:.4f}s",
            "=" * 35,
            sep="\n"
        )
