from argparse import ArgumentParser

import pandas as pd

import matplotlib.pyplot as plt
import os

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

def run_plot(args) -> None:
    df = pd.read_csv(args.csv_file, index_col="t_wall")
    t = df.index - df.index[0]

    if True:
        _, axes = plt.subplots(nrows=len(df.columns))

        if len(df.columns) == 1:
            axes = [axes]

        for i, col in enumerate(df.columns):
            axes[i].plot(t, df[col])
            axes[i].set_ylabel(col)

        axes[-1].set_xlabel("t [s]")
        for ax in axes[:-1]:
            ax.tick_params(labelbottom=False)

        try:
            manager = plt.get_current_fig_manager()
            manager.window.showMaximized()
        except AttributeError:
            pass

        plt.tight_layout()
        plt.show()


    
def main() -> None:
    parser = ArgumentParser(description="csv-session-logger CLI")
    subparsers = parser.add_subparsers(dest="command")

    # Subcommand "info"
    info_parser = subparsers.add_parser("info")
    info_parser.add_argument("csv_file")

    # Subcommand "plot"
    plot_parser = subparsers.add_parser("plot")
    plot_parser.add_argument("csv_file")

    args = parser.parse_args()

    if args.command == "info":
        run_info(args.csv_file)
    elif args.command == "plot":
        run_plot(args)
    else:
        parser.print_help()
