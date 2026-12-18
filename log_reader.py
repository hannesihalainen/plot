#read log_e and log_o files
#(standard error and standard output files of a run of a solver)
#


def read_log_o(test_path, test, solver, log_o, data):
    last_line = ""
    for line in log_o.splitlines():
        line = line.strip()
        if not line:
            continue
        last_line = line

        parts = line.split()

        # Solver answer.
        if len(parts) >= 2 and parts[0] == "s":
            answer = " ".join(parts[1:])

            if answer == "SATISFIABLE":
                data.set_answer(solver, test_path, test, "SAT")
            elif answer == "UNSATISFIABLE":
                data.set_answer(solver, test_path, test, "UNSAT")
            elif answer == "OPTIMUM FOUND":
                pass
            elif answer == "UNSUPPORTED":
                data.set_unsupported(solver, test_path, test, True)
                pass
            elif answer == "UNKNOWN":
                pass
            else:
                print(f"Unknown solver answer: {line}")

        # Objective value.
        elif len(parts) == 2 and parts[0] == "o":
            try:
                value = int(parts[1])
                data.set_answer(solver, test_path, test, value)
            except ValueError:
                print(f"Invalid objective value: {line}")

        # Solver statistics.
        elif len(parts) >= 3 and parts[0] == "c" and parts[1] == "SOLVER-STATS":
            # Accepted forms: "name: value" and "name value".
            stat = " ".join(parts[2:])

            if ":" in stat:
                stat_name, stat_value = stat.split(":", 1)
            elif len(parts) >= 4:
                stat_name, stat_value = parts[2], " ".join(parts[3:])
            else:
                print(f"Invalid solver statistic: {line}")
                continue

            stat_name = stat_name.strip()
            stat_value = stat_value.strip()
            data.set_stat(solver, test_path, test, stat_name, stat_value)

        else:
            pass
    data.set_last_line(solver, test_path, test, last_line)

def read_log_e(test_path, test, solver, log_e, data):
    time_real = None
    time_user = None
    time_sys = None

    for line in log_e.splitlines():
        parts = line.split()
        if "Killed" in line:
            data.set_killed(solver, test_path, test, True)
            continue
        if len(parts) == 2:
            key, value = parts

            try:
                if key == "real":
                    time_real = float(value)
                    continue
                elif key == "user":
                    time_user = float(value)
                    continue
                elif key == "sys":
                    time_sys = float(value)
                    continue
            except ValueError:
                print(f"Failed to convert {value} to float in log_e line: {line}")
                print(test_path, test, solver)
                continue
        if line.strip():
            if "Markowitz threshold set to" in line: continue
            elif "WSVECS04 Frhs2" in line: continue
            elif "Repairing basis singularity" in line: continue
            elif " columns superbasic list" in line: continue
            elif "cplex" in line: continue
            data.add_log_e_extra(solver, test_path, test, line)
            #print(f"Unknown log_e line: {line}")
            #print(test_path, test, solver)

    # Store timing if all three values were found.
    if time_real is not None and time_user is not None and time_sys is not None:
        data.set_time(solver, test_path, test, time_real, time_user, time_sys)
