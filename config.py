from pathlib import Path
import json
import tomllib


CONFIG_DIR = Path("configs")


class ConfigError(Exception):
    """Raised when a configuration file is invalid."""


# ============================================================
# Default configuration
# ============================================================

def make_default_config(dataset_name):
    """
    Create the default configuration text.

    The dataset name is derived from the configuration filename.
    """

    dataset = json.dumps(dataset_name, ensure_ascii=False)

    return f'''\
# ============================================================
# Plot configuration
# ============================================================
#
# This file defines:
#   1. Which datasets to load.
#   2. Configurations of plots to generate.
#
# Solver display names are stored separately in:
#     {Path(dataset_name).stem}.solvers.toml
#
# That file is automatically regenerated when the program runs.
# You can edit the solver names in that file to customize
# the labels shown in the plots.
#
# Expressions to be evaluated as Python expressions are
# written into curly brackets. 
# An additional syntax for accessing solver results and plot values.
#
# Examples:
#   "{{$.time}}"          Value of time for solver 0; $.varname is same as $0.varname
#   "{{$0.id}}_{{$1.id}}" String combining id's of solver 0 and solver 1
#   "{{timelimit}}        The dataset time limit
#

# ============================================================
# Data loading
# ============================================================
#
# Each [[load]] section specifies one dataset to load.
#
# data:
#   Name of the dataset. The loader will look for the
#   corresponding cached JSON or raw TAR.XZ file.
#
# prefix:
#   Optional prefix added to every solver name from this
#   dataset. It does not affect test paths or instance names.
#
# include / exclude:
#   Shell-style wildcard patterns used to select solvers.
#   A solver is loaded if it matches at least one include pattern
#   and not any exclude pattern.
#
# Multiple [[load]] sections are allowed. The same dataset can also 
# be loaded multiple times with different prefixes and include/exclude rules
#

[[load]]
data = {dataset}
prefix = ""
include = ["*"]
exclude = []


# ============================================================
# Line plot: CDF of Number of solved instances vs. runtime
# ============================================================
#
# A line plot connects calculated X/Y values in the specified order.
#
# type:
#   Plot type: "line" or "scatter".
#
# filename:
#   Output filename without the extension. The extension
#   (PDF or PNG) is selected by the command-line options.
#
# width / height:
#   Figure dimensions in inches.
#
# tags: 
#    Used to select which plots to plot based on command line arguments
#
# plot_combined:
#    Plot all defined solvers into a single file
#
# group:
#    Key to group data
#
# sort:
#   Sort data points by "x", "y", "z", or "None" before applying
#   value_after_sort transformations.
#
# filter:
#   Incude data point only if "filter" evaluates to true

[[plot]]
type = "line"
filename = "cdf"
width = 8
height = 6
tags = ["c"]
plot_combined = "True" # plot all solvers to a single plot
group = "{{$.id}}" # group data by solver id
sort = "x"
filter = "{{$.time<timelimit}}"

# define solvers;
# with cdf, we define an array of solvers for $0, and use plot_combined to plot data after we have iterated through all $0 solvers
[[plot.solvers]]
include = ["*"]
exclude = []

[plot.x]
value = "{{$.time}}"
value_after_sort = "{{%}}" #
scale = "linear"
label = "Time (s)"
range = [0.1, "{{timelimit}}"]

[plot.y]
value = "0"
# @ is the zero-based index after sorting.
# This produces the cumulative number of solved instances.
# curly brackets are used to mark the contents as expression rather than string
value_after_sort = "{{@ + 1}}"
scale = "linear"
label = "Number of solved instances"

# {{max_y}} is the maximum y-value of any data point
range = ["{{max_y*0.8}}", "{{max_y*1.1}}"]



# ============================================================
# Scatter plot: Runtime comparison
# ============================================================
#
# A scatter plot that compares two solvers on the same instances.
#
# With scatter plots, we define two [[plot.solvers]], to define $0 and $1 solvers
# The plotter iterates through all  [$0, $1] solver combinations
# We use plot_individual = "True" to generate the plot for each solver pair


[[plot]]
type = "scatter"
filename = "scatter_{{$0.id}}_{{$1.id}}"
width = 8
height = 8
tags = ["o"]
plot_individual = "True" # plot each solver pair to a separate plot
group = "{{family}}" # group data by instance family

# A filter expression that evaluates to true for every
# instance. Replace this with an answer check if needed.
filter = "1"

# Define solver $0 (x-axis)
[[plot.solvers]]
include = ["*"]
exclude = []

# Define solver $1 (y-axis)
[[plot.solvers]]
include = ["*"]
exclude = []


# To give killed and unsupported runs their own "axis" outside the normal
# runtime area, place killed runs at 2*timelimit and unsupported runs at
# 4*timelimit by uncommenting the value, range and tics lines below,
# and the matching [[plot.lines]] at the end of this plot.
[plot.x]
value = "{{$0.time}}"
#value = "{{4*timelimit if $0.unsupported else (2*timelimit if $0.killed else $0.time)}}"
scale = "log"
label = "Runtime {{$0.name}} (s)"
range = [0.1, "{{timelimit * 4}}"]
#range = [0.1, "{{timelimit * 6}}"]
# Labelled tics: [label, position]. Label and position may contain {{...}} expressions.
# tics_replace = true replaces gnuplot's automatic tics (false: add to them).
# tics_rotate rotates the tic labels (degrees).
#tics = [["0.1", "0.1"], ["1", "1"], ["10", "10"], ["100", "100"], ["1000", "1000"],
#        ["TL", "{{timelimit}}"], ["killed", "{{2*timelimit}}"], ["unsupported", "{{4*timelimit}}"]]
#tics_replace = true
#tics_rotate = 45

[plot.y]
value = "{{$1.time}}"
#value = "{{4*timelimit if $1.unsupported else (2*timelimit if $1.killed else $1.time)}}"
scale = "log"
label = "Runtime {{$1.name}} (s)"
range = [0.1, "{{timelimit * 4}}"]
#range = [0.1, "{{timelimit * 6}}"]
# Labelled tics: [label, position]. Label and position may contain {{...}} expressions.
# tics_replace = true replaces gnuplot's automatic tics (false: add to them).
# tics_rotate rotates the tic labels (degrees).
#tics = [["0.1", "0.1"], ["1", "1"], ["10", "10"], ["100", "100"], ["1000", "1000"],
#        ["TL", "{{timelimit}}"], ["killed", "{{2*timelimit}}"], ["unsupported", "{{4*timelimit}}"]]
#tics_replace = true


# Additional lines on the scatter plot
#
# Each [[plot.lines]] section defines one line segment.
#
# p0 = [x0, y0]: Starting point.
# p1 = [x1, y1]: Ending point.
#
# Expressions can refer to:
#   {{min_x}}, {{min_y}}, {{min_z}}, {{max_x}}, {{max_y}}, {{max_z}}: minimum and maximum values of any data point on any axis
#   {{x_min}}, {{x_max}}, {{y_min}}, {{y_max}}: minimum and maximum X or Y-axis range
#   {{timelimit}}:        configured time limit
#
#

# Diagonal reference line (y = x).
[[plot.lines]]
p0 = ["{{x_min}}", "{{y_min}}"]
p1 = ["{{x_max}}", "{{y_max}}"]

# Vertical line at the time limit.
[[plot.lines]]
p0 = ["{{timelimit}}", "{{y_min}}"]
p1 = ["{{timelimit}}", "{{y_max}}"]

# Horizontal line at the time limit.
[[plot.lines]]
p0 = ["{{x_min}}", "{{timelimit}}"]
p1 = ["{{x_max}}", "{{timelimit}}"]

# Vertical and horizontal lines at 2*timelimit (killed).
#[[plot.lines]]
#p0 = ["{{2*timelimit}}", "{{y_min}}"]
#p1 = ["{{2*timelimit}}", "{{y_max}}"]
#
#[[plot.lines]]
#p0 = ["{{x_min}}", "{{2*timelimit}}"]
#p1 = ["{{x_max}}", "{{2*timelimit}}"]

# Vertical and horizontal lines at 4*timelimit (unsupported).
#[[plot.lines]]
#p0 = ["{{4*timelimit}}", "{{y_min}}"]
#p1 = ["{{4*timelimit}}", "{{y_max}}"]
#
#[[plot.lines]]
#p0 = ["{{x_min}}", "{{4*timelimit}}"]
#p1 = ["{{x_max}}", "{{4*timelimit}}"]

'''


