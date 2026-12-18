
import math
import subprocess
from pathlib import Path


def _quote(value):
    """Quote a string for Gnuplot."""
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def _number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"Invalid plot coordinate: {value}")
    return repr(value)

def tics_commands(axis, tics):
    """Gnuplot commands for the labelled tics resolved by fplot.resolve_tics."""
    if not tics:
        return []
    commands = []
    if tics.get("rotate") is not None:
        commands.append(f"set {axis}tics rotate by {tics['rotate']!r} right")
    if tics["tics"]:
        entries = ", ".join(f"{_quote(label)} {float(position)!r}" for label, position in tics["tics"])
        add = "" if tics["replace"] else "add "
        commands.append(f"set {axis}tics {add}({entries})")
    return commands

def run(plt_file, output_dir=None):
    plt_file = Path(plt_file)
    subprocess.run(["gnuplot", plt_file.name], cwd=output_dir or plt_file.parent, check=True,)
    

def plot(name, filename, data, x_range, y_range, x_label, y_label, lines, title, legend, type, width, height, log_x, log_y, x_tics=None, y_tics=None):
    if type not in ("png", "pdf"):
        raise ValueError("type must be 'png' or 'pdf'")

    # Output directories.
    output_dir = Path("output") / name
    data_dir = output_dir / "data" / filename

    output_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    plt_file = output_dir / f"{filename}.plt"
    output_file = output_dir / f"{filename}.{type}"

    # Write point data.
    plot_commands = []
    

    for i, (group, points) in enumerate(data.items()):
        data_file = data_dir / f"group_{i}.dat"

        with data_file.open("w") as f:
            for point in points:
                x = _number(point[0])
                y = _number(point[1])
                f.write(f"{x} {y}\n")

        if points:
            plot_commands.append(
                f"{_quote(data_file.relative_to(output_dir))} "
                f"using 1:2 with points ps point_size lw point_width "
                f"title {_quote(group)}"
            )

    # Write additional lines.
    if lines:
        lines_file = data_dir / "lines.dat"

        with lines_file.open("w") as f:
            for x1, y1, x2, y2 in lines:
                f.write(
                    f"{_number(x1)} {_number(y1)}\n"
                    f"{_number(x2)} {_number(y2)}\n\n"
                )

        plot_commands.append(
            f"{_quote(lines_file.relative_to(output_dir))} "
            f"using 1:2 with lines lc black notitle"
        )

    if not plot_commands:
        raise ValueError("Nothing to plot")

    # Generate Gnuplot script.
    script = []
    if type == "png":
        script.append(
            f"set terminal pngcairo size {width},{height}"
        )
    else:
        script.append(
            f"set terminal pdfcairo size "
            f"{width / 100:.2f}in,{height / 100:.2f}in"
        )

    script.extend([
        f"set output {_quote(output_file.name)}",
        f"set title {_quote(title)}",
        f"set xlabel {_quote(x_label)}",
        f"set ylabel {_quote(y_label)}",
        f"set xrange [{x_range[0]}:{x_range[1]}]",
        f"set yrange [{y_range[0]}:{y_range[1]}]",
        "set border",
        "set tics out",
        "point_size = 1.5",
        "point_width = 3.0",
    ])

    if log_x: script.append("set logscale x")
    if log_y: script.append("set logscale y")
    script.extend(tics_commands("x", x_tics))
    script.extend(tics_commands("y", y_tics))
        
    if legend:
        script.append(f"set key {legend}")
    else:
        script.append("unset key")

    script.append("plot " + ", \\\n     ".join(plot_commands))

    plt_file.write_text("\n".join(script) + "\n")

    # Execute Gnuplot.
    run(plt_file, output_dir)



