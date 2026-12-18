# Plot Configuration Expression Syntax

This document describes the expression syntax used by the plotting
configuration.

Expressions are evaluated in different scopes. The variables available
depend on where the expression is used.

## 1. Basic syntax

Expressions are written inside curly brackets:

``` yaml
value: "{timelimit}"
value: "{$0.runtime}"
value: "{$0.runtime / 2}"
label: "Runtime: {$0.runtime}"
```

Text outside curly brackets is literal text. A value without an
expression is not evaluated as Python.

The evaluator uses Python `eval()` with an empty `__builtins__`
dictionary and the variables provided by the current scope. This is not
a complete security sandbox; configuration expressions should be
trusted.

## 2. Scopes

Depending on the evaluated value, different variables to reference are available.
Filename: 

## 2. Solver field references

Use this syntax to access a field from a solver result:

``` text
$INDEX.FIELD
```

A solver reference is interpreted only when it occurs inside an
expression in curly brackets.

Examples:

``` yaml
value: "{$0.runtime}"
value: "{$1.solved}"
value: "{$0.runtime / $1.runtime}"
```

-   `INDEX` is a zero-based index into the solver-results array for the
    current scope.
-   `FIELD` is matched using `\w+` (letters, digits and underscores).
-   The field is retrieved with `get_field()`: first from the result
    dictionary itself, then from its `stats` dictionary.
-   If the index is greater than or equal to the solver-results array
    length, the reference is replaced with `None`.

A solver reference outside braces is literal text:

``` yaml
label: "$0.runtime"       # literal text
label: "Runtime: {$0.runtime}"  # expression is evaluated
```

## 3. Filter scope

The `filter` expression is evaluated for each test instance.

Available variables:

  Variable                Meaning
  ----------------------- ----------------------------------------------------
  `timelimit`             Configured time limit
  `$0.FIELD`              Field from the first solver result
  `$1.FIELD`              Field from the second solver result, when supplied
  `$2.FIELD` and onward   Further solver results, when supplied
  `test`                  Instance name
  `test_path`             Instance path
  `family`                Benchmark family of the instance
  `answer`                First answer of any of the solvers (`$0`, `$1`,
                          ...), or `None` if no solver has an answer

The same variables are available in the `x`/`y`/`z` `value` expressions
and in the `group` expression, which are evaluated for each instance in
the same way.

`answer` is `"SAT"` or `"UNSAT"` for decision problems and the integer
objective value for optimization problems (`o <int>` lines). Runs that
end with `OPTIMUM FOUND`, `UNKNOWN` or `UNSUPPORTED` do not set an
answer by themselves. Example, grouping a scatter plot by answer:

``` toml
group = "{answer}"
# or, with a label for instances without an answer:
group = "{answer if answer is not None else 'no answer'}"
```

### Line plot filters

For a line plot, the solver-results array contains one result: the
current solver's result. Thus `$0.FIELD` refers to the current solver.

``` yaml
filter: "{$0.solved and $0.runtime < timelimit}"
```

### Scatter plot filters

For a scatter plot, the array contains the x solver first, the y solver
second, followed by any configured `extra_solvers`.

``` yaml
filter: "{$0.solved and $1.solved}"
```

## 4. Line plot value scope

Line plots support `x.value`, `y.value` and optional `z.value`. These
expressions are evaluated for each selected solver and test instance.

Available variables:

  Variable      Meaning
  ------------- ----------------------------------------
  `timelimit`   Configured time limit
  `$0.FIELD`    Field from the current solver's result

Example:

``` yaml
x:
  value: "{$0.runtime}"
y:
  value: "{$0.memory}"
z:
  value: "{$0.nodes}"
```

The `z` configuration is optional and defaults to the string `"0"`.

If the evaluated x or y value is `None`, that point is skipped. The
collected coordinates are converted to floating-point numbers.

## 5. Line plot sorting

