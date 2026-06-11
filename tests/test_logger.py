from unittest.mock import patch

import pandas as pd
import pytest

from csv_session_logger import Logger


# --- register() ---


def test_register_single_key():
    log = Logger(session="s", output_dir="unused")
    log.register("x", unit="m")
    assert "x" in log._buffer
    assert log._buffer["x"]["unit"] == "m"
    assert log._buffer["x"]["values"] == []


def test_register_duplicate_key_raises():
    log = Logger(session="s", output_dir="unused")
    log.register("x")
    with pytest.raises(ValueError, match="already registered"):
        log.register("x")


def test_register_list_of_keys_with_matching_units():
    log = Logger(session="s", output_dir="unused")
    log.register(["a", "b"], ["m", "N"])
    assert log._buffer["a"]["unit"] == "m"
    assert log._buffer["b"]["unit"] == "N"


def test_register_list_of_keys_with_single_unit():
    log = Logger(session="s", output_dir="unused")
    log.register(["a", "b"], "rad")
    assert log._buffer["a"]["unit"] == "rad"
    assert log._buffer["b"]["unit"] == "rad"


def test_register_mismatched_unit_list_raises():
    log = Logger(session="s", output_dir="unused")
    with pytest.raises(ValueError):
        log.register(["a", "b"], ["m"])


# --- log() ---


def test_log_unregistered_key_raises():
    log = Logger(session="s", output_dir="unused")
    with pytest.raises(ValueError, match="not registered"):
        log.log("x", 1.0)


def test_log_stores_int_as_float():
    log = Logger(session="s", output_dir="unused")
    log.register("x")
    log.log("x", 42)
    assert log._buffer["x"]["values"] == [42.0]
    assert isinstance(log._buffer["x"]["values"][0], float)


def test_log_multiple_calls_accumulate_in_order():
    log = Logger(session="s", output_dir="unused")
    log.register("x")
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = [1.0, 2.0, 3.0]
        log.log("x", 1.0)
        log.log("x", 2.0)
        log.log("x", 3.0)
    assert log._buffer["x"]["values"] == [1.0, 2.0, 3.0]
    assert log._buffer["x"]["t_wall"] == [1.0, 2.0, 3.0]


# --- log_many() ---


def test_log_many_shares_single_t_wall():
    log = Logger(session="s", output_dir="unused")
    log.register(["a", "b"])
    with patch("csv_session_logger.logger.time.time", return_value=42.0):
        log.log_many({"a": 1.0, "b": 2.0})
    assert log._buffer["a"]["t_wall"] == [42.0]
    assert log._buffer["b"]["t_wall"] == [42.0]


def test_log_many_unregistered_key_raises():
    log = Logger(session="s", output_dir="unused")
    log.register("a")
    with pytest.raises(ValueError, match="not registered"):
        log.log_many({"a": 1.0, "b": 2.0})


# --- save() ---


def test_save_creates_session_timestamp_file(tmp_path):
    log = Logger(session="my_run", output_dir=str(tmp_path))
    log.register("x")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log("x", 1.0)
    with patch.object(
        log,
        "_created_at",
        "2025-06-01_12-00-00",
    ):
        path = log.save()
    assert path == (tmp_path / "my_run_2025-06-01_12-00-00.csv").resolve()
    assert path.exists()


def test_save_csv_index_name_is_t_wall(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x", unit="m")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log("x", 1.0)
    path = log.save()
    df = pd.read_csv(path, index_col="t_wall")
    assert df.index.name == "t_wall"


def test_save_column_headers_with_and_without_units(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x", unit="m")
    log.register("flag")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log_many({"x": 1.0, "flag": 0.0})
    path = log.save()
    df = pd.read_csv(path)
    assert "x [m]" in df.columns
    assert "flag" in df.columns


def test_save_fill_none_leaves_nan(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path), fill="none")
    log.register(["a", "b"])
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = [100.0, 101.0]
        log.log("a", 1.0)
        log.log("b", 2.0)
    path = log.save()
    df = pd.read_csv(path, index_col="t_wall")
    assert pd.isna(df.loc[100.0, "b"])
    assert pd.isna(df.loc[101.0, "a"])


def test_save_fill_ffill_forward_fills_but_leading_nan_remains(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path), fill="ffill")
    log.register(["a", "b"])
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = [100.0, 101.0]
        log.log("a", 1.0)
        log.log("b", 2.0)
    path = log.save()
    df = pd.read_csv(path, index_col="t_wall")
    assert pd.isna(df.loc[100.0, "b"])
    assert df.loc[101.0, "a"] == 1.0


def test_save_fill_mean_interpolates(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path), fill="mean")
    log.register(["a", "b"])
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = [100.0, 101.0, 102.0]
        log.log("a", 0.0)
        log.log("b", 0.0)  # only b at t=101; row at 101 has NaN for a before fill
        log.log("a", 10.0)
    path = log.save()
    df = pd.read_csv(path, index_col="t_wall")
    assert df.loc[101.0, "a"] == pytest.approx(5.0)


def test_save_custom_filename(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log("x", 1.0)
    path = log.save(filename="custom.csv")
    assert path.name == "custom.csv"
    assert path.exists()


def test_save_filename_without_csv_extension_raises(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log("x", 1.0)
    with pytest.raises(ValueError, match="must end with '.csv'"):
        log.save(filename="noext")


def test_save_empty_buffer_raises(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x")
    with pytest.raises(RuntimeError, match="Buffer is empty"):
        log.save()


# --- reset() ---


def test_reset_clears_values_preserves_registration(tmp_path):
    log = Logger(session="s", output_dir=str(tmp_path))
    log.register("x", unit="m")
    with patch("csv_session_logger.logger.time.time", return_value=100.0):
        log.log("x", 1.0)
    log.reset()
    assert log._buffer["x"]["values"] == []
    assert log._buffer["x"]["t_wall"] == []
    assert log._buffer["x"]["unit"] == "m"


def test_reset_changes_session_timestamp():
    log = Logger(session="s", output_dir="unused")
    log.register("x")
    before = log._created_at
    with patch("csv_session_logger.logger.datetime") as mock_dt:
        mock_dt.now.return_value.strftime.return_value = "2099-01-01_00-00-00"
        log.reset()
    assert log._created_at == "2099-01-01_00-00-00"
    assert log._created_at != before


# --- summary() and __repr__ ---


def test_summary_runs_with_output(capsys):
    log = Logger(session="bench", output_dir="unused")
    log.register("x", unit="m")
    with patch("csv_session_logger.logger.time.time") as mock_time:
        mock_time.side_effect = [10.0, 11.0]
        log.log("x", 1.0)
        log.log("x", 2.0)
    log.summary()
    out = capsys.readouterr().out
    assert out.strip()
    assert "bench" in out
    assert "x [m]" in out


def test_repr_non_empty():
    log = Logger(session="bench", output_dir="unused")
    log.register("x")
    text = repr(log)
    assert text
    assert "bench" in text
