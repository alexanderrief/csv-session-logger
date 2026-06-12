import time
from datetime import datetime

import pandas as pd
from pathlib import Path


class Logger:
    """
    Session-based logger for robotics simulations and hardware experiments.

    Records scalar signals from multiple sources (model, controller, sensors)
    and writes them to a single time-stamped CSV file.

    Parameters
    ----------
    session : str
        Name of the logging session. Used as part of the output filename.
    output_dir : str, optional
        Directory where the CSV file will be written. Created if it does not
        exist. Default is "logs/".
    fill : str, optional
        Strategy for filling NaN values when channels are not logged at the
        same timestamps. Must be one of:
        - "none"  : NaN values are left as-is (default).
        - "ffill" : Forward-fill with the last known value.
        - "mean"  : Linear interpolation between neighbouring values.

    Raises
    ------
    ValueError
        If an invalid fill strategy is provided.

    Examples
    --------
    >>> logger = Logger(session="ntrailer_run", output_dir="logs/", fill="none")
    >>> logger.register("x_pos", unit="m")
    >>> logger.register("u_steer", unit="rad")
    >>> logger.log("x_pos", 0.5)
    >>> logger.log("u_steer", 0.8)
    >>> path = logger.save()
    """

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
        """
        Register one or more logging channels before use.

        Parameters
        ----------
        key : str or list[str]
            Column name(s) in the output CSV. If a list is provided, all keys
            are registered in a single call.
        unit : str, list[str], or None, optional
            Physical unit(s) of the signal, e.g. "rad" or "m/s". If provided,
            the column header will be formatted as "key [unit]".
            - Single string: applied to all keys.
            - List: must be the same length as key.
            - None: no unit label (default).

        Raises
        ------
        ValueError
            If any key has already been registered.
        ValueError
            If unit is a list with different length than key.
        """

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
        """
        Append a single scalar measurement to the buffer.

        The wallclock timestamp is recorded automatically at the moment of
        the call via time.time().

        Parameters
        ----------
        key : str
            Channel name. Must be registered first via register().
        value : float
            Scalar measurement value. Integers are accepted and stored as float.

        Raises
        ------
        ValueError
            If the key has not been registered.
        """

        if key not in self._buffer:
            raise ValueError(f"Key '{key}' is not registered. Call register() first.")

        self._buffer[key]["values"].append(float(value))
        self._buffer[key]["t_wall"].append(time.time())

    def log_many(self, data: dict[str, float]) -> None:
        """
        Append multiple scalar measurements to the buffer in a single call.

        All channels share the same wallclock timestamp, recorded once at the
        moment of the call. Use this instead of multiple log() calls when
        channels belong to the same timestep and should be aligned in the CSV.

        Parameters
        ----------
        data : dict[str, float]
            Dictionary mapping channel names to scalar measurement values.
            All keys must be registered first via register().

        Raises
        ------
        ValueError
            If any key in data has not been registered.
        """

        t_wall = time.time()
        for k in data:
            if k not in self._buffer:
                raise ValueError(f"Key '{k}' is not registered. Call register() first.")
            self._buffer[k]["values"].append(float(data[k]))
            self._buffer[k]["t_wall"].append(t_wall)

    def save(self, filename: str | None = None) -> Path:
        """
        Align all logged channels onto a common time index and write to CSV.

        Each channel is converted to a pandas Series indexed by t_wall.
        Channels logged at different times produce NaN in rows where they
        have no entry. The fill strategy set at construction is applied
        before writing.

        Parameters
        ----------
        filename : str or None, optional
            Custom filename for the output CSV (without directory). If None,
            the filename is auto-generated as "{session}_{timestamp}.csv".

        Returns
        -------
        Path
            Absolute path of the written CSV file.
        """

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
        """
        Clear all buffered measurements without writing to disk.

        Registered keys and their units are preserved. Only the recorded
        values and timestamps are cleared. The session timestamp is renewed
        so the next save() call produces a new filename.
        """

        self._created_at = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        for key in self._buffer:
            self._buffer[key]["values"] = []
            self._buffer[key]["t_wall"] = []

    def summary(self) -> None:
        """Print a summary of the current logging session to stdout."""
        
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