# ============================================================
# Configuration paths
# ============================================================

def get_config_path(config_name, config_dir=CONFIG_DIR):
    path = Path(config_name)
    if path.suffix != ".toml":
        path = path.with_suffix(".toml")
    if not path.is_absolute():
        path = Path(config_dir) / path
    return path

def get_solver_names_path(config_path):
    config_path = Path(config_path)
    return config_path.with_name(f"{config_path.stem}.solvers.toml")



# ============================================================
# Validation helpers
# ============================================================

def require(condition, message):
    if not condition:
        raise ConfigError(message)


def check_string_list(value, name):
    require(isinstance(value, list) and all(isinstance(item, str) for item in value), f"{name} must be a list of strings")


def check_range(value, name):
    require(isinstance(value, list) and len(value) == 2, f"{name} must contain exactly two values")
    for item in value:
        require(isinstance(item, (str, int, float)) and not isinstance(item, bool), f"{name} values must be strings or numbers")


def validate_axis(axis, name):
    require(isinstance(axis, dict), f"{name} must be a table")
    require(isinstance(axis.get("value"), str), f"{name}.value must be a string")
    if "value_after_sort" in axis:
        require(isinstance(axis["value_after_sort"], str), f"{name}.value_after_sort must be a string",)
    if "scale" in axis:
        require(axis["scale"] in ("linear", "log"), f"{name}.scale must be 'linear' or 'log'",)
    if "label" in axis:
        require(isinstance(axis["label"], str), f"{name}.label must be a string")
    if "range" in axis:
        check_range(axis["range"], f"{name}.range")


