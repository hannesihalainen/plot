import csv
import json
import os
import tempfile
import include_exclude_matching
import getfamily
from copy import deepcopy


class Data:
    # Error bit flags
    ERROR_MISSING_ANSWER = 1
    ERROR_MISSING_TIME = 2
    ERROR_EXTRA_LOG = 4
    ERROR_KILLED = 8

    ERROR_FLAGS = (
        ERROR_MISSING_ANSWER,
        ERROR_MISSING_TIME,
        ERROR_EXTRA_LOG,
        ERROR_KILLED,
    )

    def __init__(self):
        self.results = {}
        self.solver_names = {}
        self.root = None
        self.timelimit = None
        self.timestamp = None
        # Global insertion order of all statistic names.
        self.stats_keys = []
        self.tests = set()
        # Solver command read from the run's job scripts: commands[solver].
        # None means the cache predates commands and must be rebuilt.
        self.commands = {}

    def set_root(self, root):
        self.root = root

    def set_timelimit(self, timelimit):
        self.timelimit = timelimit

    def set_timestamp(self, timestamp):
        self.timestamp = timestamp

    # ---------------------------------------------------------
    # Result access
    # Structure: results[solver][test_path][test]
    # ---------------------------------------------------------

    def get_res_dict(self, solver, test_path, test):
        self.solver_names.setdefault(solver, solver)
        return self.results.setdefault(solver, {}).setdefault(test_path, {}).setdefault(test, {})

    def _get_existing_res_dict(self, solver, test_path, test):
        return self.results.get(solver, {}).get(test_path, {}).get(test, {})

    def set_command(self, solver, command):
        old = self.commands.get(solver)
        if old is not None and old != command:
            print(f"Warning: solver {solver!r} has several commands, keeping {old!r}, ignoring {command!r}")
            return
        self.commands[solver] = command

    def get_command(self, solver):
        return (self.commands or {}).get(solver)

    def _filter_commands(self):
        if self.commands is not None:
            self.commands = {k: v for k, v in self.commands.items() if k in self.results}

    def set_solver_name(self, solver, solver_name):
        self.solver_names[solver]=solver_name
    def has_solver(self, solver):
        return solver in self.solver_names
        
    def get_solver_name(self, solver):
        return self.solver_names[solver]
        
    def get_solver_names(self):
        return self.solver_names

    def set_killed(self, solver, test_path, test, killed=True):
        res = self.get_res_dict(solver, test_path, test)
        res["killed"] = bool(killed)

    def is_killed(self, solver, test_path, test):
        res = self._get_existing_res_dict(solver, test_path, test)
        return res.get("killed", False)

    def set_unsupported(self, solver, test_path, test, value):
        res = self.get_res_dict(solver, test_path, test)
        res["unsupported"] = value

    def set_answer(self, solver, test_path, test, value):
        res = self.get_res_dict(solver, test_path, test)
        res["answer"] = value

    def has_answer(self, solver, test_path, test):
        res = self._get_existing_res_dict(solver, test_path, test)
        return "answer" in res

    def get_answer(self, solver, test_path, test):
        res = self._get_existing_res_dict(solver, test_path, test)
        return res["answer"]

    def add_log_e_extra(self, solver, test_path, test, line):
        res = self.get_res_dict(solver, test_path, test)
        res.setdefault("log_e_extra", []).append(line)

    def set_last_line(self, solver, test_path, test, line):
        res = self.get_res_dict(solver, test_path, test)
        res["last_line"] = line

    def set_time(self, solver, test_path, test, real, user, sys):
        res = self.get_res_dict(solver, test_path, test)
        res["real_time"] = real
        res["user_time"] = user
        res["sys_time"] = sys

    def set_stat(self, solver, test_path, test, stat_name, stat_value):
        res = self.get_res_dict(solver, test_path, test)
        stats = res.setdefault("stats", {})

        if stat_name not in stats:
            stats[stat_name] = stat_value
            if stat_name not in self.stats_keys:
                self.stats_keys.append(stat_name)
        else:
            stats[stat_name] = stat_value


    def prepare(self):
        self.tests = set()

        # (path, test) pairs where some solver has no user_time
        # (e.g. log_e missing or incomplete)
        no_time = set()

        # Collect all (path, test) pairs and prepare execution times
        for solver_results in self.results.values():
            for path, data in solver_results.items():
                for test, res in data.items():
                    self.tests.add((path, test))

                    if res.get("user_time") is None:
                        no_time.add((path, test))
                        continue

                    if "answer" not in res:
                        res["time"] = self.timelimit
                    else:
                        res["time"] = min(res["user_time"], self.timelimit)

        # Find pairs missing from at least one solver
        missing = set()

        for solver_results in self.results.values():
            available = {
                (path, test)
                for path, data in solver_results.items()
                for test in data
            }
            #print(self.tests - available)
            missing.update(self.tests - available)

        # Count missing pairs
        self.missing = len(missing)
        #print("Missing tests:", missing)
        print("Number of missing tests:", self.missing)

        # Count pairs lacking user_time (not already counted as missing)
        no_time -= missing
        self.missing_time = len(no_time)
        print("Number of tests with missing user_time:", self.missing_time)

        removed = missing | no_time

        # Remove incomplete pairs from all solvers
        for solver_results in self.results.values():
            for path in list(solver_results):
                data = solver_results[path]

                for test in list(data):
                    if (path, test) in removed:
                        del data[test]

                # Remove empty paths
                if not data:
                    del solver_results[path]
                    
        self.solver_names = {k: v for k, v in self.solver_names.items() if k in self.results}
        self._filter_commands()

                    
    # ---------------------------------------------------------
    # Serialization
    # ---------------------------------------------------------

    def to_dict(self):
        return {
            "root": self.root,
            "timelimit": self.timelimit,
            "timestamp": self.timestamp,
            "stats-keys": self.stats_keys,
            "commands": self.commands,
            "results": self.results,
        }

    def from_dict(self, obj, include_solvers, exclude_solvers):
        if not isinstance(obj, dict):
            raise ValueError("Invalid Data format")

        results = obj.get("results")
        if not isinstance(results, dict):
            raise ValueError("Invalid results structure")

        stats_keys = obj.get("stats-keys")
        if not isinstance(stats_keys, list) or not all(isinstance(key, str) for key in stats_keys):
            raise ValueError("Invalid stats-keys")

        # Caches written before commands were stored lack the key;
        # keep None so that load_data can rebuild them from raw data.
        commands = obj.get("commands")
        if commands is not None and (
            not isinstance(commands, dict)
            or not all(isinstance(k, str) and isinstance(v, str) for k, v in commands.items())
        ):
            raise ValueError("Invalid commands")

        # Validate results[solver][path][test].
        for solver, solver_results in results.items():
            self.solver_names.setdefault(solver, solver)
            if not isinstance(solver_results, dict):
                raise ValueError("Invalid path structure")
            for paths in solver_results.values():
                if not isinstance(paths, dict):
                    raise ValueError("Invalid test structure")
                for result in paths.values():
                    if not isinstance(result, dict):
                        raise ValueError("Invalid result entry")
                    if "stats" in result and not isinstance(result["stats"], dict):
                        raise ValueError("Invalid stats structure")

        # Ensure the stored key order also covers any statistics present
        # in results, while retaining the explicitly stored order.
        known_keys = set(stats_keys)
        for solver_results in results.values():
            for paths in solver_results.values():
                for test in paths.values():
                    for key in test.get("stats", {}):
                        if key not in known_keys:
                            stats_keys.append(key)
                            known_keys.add(key)

        self.results = {
            solver: solver_results
            for solver, solver_results in results.items()
            if include_exclude_matching.matches_pattern(solver, include_solvers, exclude_solvers)
        }
        self.root = obj.get("root")
        self.timelimit = obj.get("timelimit")
        self.timestamp = obj.get("timestamp")
        self.stats_keys = stats_keys
        self.commands = commands
        self._filter_commands()

    def filter_solvers(self, include_solvers, exclude_solvers):
        self.results = {
            solver: solver_results
            for solver, solver_results in self.results.items()
            if include_exclude_matching.matches_pattern(solver, include_solvers, exclude_solvers)
        }
        self.solver_names = {k: v for k, v in self.solver_names.items() if k in self.results}
        self._filter_commands()

    def save_to_file(self, filename):
        filename = os.path.abspath(filename)
        directory = os.path.dirname(filename)

        fd, tmp_filename = tempfile.mkstemp(dir=directory, prefix=".data_", suffix=".tmp", text=True,)

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False, allow_nan=False,)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())

            os.replace(tmp_filename, filename)

        except BaseException:
            try:
                os.unlink(tmp_filename)
            except FileNotFoundError:
                pass
            raise

    def load_from_file(self, filename, include_solvers, exclude_solvers):
        with open(filename, "rb") as f:
            obj = json.loads(f.read())
        self.from_dict(obj, include_solvers, exclude_solvers)

    # ---------------------------------------------------------
    # Merge
    # ---------------------------------------------------------

    def merge(self, data, prefix_solver_other=""):
        if not isinstance(data, Data):
            raise TypeError("data must be a Data instance")
        if self.timelimit is None:
            self.timelimit = data.timelimit
        if self.timelimit != data.timelimit:
            raise ValueError(
                f"Cannot merge Data with different timelimits: "
                f"{self.timelimit!r} != {data.timelimit!r}"
            )
            
        merged = deepcopy(self.results)

        for solver, paths in data.results.items():
            new_solver = prefix_solver_other + solver
            if new_solver in merged:
                raise ValueError(f"Solver conflict: {new_solver!r}")
            self.solver_names[new_solver] = data.solver_names[solver]
            
            merged[new_solver] = deepcopy(data.results[solver])

            command = data.get_command(solver)
            if command is not None:
                if self.commands is None:
                    self.commands = {}
                self.commands[new_solver] = command

        self.results = merged

        # Preserve statistic order: existing keys first, then keys
        # first encountered in the merged-in Data object.
        for key in data.stats_keys:
            if key not in self.stats_keys:
                self.stats_keys.append(key)



    # ---------------------------------------------------------
    # CSV export helpers
    # ---------------------------------------------------------


    @staticmethod
    def _get_csv_result(result):
        """Return SAT, UNSAT, or an integer objective; otherwise empty."""
        if result is None or "answer" not in result:
            return ""

        answer = result["answer"]

        if isinstance(answer, bool):
            return ""
            
        if isinstance(answer, int):
            return answer

        if isinstance(answer, str):
            answer = answer.strip()
            if answer.upper() in ("SAT", "UNSAT"):
                return answer.upper()
            try:
                return int(answer)
            except ValueError:
                return ""

        return ""

    def _get_solver_csv_data(self, result):
        limit = self.timelimit
        if limit is None:
            raise ValueError("Timelimit must be set before exporting CSV")

        if result is None:
            return limit + 4, "", self.ERROR_MISSING_TIME

        error = 0
        user_time = result.get("user_time")

        if user_time is None:
            error |= self.ERROR_MISSING_TIME
        elif "answer" not in result and user_time < limit:
            error |= self.ERROR_MISSING_ANSWER

        if result.get("log_e_extra"):
            error |= self.ERROR_EXTRA_LOG

        killed = bool(result.get("killed", False))
        unsupported = bool(result.get("unsupported", False))

        if killed:
            error |= self.ERROR_KILLED

        answer = self._get_csv_result(result)

        if user_time is None:
            runtime = limit + 4
        elif killed:
            runtime = limit + 2
        elif unsupported:
            runtime = limit + 3
        elif user_time > limit:
            runtime = limit
        elif "answer" not in result:
            runtime = limit + 1
        else:
            runtime = user_time

        return runtime, answer, error

    @staticmethod
    def _is_opt_answer(answer):
        return isinstance(answer, int) and not isinstance(answer, bool)

    def _collect_csv_rows(self, solvers):
        """Build shared per-instance data used by all three CSV exports."""
        instances = set()

        for solver in solvers:
            for path, tests in self.results[solver].items():
                for test in tests:
                    instances.add((path, test))

        rows = []
        families = {}

        for path, test in sorted(instances):
            family = getfamily.get_family(path, test)

            row = {
                "family": family,
                "path": path,
                "instance": test,
            }

            answers = []
            combined_error = 0
            solver_data = {}

            for solver in solvers:
                result = self._get_existing_res_dict(solver, path, test)
                if not result:
                    # An absent result must be distinguished from an
                    # existing empty result for the missing-time flag.
                    result = None

                runtime, answer, error = self._get_solver_csv_data(result)

                row[f"runtime_{solver}"] = runtime
                row[f"result_{solver}"] = answer
                row[f"error_{solver}"] = error

                combined_error |= error

                if answer != "":
                    answers.append(answer)

                solver_data[solver] = {
                    "result": result,
                    "runtime": runtime,
                    "answer": answer,
                    "error": error,
                    "time_real": result.get("real_time") if result else None,
                    "time_user": result.get("user_time") if result else None,
                    "time_sys": result.get("sys_time") if result else None,
                }

            row["answers_different"] = len(set(answers)) > 1
            row["any_error"] = combined_error != 0
            row["combined_error"] = combined_error
            row["_solver_data"] = solver_data

            rows.append(row)
            families.setdefault(family, []).append(row)

        return rows, families



    # ---------------------------------------------------------
    # CSV export
    # ---------------------------------------------------------

    def export_csvs(self, dir_name):
        if self.timelimit is None:
            raise ValueError("Timelimit must be set before exporting CSV")

        os.makedirs(dir_name, exist_ok=True)

        solvers = sorted(self.results)
        rows, families = self._collect_csv_rows(solvers)

        # -----------------------------------------------------
        # results.csv
        # -----------------------------------------------------

        header = ["family", "path", "instance"]

        header.extend(f"runtime_{solver}" for solver in solvers)
        header.extend(f"result_{solver}" for solver in solvers)
        header.extend(f"error_{solver}" for solver in solvers)

        header.extend(["answers_different", "any_error", "combined_error",])

        results_filename = os.path.join(dir_name, "results.csv")

        with open(results_filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=header)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: row[key] for key in header})

        # -----------------------------------------------------
        # results_family.csv
        # -----------------------------------------------------

        family_header = [
            "family",
            "nb_instances",
            "nb_sat",
            "nb_unsat",
            "nb_opt",
            "nb_ansdif",
        ]

        for solver in solvers:
            family_header.extend([
                f"nb_solved:{solver}",
                f"nb_solved_sat:{solver}",
                f"nb_solved_unsat:{solver}",
                f"nb_solved_opt:{solver}",
                f"nb_unsupported:{solver}",
                f"avg_time:{solver}",
            ])

        family_header.extend(f"nb_errors_{flag}" for flag in self.ERROR_FLAGS)

        def summarize(family, family_rows):
            summary = {
                "family": family,
                "nb_instances": len(family_rows),
                "nb_sat": 0,
                "nb_unsat": 0,
                "nb_opt": 0,
                "nb_ansdif": 0,
            }

            solver_stats = {
                solver: {
                    "solved": 0,
                    "sat": 0,
                    "unsat": 0,
                    "opt": 0,
                    "unsupported": 0,
                    "times": [],
                }
                for solver in solvers
            }

            error_counts = {flag: 0 for flag in self.ERROR_FLAGS}

            for row in family_rows:
                answers = [
                    row[f"result_{solver}"]
                    for solver in solvers
                    if row[f"result_{solver}"] != ""
                ]

                if "SAT" in answers:
                    summary["nb_sat"] += 1
                if "UNSAT" in answers:
                    summary["nb_unsat"] += 1
                if any(self._is_opt_answer(a) for a in answers):
                    summary["nb_opt"] += 1
                if row["answers_different"]:
                    summary["nb_ansdif"] += 1

                combined_error = row["combined_error"]
                for flag in self.ERROR_FLAGS:
                    if combined_error & flag:
                        error_counts[flag] += 1

                for solver in solvers:
                    data = row["_solver_data"][solver]
                    result = data["result"]
                    answer = data["answer"]

                    unsupported = (result is not None and bool(result.get("unsupported", False)))
                    killed = (result is not None and bool(result.get("killed", False)))

                    s = solver_stats[solver]

                    if unsupported:
                        s["unsupported"] += 1

                    solved = answer != "" and not unsupported and not killed
                    if not solved:
                        continue

                    s["solved"] += 1

                    if answer == "SAT":
                        s["sat"] += 1
                    elif answer == "UNSAT":
                        s["unsat"] += 1
                    elif self._is_opt_answer(answer):
                        s["opt"] += 1

                    # Use actual user time, capped at the timelimit.
                    user_time = data["time_user"]
                    if user_time is not None:
                        s["times"].append(min(user_time, self.timelimit))

            for solver in solvers:
                s = solver_stats[solver]
                times = s["times"]

                summary[f"nb_solved:{solver}"] = s["solved"]
                summary[f"nb_solved_sat:{solver}"] = s["sat"]
                summary[f"nb_solved_unsat:{solver}"] = s["unsat"]
                summary[f"nb_solved_opt:{solver}"] = s["opt"]
                summary[f"nb_unsupported:{solver}"] = s["unsupported"]
                summary[f"avg_time:{solver}"] = (
                    sum(times) / len(times) if times else ""
                )

            for flag in self.ERROR_FLAGS:
                summary[f"nb_errors_{flag}"] = error_counts[flag]

            return summary

        family_filename = os.path.join(dir_name, "results_family.csv")

        with open(family_filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=family_header)
            writer.writeheader()

            for family in sorted(families):
                writer.writerow(summarize(family, families[family]))

            writer.writerow(summarize("all", rows))

        # -----------------------------------------------------
        # stats_<solver>.csv
        # -----------------------------------------------------

        stats_filenames = []

        for solver in solvers:
            # Own solver's raw times, followed by the reported
            # runtime columns for every other solver.
            stats_header = [
                "family",
                "path",
                "test_name",
                "time_real",
                "time_user",
                "time_sys",
                "time",
            ]

            stats_header.extend(
                f"time_{other_solver}"
                for other_solver in solvers
                if other_solver != solver
            )

            stats_header.extend(["result", "error", "answers_different", "any_error", "combined_error",])

            # Preserve the global order in which set_stat() first
            # encountered each statistic name.
            stats_header.extend(self.stats_keys)

            stats_filename = os.path.join(dir_name, f"stats_{solver}.csv")

            with open(stats_filename, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=stats_header,
                    extrasaction="ignore",
                )
                writer.writeheader()

                for row in rows:
                    own = row["_solver_data"][solver]
                    result = own["result"]

                    stat_values = (
                        result.get("stats", {})
                        if result is not None
                        else {}
                    )

                    stat_row = {
                        "family": row["family"],
                        "path": row["path"],
                        "test_name": row["instance"],
                        "time_real": own["time_real"],
                        "time_user": own["time_user"],
                        "time_sys": own["time_sys"],
                        "time": own["runtime"],
                        "result": own["answer"],
                        "error": own["error"],
                        "answers_different": row["answers_different"],
                        "any_error": row["any_error"],
                        "combined_error": row["combined_error"],
                    }

                    for other_solver in solvers:
                        if other_solver != solver:
                            stat_row[f"time_{other_solver}"] = (
                                row[f"runtime_{other_solver}"]
                            )

                    for key in self.stats_keys:
                        stat_row[key] = stat_values.get(key, "")

                    writer.writerow(stat_row)

            stats_filenames.append(stats_filename)

        # -----------------------------------------------------
        # commands.csv
        # -----------------------------------------------------

        commands_filename = os.path.join(dir_name, "commands.csv")

        with open(commands_filename, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["solver", "name", "command"])
            for solver in solvers:
                writer.writerow([
                    solver,
                    self.solver_names.get(solver, solver),
                    self.get_command(solver) or "",
                ])

        return (
            results_filename,
            family_filename,
            stats_filenames,
            commands_filename,
        )
