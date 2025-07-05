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

    if args.time is not None and args.xy is not None:
        raise ValueError("Cannot use -t and -x together. Choose one.")

    if args.xy is None and args.time is None:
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

    elif args.time is not None:
        invalid = set(args.time) - set(df.columns)
        if invalid:
            raise ValueError(f"Unknown columns: {invalid}. Available: {list(df.columns)}")
        
        _, axes = plt.subplots(nrows=len(args.time))
        
        if len(args.time) == 1:
            axes = [axes]
            
        for i, col in enumerate(args.time):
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

    elif len(args.xy) < 2:
        raise ValueError("--xy requires at least 2 columns: X and at least one Y")
    
    else:
        invalid = set(args.xy) - set(df.columns)
        if invalid:
            raise ValueError(f"Unknown columns: {invalid}. Available: {list(df.columns)}")

        _, axes = plt.subplots(nrows=len(args.xy) - 1)
        
        if len(args.xy) - 1 == 1:
            axes = [axes]
        
        for i, col in enumerate(args.xy[1:]):
            axes[i].plot(df[args.xy[0]], df[col])
            axes[i].set_ylabel(col)
        
        axes[-1].set_xlabel(args.xy[0])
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
    plot_parser.add_argument("-x", "--xy", nargs="+")
    plot_parser.add_argument("-t", "--time", nargs="+")

    args = parser.parse_args()

    if args.command == "info":
        run_info(args.csv_file)
    elif args.command == "plot":
        run_plot(args)
    else:
        parser.print_help()
