from unittest.mock import MagicMock, patch

import pytest

from csv_session_logger.cli import main


@pytest.fixture
def mock_plot():
    """Headless plot stub for CI — avoids opening a display window."""

    def fake_subplots(*_args, **kwargs):
        nrows = kwargs.get("nrows", 1)
        if nrows == 1:
            return MagicMock(), MagicMock()
        return MagicMock(), [MagicMock() for _ in range(nrows)]

    with patch("csv_session_logger.cli.plt.subplots", side_effect=fake_subplots):
        with patch("csv_session_logger.cli.plt.show"):
            with patch("csv_session_logger.cli.plt.tight_layout"):
                with patch("csv_session_logger.cli.plt.get_current_fig_manager"):
                    yield


def test_csl_info_on_saved_csv(sample_csv, capsys):
    with patch("sys.argv", ["csl", "info", str(sample_csv)]):
        main()
    out = capsys.readouterr().out
    assert "x [m]" in out
    assert "y [N]" in out
    assert "flag" in out


def test_csl_plot_default_runs(sample_csv, mock_plot):
    with patch("sys.argv", ["csl", "plot", str(sample_csv)]):
        main()


def test_csl_plot_time_flag_runs(sample_csv, mock_plot):
    with patch(
        "sys.argv",
        ["csl", "plot", str(sample_csv), "-t", "x [m]", "y [N]"],
    ):
        main()


def test_csl_plot_time_invalid_column_raises(sample_csv):
    with patch(
        "sys.argv",
        ["csl", "plot", str(sample_csv), "-t", "nonexistent"],
    ):
        with pytest.raises(ValueError, match="Unknown columns"):
            main()


def test_csl_plot_xy_flag_runs(sample_csv, mock_plot):
    with patch(
        "sys.argv",
        ["csl", "plot", str(sample_csv), "-x", "x [m]", "y [N]"],
    ):
        main()


def test_csl_plot_single_column_raises(sample_csv):
    with patch(
        "sys.argv",
        ["csl", "plot", str(sample_csv), "-x", "x [m]"],
    ):
        with pytest.raises(ValueError, match="requires at least 2 columns"):
            main()


def test_csl_plot_time_and_xy_together_raises(sample_csv):
    with patch(
        "sys.argv",
        [
            "csl",
            "plot",
            str(sample_csv),
            "-t",
            "x [m]",
            "-x",
            "x [m]",
            "y [N]",
        ],
    ):
        with pytest.raises(ValueError, match="Cannot use -t and -x together"):
            main()


def test_csl_no_subcommand_prints_help(capsys):
    with patch("sys.argv", ["csl"]):
        main()
    out = capsys.readouterr().out
    assert "csv-session-logger CLI" in out
