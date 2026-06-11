from unittest.mock import patch

import pytest

from csv_session_logger import Logger


@pytest.fixture
def sample_csv(tmp_path):
    """Logger session with a few channels, saved to a temp CSV."""
    log = Logger(session="test_session", output_dir=str(tmp_path), fill="none")
    log.register("x", unit="m")
    log.register("y", unit="N")
    log.register("flag")

    times = iter([1000.0, 1001.0, 1002.0, 1003.0])
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = lambda: next(times)
        log.log_many({"x": 1.0, "y": 2.0, "flag": 1})
        log.log("x", 2.0)
        log.log("y", 3.0)

    return log.save()
