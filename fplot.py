import re
from pathlib import Path
import include_exclude_matching
import getfamily
import scatterplot
import lineplot
from itertools import product


def get_metadata(data, solver):
    return {"id":solver, "name": data.get_solver_name(solver)}

def get_result(data, solver, test_path, test):
    return {**get_metadata(data, solver), **data.results.get(solver, {}).get(test_path, {}).get(test, {})}

def get_solver_metadatas(data, solver_list):
    return [get_metadata(data, solver) for solver in solver_list]



def get_field(result, field):
    if field in result:
        return result[field]
    return result.get("stats", {}).get(field)


def resolve_tics(axis_config, solvers_metadata, extra):
    """Evaluate the optional axis tic settings.

    tics:         [[label, position], ...]; label and position may contain {...} expressions.
    tics_replace: if true, the tics replace gnuplot's automatic tics instead of being added to them.
    tics_rotate:  rotation of the tic labels in degrees.

    Returns {"tics": [(label, position), ...], "replace": bool, "rotate": float or None}.
    """
    tics = []
    for entry in axis_config.get("tics", []):
        if len(entry) != 2:
            raise ValueError(f"invalid tics entry {entry!r}: expected [label, position]")
        label = evaluate_expression(entry[0], solvers_metadata, extra)
        position = float(evaluate_expression(entry[1], solvers_metadata, extra))
        tics.append((label, position))
    rotate = axis_config.get("tics_rotate")
    return {
        "tics": tics,
        "replace": bool(axis_config.get("tics_replace", False)),
        "rotate": None if rotate is None else float(rotate),
    }


def evaluate_expression(expression, solver_array, extra):
    #print("evaluate_experssion", expression)
    #print("solver_array:", solver_array)
    #print("extra: ", extra)
    if expression is None:
        return None
    expression = str(expression)
    context = dict(extra)

    def replace_solver_field(match):
        solver_index = int(match.group(1))
        field = match.group(2)
        if solver_index >= len(solver_array):
            return "None"

        name = f"_s_{solver_index}_{len(context)}"
        context[name] = get_field(solver_array[solver_index], field)
        return " "+name+" "

    def evaluate_inner(match):
        code = match.group(1)
        # Treat $.variable as $0.variable
        code = re.sub(r"\$\.(\w+)", r"$0.\1", code)
        code = re.sub(r"\$(\d+)\.(\w+)", replace_solver_field,  code)
        if "_i" in context:
            code = code.replace("@", " _i ")
        if "_v" in context and "_i" in context:
            code = code.replace("%", " _v[_i] ")
        value = eval(code, {"__builtins__": {}}, context)
        return str(value)

    # Evaluate innermost expressions until no braces remain.
    while re.search(r"\{([^{}]*)\}", expression):
        expression = re.sub(r"\{([^{}]*)\}", evaluate_inner, expression)

    # Resolve stored values and concatenate literal text.
    expression = re.sub(
        r"_result_\d+|_s_\d+_\d+",
        lambda m: str(context["{" + m.group(0) + "}"]) if "{" + m.group(0) + "}" in context else str(context[m.group(0)]),
        expression,
    )

    return expression







def get_output_filename(plot, output_format):
    filename = Path(plot.get("filename", plot.get("type", "plot")))
    return str(filename.with_suffix(f".{output_format}"))



def get_xyz_data(data, plot_config, solver_name_array):
    print("get_xyz_data", solver_name_array)
    timelimit = data.timelimit
    expression_values = [plot_config.get(axis, {}).get("value", "0") for axis in ("x", "y", "z")]
    filter_expression = plot_config.get("filter", "True")
    group_expression = plot_config.get("group", "$.id")
    plot_data = {}
        
        
    for test_path, tests in data.results[solver_name_array[0]].items():
        for test in tests:
            family = getfamily.get_family(test_path, test)
            results = [get_result(data, solver_name, test_path, test) for solver_name in solver_name_array]
            # First answer given by any of the plot's solvers ($0, $1, ...), or None.
            answer = next((result["answer"] for result in results if result.get("answer") is not None), None)
            extra = {"timelimit": timelimit, "test": test, "test_path": test_path, "family": family, "answer": answer}

            if not eval(evaluate_expression(filter_expression, results, extra)):
                continue
        
            #x, y, z tuple
            values = [evaluate_expression(expression_value, results, extra) for expression_value in expression_values]

            group = evaluate_expression(group_expression, results, extra)
            plot_data.setdefault(group, []).append(tuple(map(float, values)))

    return plot_data
    
