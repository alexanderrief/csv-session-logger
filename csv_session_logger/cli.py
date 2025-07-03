from argparse import ArgumentParser

import pandas as pd


def run_info(csv_file: str) -> None:
    df = pd.read_csv(csv_file, index_col="t_wall")
    labels = list(df.columns)
    duration = df.index[-1] - df.index[0]
    print(
            "=" * 35,
            f"Channels: {', '.join(labels)}",
            f"Duration: {duration:.4f}s",
            "=" * 35,
            sep="\n"
        )


def main() -> None:
    parser = ArgumentParser(description="csv-session-logger CLI")
    subparsers = parser.add_subparsers(dest="command")

    info_parser = subparsers.add_parser("info")
    info_parser.add_argument("csv_file")

    args = parser.parse_args()

    if args.command == "info":
        run_info(args.csv_file)
    else:
        parser.print_help()