The optional plot-level `sort` setting determines which coordinate is
used to sort the collected points.

  Setting   Sort key
  --------- ---------------------------
  `x`       x coordinate (`point[0]`)
  `y`       y coordinate (`point[1]`)
  `z`       z coordinate (`point[2]`)

Default:

``` yaml
sort: x
```

For example:

``` yaml
sort: y
```

The implementation expects one of `x`, `y` or `z`.

## 6. Line plot `value_after_sort` scope

After sorting, the line plot can calculate new x and y values using
`x.value_after_sort` and `y.value_after_sort`.

Available variables:

  Variable      Meaning
  ------------- ----------------------------------------------------------
  `timelimit`   Configured time limit
  `_i`          Zero-based index of the current point in the sorted list
  `_v`          Coordinate array currently being transformed
  `x`           Array of original x coordinates
  `y`           Array of original y coordinates
  `@`           Shorthand intended to represent `_i`
  `%`           Shorthand intended to represent `_v[_i]`

For the x transformation, `_v` is the original x-coordinate array. For
the y transformation, `_v` is the original y-coordinate array.

If `value_after_sort` is omitted, it defaults to `%`, meaning the
current coordinate is retained.

Examples of intended expressions:

``` yaml
x:
  value_after_sort: "%"

y:
  value_after_sort: "{@ + 1}"

x:
  value_after_sort: "{% / 1000}"

y:
  value_after_sort: "{y[@] / x[@]}"
```

**Implementation note:** In the uploaded implementation, `@` and `%` are
replaced with brace-containing strings after the outer expression has
already been extracted. As a result, these shorthand examples may fail
when evaluated. To implement the intended behavior, replace `@` with
`_i` and `%` with `_v[_i]` directly in the extracted Python expression,
without adding another pair of braces.

Solver references should not be used in `value_after_sort`: this scope
supplies `[None]` as the solver-results array.

## 7. Axis range scope

An axis can define a two-element `range`. Each endpoint is evaluated
with the following variables:

  Variable      Meaning
  ------------- ------------------------------
  `timelimit`   Configured time limit
  `min_x`       Minimum plotted x coordinate
  `max_x`       Maximum plotted x coordinate
  `min_y`       Minimum plotted y coordinate
  `max_y`       Maximum plotted y coordinate

Example:

``` yaml
x:
  range:
    - "0"
    - "{max_x * 1.1}"

y:
  range:
    - "0"
    - "{max_y + 10}"
```

Each endpoint is converted to `float`. If an endpoint evaluates to
`None`, the range evaluation returns `None`.

For scatter plots, valid x and y ranges are required by the plotting
code.

## 8. Scatter plot value scope

Scatter plot `x.value` and `y.value` expressions are evaluated for each
test instance and configured solver pair.

The solver-results array is ordered as follows:

  Index   Result
  ------- -----------------------------------
  `$0`    X solver result
  `$1`    Y solver result
  `$2`    First additional solver result
  `$3`    Second additional solver result
  ...     Further additional solver results

Available additional variable:

  Variable      Meaning
  ------------- -----------------------
  `timelimit`   Configured time limit

Example:

``` yaml
x:
  value: "{$0.runtime}"
y:
  value: "{$1.runtime}"

filter: "{$0.solved and $1.solved}"
```

Additional solver results can be supplied with the plot's
`extra_solvers` setting.

## 9. Scatter plot line scope

The plot-level `lines` entries are evaluated using these variables:

  Variable      Meaning
  ------------- -----------------------
  `timelimit`   Configured time limit
  `x_min`       Minimum x coordinate
  `x_max`       Maximum x coordinate
  `y_min`       Minimum y coordinate
  `y_max`       Maximum y coordinate

Example:

``` yaml
lines:
  - x0: "0"
    y0: "0"
    x1: "{x_max}"
    y1: "{y_max}"
```

Each value in a line entry is evaluated separately. A line is included
only if all its values are non-`None`.

**Note:** The scatter-line scope uses `x_min` / `x_max` / `y_min` /
`y_max`, whereas the axis-range scope uses `min_x` / `max_x` / `min_y` /
`max_y`.