def sort_xyz_data(data, plot_config, plot_data):
    axis_configs = [plot_config.get(axis, {}) for axis in ("x", "y", "z")]
    timelimit = data.timelimit
    sort_axis = plot_config.get("sort", "None")
    if sort_axis not in ("x", "y", "z", "None"):
        print(f"Warning: invalid sort value {sort_axis!r}. Using 'None'.")
        sort_axis = "None"

    if sort_axis != "None":
        sort_index = {"x": 0, "y": 1, "z": 2}[sort_axis]
        for points in plot_data.values():
            points.sort(key=lambda point: point[sort_index])

    for group, points in plot_data.items():
        original_values = [[point[i] for point in points] for i in range(3)]
        transformed_points = []

        extra_x = {"timelimit": timelimit, "x": original_values[0], "y": original_values[1], "z": original_values[2], "_v": original_values[0]}
        extra_y = {"timelimit": timelimit, "x": original_values[0], "y": original_values[1], "z": original_values[2], "_v": original_values[1]}
        extra_z = {"timelimit": timelimit, "x": original_values[0], "y": original_values[1], "z": original_values[2], "_v": original_values[2]}
        for index in range(len(points)):
            extra_x["_i"]=index
            extra_y["_i"]=index
            extra_z["_i"]=index
            values = [
                evaluate_expression(axis_configs[0].get("value_after_sort", "{%}"), [], extra_x),
                evaluate_expression(axis_configs[1].get("value_after_sort", "{%}"), [], extra_y),
                evaluate_expression(axis_configs[2].get("value_after_sort", "{%}"), [], extra_z),
            ]
            if all(value is not None for value in values):
                transformed_points.append(tuple(map(float, values)))

        plot_data[group] = transformed_points



