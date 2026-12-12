#!/usr/bin/env python3
import argparse
import fnmatch
import re
import sys
from pathlib import Path

import config
import getfamily
import lineplot
import load_data
import rdata
import fplot



def parse_args():
    parser = argparse.ArgumentParser(description="Plot solver benchmark results.")
    parser.add_argument("name", help="Name of the configuration in configs/")
    parser.add_argument("-a", action="store_true", dest="all_plots", help="Plot all configured plots")
    parser.add_argument("-c", action="store_true", help="Plot plots tagged 'c' (cactus/cdf)")
    parser.add_argument("-o", action="store_true", help="Plot plots tagged 'o' (scatter comparisons)")
    parser.add_argument("-q", action="store_true", help="Plot plots tagged 'q' (statistics)")
    parser.add_argument("-C", action="store_true", help="Create csv statistic files.")
    parser.add_argument("--raw", action="store_true", help="Force loading data from tar.xz instead of cached json")
    parser.add_argument("--plot", action="append", default=[], dest="extra_tags", metavar="TAG", help="Plot plots with this tag (may be repeated)")
    parser.add_argument("--format", choices=("pdf", "png"), default="png", help="Output format")
    return parser.parse_args()


def selected_tags(args):
    if args.all_plots: return None
    tags = set(args.extra_tags)
    if args.c: tags.add("c")
    if args.o: tags.add("o")
    if args.q: tags.add("q")
    return tags






def get_selected_plots(plots, tags):
    if tags is None:
        return plots
    return [plot for plot in plots if tags.intersection(plot.get("tags", []))]
    

def main():
    args = parse_args()
    config_path = config.get_config_path(args.name)
    config_data = config.load_config(args.name)
    if config_data is None: return 0

    tags = selected_tags(args)
    
    # load data
    data = rdata.Data()
    for load_config in config_data.get("load", []):
        loaded_data = load_data.load_data(load_config["data"], load_config.get("include", ["*"]), load_config.get("exclude", []), args.raw)
        data.merge(loaded_data, load_config.get("prefix", ""))

    # compute time field to data
    data.prepare()

    # load solver names and store them
    solver_names = config.load_solver_name_config(config_path)
    for solver, name in solver_names.items():
        if data.has_solver(solver):
            data.set_solver_name(solver, name)
    solver_names = data.get_solver_names()
    config.save_solver_name_config(config_path, solver_names)
    
    if args.C:
        data.export_csvs(Path("csv_data") / args.name)
    # plot selected plotsv
    plots = get_selected_plots(config_data.get("plot", []), tags)
    if not plots:
        print("No plots selected.")
        return 0
        
    print("Will plot ", len(plots), "plots")

    for plot in plots:
        print("Plot '"+plot["filename"]+"'")
        try:
            fplot.plot_configured_plot(args.name, data, plot, args.format)
        except Exception as error:
            print(f"Error plotting {plot.get('filename', plot.get('type', 'plot'))}: {error}", file=sys.stderr)
            raise

    return 0


if __name__ == "__main__":
    sys.exit(main())

