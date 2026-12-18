
from pathlib import Path
import subprocess


def _quote(value):
    value = str(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"'{value}'"


def run(plt_file, output_dir=None):
    plt_file = Path(plt_file)
    subprocess.run(["gnuplot", plt_file.name], cwd=output_dir or plt_file.parent, check=True)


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


def plot(name, filename, data, datakey_order, titles, x_range, y_range, title, legend, type, width, height, x_label, y_label, logx, logy, x_tics=None, y_tics=None):
    if type not in ("png", "pdf"):
        raise ValueError("type must be 'png' or 'pdf'")

    # Output directories.
    output_dir = Path("output") / name
    data_dir = output_dir / "data" / filename

    output_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    plt_file = output_dir / f"{filename}.plt"
    output_file = output_dir / f"{filename}.{type}"

    # Write sorted time points and corresponding solved counts.
    plot_commands = []

    for i, key in enumerate(datakey_order):
        data_file = data_dir / f"group_{i}.dat"
        with data_file.open("w") as f:
            for x, y, z in data[key]:
                f.write(f"{x} {y}\n")

            if legend:
                label = (titles[key])
                title_option = f"title {_quote(label)}"
            else:
                title_option = "notitle"

            plot_commands.append(
                f"{_quote(data_file.relative_to(output_dir))} "
                f"using 1:2 with lines linewidth 2 "
                f"{title_option}"
            )

    if not plot_commands:
        raise ValueError("Nothing to plot")

    # Generate Gnuplot script.
    script = []

    if type == "png":
        script.append(f"set terminal pngcairo size {width},{height}")
    else:
        script.append(f"set terminal pdfcairo size {width / 100:.2f}in,{height / 100:.2f}in")

    script.extend([
        f"set output {_quote(output_file.name)}",
        f"set title {_quote(title)}",
        f"set xlabel {_quote(x_label)}",
        f"set ylabel {_quote(y_label)}",
    ])
    if x_range is not None: script.append(f"set xrange [{x_range[0]}:{x_range[1]}]")
    if y_range is not None: script.append(f"set yrange [{y_range[0]}:{y_range[1]}]")
    script.extend([
        "set border",
        "set tics out",
    ])

    if logx:
        script.append("set logscale x")

    if logy:
        script.append("set logscale y")

    script.extend(tics_commands("x", x_tics))
    script.extend(tics_commands("y", y_tics))

    if legend:
        script.append("set key outside")
    else:
        script.append("unset key")

    script.append(
        "plot " + ", \\\n     ".join(plot_commands)
    )

    plt_file.write_text("\n".join(script) + "\n")

    # Execute Gnuplot.
    run(plt_file, output_dir)