def plot(name, data, plot_data, plot_config, solvers_metadata, output_format):
    # data sorting and transforming
    sort_xyz_data(data, plot_config, plot_data)
    
    points = [point for group in plot_data.values() for point in group]
    if not points:
        print("Warning: no points to plot in line plot " + name + "/" + plot_config.get("filename", "") + ", ", solvers_metadata, "will skip")
        return
    xs, ys, zs = zip(*points)
    extra = {"timelimit": data.timelimit, "min_x": min(xs), "max_x": max(xs), "min_y": min(ys), "max_y": max(ys), "min_z": min(zs), "max_z": max(zs)}
    
    x_config, y_config = plot_config.get("x", {}), plot_config.get("y", {})
    x_range, y_range = x_config.get("range", ["{min_x}", "{max_x}"]), y_config.get("range", ["{min_y}", "{max_y}"])
    x_range = [float(evaluate_expression(value, solvers_metadata, extra)) for value in x_range]
    y_range = [float(evaluate_expression(value, solvers_metadata, extra)) for value in y_range]
    extra.update({"x_min": x_range[0], "x_max": x_range[1], "y_min": y_range[0], "y_max": y_range[1]})

    width = int(float(plot_config.get("width", 8))*100)
    height = int(float(plot_config.get("height", 8))*100)

    # order for key
    group_order = plot_config.get("group_order", "size")
    if group_order == "size":
        plot_groups_ordered = sorted(plot_data, key=lambda group: len(plot_data[group]), reverse=True)
    elif group_order == "name":
        plot_groups_ordered = sorted(plot_data, key=str)
    elif group_order == "name_reverse":
        plot_groups_ordered = sorted(plot_data, key=str, reverse=True)
    elif group_order == "None":
        plot_groups_ordered = list(plot_data)
    else:
        print(f"Warning: invalid group_order '{group_order}' in line plot {name}. Using 'size'.")
        plot_groups_ordered = sorted(plot_data, key=lambda group: len(plot_data[group]), reverse=True)
   
    x_tics = resolve_tics(x_config, solvers_metadata, extra)
    y_tics = resolve_tics(y_config, solvers_metadata, extra)

    lines = []
    for line in plot_config.get("lines", []):
        line_values = {
            point: [evaluate_expression(value, solvers_metadata, extra) for value in line[point]]
            for point in ("p0", "p1")
        }
        if all(value is not None for point in line_values.values() for value in point):
            lines.append(line_values) 
         
    filename = evaluate_expression(plot_config.get("filename", ""), solvers_metadata, extra)
    print("plot file ", filename)
    
    plot_type = plot_config.get("type")
    if plot_type == "line":
        lineplot.plot(
            name=name,
            filename=filename,
            data=plot_data,
            datakey_order=plot_groups_ordered,
            titles={group: str(group) for group in plot_data},
            x_range=x_range,
            y_range=y_range,
            title=evaluate_expression(plot_config.get("title", ""), solvers_metadata, extra),
            legend=plot_config.get("legend", True),
            type=output_format,
            width=width,
            height=height,
            x_label=evaluate_expression(x_config.get("label", ""), solvers_metadata, extra),
            y_label=evaluate_expression(y_config.get("label", ""), solvers_metadata, extra),
            logx=x_config.get("scale", "linear") == "log",
            logy=y_config.get("scale", "linear") == "log",
            x_tics=x_tics,
            y_tics=y_tics,
        )
    elif plot_type == "scatter":
        scatterplot.plot(
            name=name, # configuration name
            filename=filename,
            data=plot_data,
            x_range=x_range,
            y_range=y_range,
            x_label=evaluate_expression(x_config.get("label"), solvers_metadata, extra),
            y_label=evaluate_expression(y_config.get("label"), solvers_metadata, extra),
            lines=[(l["p0"][0], l["p0"][1], l["p1"][0], l["p1"][1]) for l in lines],
            title=evaluate_expression(plot_config.get("title", ""), solvers_metadata, extra),
            legend=plot_config.get("legend", ""),
            type=output_format,
            width=width,
            height=height,
            log_x=x_config.get("scale", "linear") == "log",
            log_y=y_config.get("scale", "linear") == "log",
            x_tics=x_tics,
            y_tics=y_tics,
        )

def plot_configured_plot(name, data, plot_config, output_format):
    solvers = plot_config.get("solvers", [])
    if not solvers:
        raise ValueError(f"plot '{plot_config.get('filename', '')}' has no [[plot.solvers]] section")
    solver_names = data.get_solver_names()
    plot_individual = eval(plot_config.get("plot_individual", "False"))
    plot_combined = eval(plot_config.get("plot_combined", "False"))

    solver_matches = [include_exclude_matching.select_matches(solver_names, rule.get("include", ["*"]), rule.get("exclude", [])) for rule in solvers]

    plot_data_combined = {}
    for solver_array in product(*solver_matches):
        plot_data = get_xyz_data(data, plot_config, solver_array)
        if plot_combined:
            for group, points in plot_data.items():
                plot_data_combined.setdefault(group, []).extend(points)
        if plot_individual:
            plot(name, data, plot_data, plot_config, get_solver_metadatas(data, solver_array), output_format)
    if plot_combined:
        plot(name, data, plot_data_combined, plot_config, [], output_format)
    
   
        