# ============================================================
# Configuration validation
# ============================================================

def validate_config(config):
    require(isinstance(config, dict), "Configuration must be a TOML table")

    # --------------------------------------------------------
    # Data loading
    # --------------------------------------------------------

    loads = config.get("load", [])

    require(isinstance(loads, list), "'load' must be an array of tables",)

    for i, load in enumerate(loads):
        name = f"load[{i}]"
        require(isinstance(load, dict), f"{name} must be a table")
        require(isinstance(load.get("data"), str), f"{name}.data must be a string",)
        if "prefix" in load:
            require(isinstance(load["prefix"], str), f"{name}.prefix must be a string")
        for key in ("include", "exclude"):
            if key in load:
                check_string_list(load[key], f"{name}.{key}")

    # --------------------------------------------------------
    # Plots
    # --------------------------------------------------------

    plots = config.get("plot", [])

    require(isinstance(plots, list), "'plot' must be an array of tables")

    for i, plot in enumerate(plots):
        name = f"plot[{i}]"
        require(isinstance(plot, dict), f"{name} must be a table")
        require(plot.get("type") in ("line", "scatter"), f"{name}.type must be 'line' or 'scatter'")
        require(isinstance(plot.get("filename"), str), f"{name}.filename must be a string")
        if "tags" in plot:
            check_string_list(plot["tags"], f"{name}.tags")
        if "sort" in plot:
            require(plot["sort"] in ("x", "y", "z", "None"), f"{name}.sort must be 'x' or 'y', 'z', or 'None'")
        for key in ("width", "height"):
            if key in plot:
                value = plot[key]
                require(isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0, f"{name}.{key} must be a positive number")
        if "filter" in plot:
            require(isinstance(plot["filter"], str), f"{name}.filter must be a string")

        validate_axis(plot.get("x"), f"{name}.x")
        validate_axis(plot.get("y"), f"{name}.y")

        # ----------------------------------------------------
        # Solver pairs
        # ----------------------------------------------------

        solvers = plot.get("solvers", [])

        require(isinstance(solvers, list), f"{name}.solvers must be an array of tables")

        for j, pair in enumerate(solvers):
            pair_name = f"{name}.solvers[{j}]"

            require(isinstance(pair, dict), f"{pair_name} must be a table")

            for key in ("include", "exclude"):
                if key in pair:
                    check_string_list(pair[key], f"{pair_name}.{key}")

        # ----------------------------------------------------
        # Additional lines
        # ----------------------------------------------------

        lines = plot.get("lines", [])
        require(isinstance(lines, list), f"{name}.lines must be an array of tables")

        for j, line in enumerate(lines):
            line_name = f"{name}.lines[{j}]"
            require(isinstance(line, dict), f"{line_name} must be a table")

            for key in ("p0", "p1"):
                require(key in line, f"{line_name} is missing '{key}'")
                point = line[key]
                require(
                    isinstance(point, list) and len(point) == 2,
                    f"{line_name}.{key} must be an array of two coordinates"
                )

                for i, value in enumerate(point):
                    require(
                        isinstance(value, (str, int, float)) and not isinstance(value, bool),
                        f"{line_name}.{key}[{i}] must be a string or number"
                    )

    return config


# ============================================================
# Load main configuration
# ============================================================

def load_config(config_name, config_dir=CONFIG_DIR):
    path = get_config_path(config_name, config_dir)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        default_text = make_default_config(path.stem)
        path.write_text(default_text, encoding="utf-8")
        print(f"Created default configuration: {path}")

    try:
        with path.open("rb") as file:
            config = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"Invalid TOML in '{path}': {error}") from error
    try:
        validate_config(config)
    except ConfigError as error:
        raise ConfigError(f"Invalid configuration in '{path}': {error}") from error
    return config


# ============================================================
# Solver display names
# ============================================================

def load_solver_name_config(config_path):
    path = get_solver_names_path(config_path)
    if not path.exists():
        return {}
     
    try:
        with path.open("rb") as file:
            config = tomllib.load(file)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"Invalid solver-name TOML in '{path}': {error}") from error

    names = config.get("solver_names", {})
    if not isinstance(names, dict):
        raise ConfigError(f"'solver_names' in '{path}' must be a table")
    if not all(isinstance(key, str) and isinstance(value, str) for key, value in names.items()):
        raise ConfigError(f"All solver names in '{path}' must be strings")

    return names


def save_solver_name_config(config_path, names):
    path = get_solver_names_path(config_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# ============================================================",
        "# Solver display names",
        "# ============================================================",
        "#",
        "# This file is automatically regenerated every time the",
        "# plotting program runs.",
        "#",
        "# Solvers no longer present in the loaded datasets are",
        "# removed. Newly discovered solvers are added automatically.",
        "#",
        "# You can modify the display names below. Your custom names",
        "# are preserved as long as the corresponding solver exists.",
        "#",
        "",
        "[solver_names]",
    ]
    for solver, name in names.items():
        lines.append(f"{json.dumps(solver, ensure_ascii=False)} = {json.dumps(name, ensure_ascii=False)}")

    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
