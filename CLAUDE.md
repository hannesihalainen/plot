# CLAUDE.md

## Project overview

A command-line tool that plots benchmark results of SAT, pseudo-Boolean (PB), MaxSAT and MIP solvers. It reads solver run logs from `.tar.xz` archives and caches them as JSON. A TOML configuration file declares which plots to draw. The plots are rendered with **gnuplot**: the tool writes the `.plt` scripts and `.dat` files, then calls the `gnuplot` binary. It does not use matplotlib.

Requirements: Python 3.11+ (uses `tomllib`) and `gnuplot` with cairo terminals (`pngcairo`/`pdfcairo`) on `PATH`. There are no third-party Python dependencies, no tests, and no git repository.

## Running

Run all commands from the project root, because the paths (`configs/`, `raw_data/`, `store/`, `output/`, `csv_data/`) are relative to the current directory.

```bash
python3 plot.py <name> -a            # all plots of configs/<name>.toml
python3 plot.py <name> -c            # only plots tagged "c" (cdf/cactus)
python3 plot.py <name> -o            # only plots tagged "o" (scatter)
python3 plot.py <name> -q            # only plots tagged "q" (statistics)
python3 plot.py <name> --plot TAG    # custom tag (repeatable)
python3 plot.py <name> -C            # also export CSVs to csv_data/<name>/
python3 plot.py <name> --raw         # ignore the JSON cache, re-read the tar.xz
python3 plot.py <name> --format pdf  # default is png
```

If `configs/<name>.toml` does not exist, the tool writes a commented default config (`config.make_default_config`) and uses it.

## Pipeline

1. **`plot.py`**: entry point and CLI. Loads the config, merges every `[[load]]` dataset into one `rdata.Data`, calls `data.prepare()`, syncs solver display names, exports CSVs if `-C` is given, and plots the selected plots through `fplot.plot_configured_plot`.
2. **`config.py`**: TOML loading and validation (`ConfigError`), plus the default config template. It also handles `configs/<name>.solvers.toml`, which maps solver ids to display names. That file is **regenerated on every run**: solvers that no longer exist are dropped, new ones are added, and user edits to names are kept.
3. **`load_data.py`**: loads `store/<name>.json` if it is newer than `raw_data/<name>.tar.xz`. Otherwise it parses the archive and rewrites the cache. A cache without a `commands` key (written before commands were stored) is also rebuilt. Include/exclude solver filters are applied at load time.
4. **`read_tar_xz.py`**: streams the archive. Expected layout: `<root>/TIMELIMIT`, `<root>/scripts/job_*.sh` and `<root>/results/<test_path...>/<test>/<solver>/{log_o,log_e}`. Each job script is parsed by `job_script_reader.py`: the solver id is the last component of `LOG_PATH=`, and the command is the `COMMAND=(...)` array or, in older scripts, the text after `timeout -sTERM N`.
5. **`log_reader.py`**: parses the logs.
   - `log_o` (stdout): `s SATISFIABLE|UNSATISFIABLE|UNSUPPORTED|...`, `o <int>` (objective, stored as the answer), and `c SOLVER-STATS name: value` or `c SOLVER-STATS name value` (stats, stored as strings).
   - `log_e` (stderr): `real/user/sys` times and `Killed`. Any other line goes into `log_e_extra`, except a whitelist of known noise lines.
6. **`rdata.py`**: the `Data` class, which is the central model.
   - Layout: `results[solver][test_path][test] = {answer, real_time, user_time, sys_time, killed, unsupported, stats{}, log_e_extra[], last_line, time}`.
   - `prepare()` computes `time`: `min(user_time, timelimit)` if the run has an answer, otherwise `timelimit`. It also **removes every (path, test) pair** that some solver is missing or that has no `user_time`.
   - `commands[solver]` holds the solver command from the job scripts. It is saved to the JSON, prefixed on merge, and filtered with the solvers.
   - `merge(other, prefix)` adds solvers under a name prefix. The timelimits of both datasets must be equal, and solver names must not clash.
   - `export_csvs(dir)` writes `results.csv`, `results_family.csv`, `stats_<solver>.csv` and `commands.csv` (`solver, name, command`). The runtime column uses sentinels: `limit+1` means no answer, `+2` killed, `+3` unsupported, `+4` missing time. It also writes error bit flags (`ERROR_*`).
7. **`fplot.py`**: the plot engine.
   - `plot_configured_plot` matches each `[[plot.solvers]]` rule to solvers and iterates over the Cartesian product (`$0`, `$1`, ...).
   - With `plot_individual`, each combination is drawn as its own plot. With `plot_combined`, all combinations are merged into one plot.
   - `get_xyz_data` evaluates `filter`, `group` and the x/y/z `value` for each instance. `sort_xyz_data` sorts the points and applies `value_after_sort`.
   - `plot()` resolves the ranges, lines, labels and filename, then dispatches to `lineplot` or `scatterplot`.
   - The large triple-quoted string at the end of the file is **dead legacy code** and is not executed.
8. **`lineplot.py`, `scatterplot.py`**: write `output/<name>/<filename>.plt` and `output/<name>/data/<filename>/*.dat`, then run gnuplot with the working directory set to `output/<name>/`.
9. **`getfamily.py`**: maps an instance path to a benchmark "family" through ordered pattern tables (`fmaps`). A pattern is a list `[prefix, substr..., suffix]`. Earlier tables take priority. The tool prints warnings when a path matches no family or several families.
10. **`include_exclude_matching.py`**: case-sensitive `fnmatch` include/exclude helpers that the loading and plotting stages share.

## Expression syntax in configs

The full reference is in `plot_expression_syntax.md`. In short:

- Text inside `{...}` is evaluated with Python `eval` and an empty `__builtins__`. Text outside the braces is literal. Configs are trusted input.
- `$N.field` refers to a field of solver N's result, falling back to `stats[field]`. `$.field` means `$0.field`. Other available fields are `id` and `name`.
- Variables, which depend on scope:
  - `timelimit`, `test`, `test_path`, `family`, `answer` (first non-None answer among the plot's solvers)
  - after sorting: `@`, the index; `%`, the current axis value; and the lists `x`, `y`, `z`
  - for ranges and lines: `min_x`/`max_x`, `min_y`/`max_y`, `min_z`/`max_z`, then `x_min`/`x_max` and `y_min`/`y_max`, which hold the resolved axis ranges
- `plot_individual` and `plot_combined` are strings that are `eval`'d (`"True"`/`"False"`).
- In `config.py`, the default template is an f-string, so its braces are written doubled (`{{ }}`).

## Directories

- `configs/`: `<name>.toml` (user-edited) and `<name>.solvers.toml` (auto-generated). `configs_old/` holds old configs.
- `raw_data/`: `<name>.tar.xz` run archives and the shell scripts that fetch and compress them.
- `store/`: the JSON cache. It can be regenerated, so it is safe to delete.
- `output/<name>/`: generated plots plus their `.plt`/`.dat` files. `output_old/` holds old outputs.
- `csv_data/<name>/`: CSV exports. `csv_data/csv_viewer.py` is a separate viewer.
- `rdata_old.py`, `o`: legacy and scratch files that the main pipeline does not use.

## Known quirks

- `fplot.get_output_filename` uses `Path`, which is not imported. The function is currently unused.
- `config.validate_config` checks the old `x_include`/`y_include` keys in `plot.solvers`, but the code reads `include`/`exclude`.
- Stats from `SOLVER-STATS` are stored as strings. Convert them in expressions (for example `{float($.conflicts)}`) before using them numerically.