"""


def plot_scatter(name, data, plot, output_format):
    solvers = plot_config.get("solvers", [])
    solver_names = data.get_solver_names()

    solver_matches = [include_exclude_matching.select_matches(solver_names, rule.get("include", ["*"]), rule.get("exclude", [])) for rule in solvers]
    
    plot_data = {}
    for solver_array in product(*solver_matches):
        for group, points in get_xyz_data(data, solver_array, plot_config).items():
            
            timelimit = data.timelimit
            x_config = plot["x"]
            y_config = plot["y"]
            filter_expression = plot.get("filter", "True")

            instances = get_instances(data)
            pairs = get_scatter_solver_pairs(data, plot)

            width, height = get_dimensions(plot, 8, 8)
            log_x = x_config.get("scale", "linear") == "log"
            log_y = y_config.get("scale", "linear") == "log"
            group_expression = plot.get("group", "family")
            
            solver_list = [x_solver, y_solver]
            solver_list.extend(plot.get("extra_solvers", []))
            groups = {}
            for test_path, test in instances:
                family = getfamily.get_family(test_path, test)
                extra = {"timelimit": timelimit, "test": test, "test_path": test_path, "family": family}
                solver_results = get_solver_results(data, test_path, test, solver_list)
                
                if not eval(evaluate_expression(filter_expression, solver_results, extra):
                    continue
                    
                x_value = evaluate_expression(x_config["value"], solver_results, extra)
                y_value = evaluate_expression(y_config["value"], solver_results, extra)            
                group = evaluate_expression(group_expression, solver_results, extra)
                groups.setdefault(group, []).append((x_value, y_value))
                
            # compute other values
            solvers_metadata = [get_solver_metadata() for solver in solver_list]

            # compute min and max x values
            xs = [x for group in groups for x,y in groups[group]]
            ys = [y for group in groups for x,y in groups[group]]
            min_x = min(xs)
            max_x = max(xs)
            min_y = min(ys)
            max_y = max(ys)
            # compute x_range and y_range
            x_range = x_config.get("range", ["{min_x}", "{max_x}"])
            y_range = x_config.get("range", ["{min_y}", "{max_y}"])
            extra = {"timelimit": timelimit, "min_x": min_x, "max_x": max_x, "min_y": min_y, "max_y": max_y}
            x_range = [float(evaluate_expression(i, solver_metadata, extra) for i in x_range]
            y_range = [float(evaluate_expression(i, solver_metadata, extra) for i in y_range]

            extra.update({"x_min": x_range[0], "x_max": x_range[1], "y_min": y_range[0], "y_max": y_range[1]})
            
            lines = []
            for line in plot.get("lines", []):
                line_values = {}
                for key, value in line.items():
                    evaluated = evaluate_expression(value, solver_metadata, extra)
                    line_values[key] = evaluated
                if all(value is not None for value in line_values.values()):
                    lines.append(line_values)         

            scatterplot.plot(
                name=name, # configuration name
                filename=evaluate_expression(plot.get("filename", ""), solvers_metadata, extra),
                data=groups,
                x_range=x_range,
                y_range=y_range,
                x_label=evaluate_expression(x_config.get("label"), solvers_metadata, extra),
                y_label=evaluate_expression(y_config.get("label"), solvers_metadata, extra),
                lines=[(l["x0"], l["y0"], l["x1"], l["y1"]) for l in lines],
                title=evaluate_expression(plot.get("title", ""), solvers_metadata, extra),
                legend=plot.get("legend", ""),
                type=output_format,
                width=width,
                height=height,
                log_x=log_x,
                log_y=log_y,
            )
                
def plot_line(name, data, plot, output_format):
    timelimit = data.timelimit
    
    solver_arrays = []
    for plot.get("solvers", []):    
        solver_arrays.append(include_exclude_matching.select_matches(data.get_solver_names(), pair_config.get("include", ["*"]), pair_config.get("exclude", [])))
    
    include = plot.get("solvers_include", ["*"])
    exclude = plot.get("solvers_exclude", [])
    solvers_extend = include_exclude_matching.select_matches(sorted(data.get_solver_names()), include, exclude)
    instances = get_instances(data)
    plot_data = {}

    for solver in solvers:
        solver_metadata = get_solver_metadata(solver)
        for test_path, test in instances:
            family = getfamily.get_family(test_path, test)
            extra = {"timelimit": timelimit, "test": test, "test_path": test_path, "family": family, "solver": solver}
            solver_results = get_solver_results(data, test_path, test, [solver])

            if not eval(evaluate_expression(filter_expression, solver_results, extra)):
                continue

            x_value = evaluate_expression(x_config["value"], solver_results, extra)
            y_value = evaluate_expression(y_config["value"], solver_results, extra)
            z_value = evaluate_expression(z_config["value"], solver_results, extra)

            if x_value is None or y_value is None or z_value is None:
                print("evaluation of x, y or z failed!")
                continue

            group = evaluate_expression(group_expression, solver_results, extra)
            plot_data.setdefault(group, []).append((float(x_value), float(y_value), float(z_value)))

    sort_axis = plot.get("sort", "x")
    if sort_axis not in ("x", "y", "z", "None"):
        print(f"Warning: invalid sort value '{sort_axis}' in line plot {name}. Using 'None'.")
        sort_axis = "None"

    if sort_axis != "None":
        sort_index = {"x": 0, "y": 1, "z": 2}[sort_axis]
        for points in plot_data.values():
            points.sort(key=lambda point: point[sort_index])

    for group, points in plot_data.items():
        original_x = [point[0] for point in points]
        original_y = [point[1] for point in points]
        original_z = [point[2] for point in points]
        transformed_points = []

        for index, (x_value, y_value, z_value) in enumerate(points):
            extra = {"timelimit": timelimit, "_i": index, "_v": original_x, "x": original_x, "y": original_y, "z": original_z}
            new_x = evaluate_expression(x_config.get("value_after_sort", "%"), [], extra)
            extra["_v"] = original_y
            new_y = evaluate_expression(y_config.get("value_after_sort", "%"), [], extra)
            extra["_v"] = original_z
            new_z = evaluate_expression(z_config.get("value_after_sort", "%"), [], extra)

            if new_x is not None and new_y is not None and new_z is not None:
                transformed_points.append((float(new_x), float(new_y), float(new_z)))

        plot_data[group] = transformed_points

    xs = [x for points in plot_data.values() for x, y, z in points]
    ys = [y for points in plot_data.values() for x, y, z in points]
    zs = [z for points in plot_data.values() for x, y, z in points]

    if not xs:
        print("Warning: no points to plot in line plot " + name + "/" + plot.get("filename", "") + ", will skip")
        return

    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)

    extra = {"timelimit": timelimit, "min_x": min_x, "max_x": max_x, "min_y": min_y, "max_y": max_y, "min_z": min_z, "max_z": max_z}
    x_range = x_config.get("range", ["{min_x}", "{max_x}"])
    y_range = y_config.get("range", ["{min_y}", "{max_y}"])
    x_range = tuple(float(evaluate_expression(value, [], extra)) for value in x_range)
    y_range = tuple(float(evaluate_expression(value, [], extra)) for value in y_range)
    extra.update({"x_min": x_range[0], "x_max": x_range[1], "y_min": y_range[0], "y_max": y_range[1]})

    width, height = get_dimensions(plot, 14, 6)
    # order for key
    group_order = plot.get("group_order", "size")
    if group_order == "size":
        plot_groups_ordered = sorted(plot_data, key=lambda group: len(plot_data[group]), reverse=True)
    elif group_order == "name":
        plot_groups_ordered = sorted(plot_data, key=str)
    elif group_order == "name_reverse":
        plot_groups_ordered = sorted(plot_data, key=str, reverse=True)
    elif group_order == "None":
        plot_groups_ordered = list(plot_data)
    else:
        print(f"Warning: invalid group_order '{group_order}' in line plot {name}. Using 'size'.")
        plot_groups_ordered = sorted(plot_data, key=lambda group: len(plot_data[group]), reverse=True)
        
    lineplot.plot(
        name=name,
        filename=evaluate_expression(plot.get("filename", ""), [], extra),
        data=plot_data,
        datakey_order=plot_groups_ordered,
        titles={group: str(group) for group in plot_data},
        x_range=x_range,
        y_range=y_range,
        title=evaluate_expression(plot.get("title", ""), [], extra),
        legend=plot.get("legend", True),
        type=output_format,
        width=width,
        height=height,
        x_label=evaluate_expression(x_config.get("label", ""), [], extra),
        y_label=evaluate_expression(y_config.get("label", ""), [], extra),
        logx=x_config.get("scale", "linear") == "log",
        logy=y_config.get("scale", "linear") == "log",
    )



def get_scatter_solver_pairs(data, plot):
    pairs = []
    for pair_config in plot.get("solvers", []):
    return pairs

"""