## 10. Scatter plot title, labels and filename

The scatter plot title, x/y labels and filename are evaluated with a
solver-metadata array rather than solver-result dictionaries.

Available metadata fields:

  Reference              Meaning
  ---------------------- ---------------------------------
  `$0.id`                X solver identifier
  `$0.name`              X solver display name
  `$1.id`                Y solver identifier
  `$1.name`              Y solver display name
  `$2.id` and onward     Additional solver identifiers
  `$2.name` and onward   Additional solver display names

Example:

``` yaml
title: "{$0.name} vs {$1.name}"
filename: "{$0.id}_vs_{$1.id}"

x:
  label: "{$0.name} runtime"

y:
  label: "{$1.name} runtime"
```

These are metadata references, not fields from a test's solver-result
dictionary.

## 11. Axis tics

An axis (`x` or `y`, in line and scatter plots) can define labelled
tics with three optional keys:

  Key              Meaning
  ---------------- ---------------------------------------------------------
  `tics`           List of `[label, position]` pairs
  `tics_replace`   `true`: the tics replace gnuplot's automatic tics;
                   `false` (default): they are added to the automatic tics
  `tics_rotate`    Rotation of the tic labels in degrees

Both the label and the position are evaluated as expressions, with the
same variables as the scatter-line scope (`timelimit`, `min_x`/`max_x`,
`min_y`/`max_y`, `x_min`/`x_max`, `y_min`/`y_max`) and the solver
metadata (`$N.id`, `$N.name`). The position is converted to `float`.

Example: put killed runs at `2*timelimit` and unsupported runs at
`4*timelimit`, and label those positions:

``` toml
[plot.x]
value = "{4*timelimit if $0.unsupported else (2*timelimit if $0.killed else $0.time)}"
scale = "log"
range = [0.1, "{timelimit * 6}"]
tics = [["0.1", "0.1"], ["1", "1"], ["10", "10"], ["100", "100"], ["1000", "1000"],
        ["TL", "{timelimit}"], ["killed", "{2*timelimit}"], ["unsupported", "{4*timelimit}"]]
tics_replace = true
tics_rotate = 45
```

With `tics_replace = false`, labels close to automatic tics may
overlap them; on a log scale, positions such as `timelimit`,
`2*timelimit` and `4*timelimit` are close together, so rotating the
x-axis labels helps.

## 12. Scope quick reference

  -------------------------------------------------------------------------------
  Variable        Filter      Line    After sort Axis range  Scatter    Scatter
                             values                           lines     metadata
  ------------- ---------- ---------- ---------- ---------- ---------- ----------
  `timelimit`      Yes        Yes        Yes        Yes        Yes         No

  `$0.FIELD`       Yes        Yes         No         No         No         No

  `$1.FIELD`     Scatter       No         No         No         No         No
  and onward                                                           

  `_i`              No         No        Yes         No         No         No

  `_v`              No         No        Yes         No         No         No

  `@`               No         No      Intended      No         No         No

  `%`               No         No      Intended      No         No         No

  `x`, `y`          No         No        Yes         No         No         No
  arrays                                                               

  `min_x`,          No         No         No        Yes         No         No
  `max_x`,                                                             
  `min_y`,                                                             
  `max_y`                                                              

  `x_min`,          No         No         No         No        Yes         No
  `x_max`,                                                             
  `y_min`,                                                             
  `y_max`                                                              

  `$N.id`,          No         No         No         No         No        Yes
  `$N.name`                                                            
  -------------------------------------------------------------------------------

## 13. Practical notes

-   Use curly braces for expressions: `{$0.runtime}`, not `$0.runtime`.
-   Solver indices are zero-based.
-   Solver field names use the regular-expression pattern `\w+`.
-   `timelimit` and the other scope variables are available only in the
    scopes listed above.
-   `@` and `%` are intended only for line-plot transformations after
    sorting.
-   The exact available fields depend on the solver result or metadata
    objects.
-   Expressions are evaluated as Python code. Only use trusted
    configuration input.
