import json
import os
import tempfile


class Data:
    def __init__(self):
        self.results = {}
        self.root = None
        self.timelimit = None

    def set_root(self, root):
        self.root = root

    def set_timelimit(self, timelimit):
        self.timelimit = timelimit

    def get_res_dict(self, test_path, test, solver):
        return (
            self.results
            .setdefault(test_path, {})
            .setdefault(test, {})
            .setdefault(solver, {})
        )

    def set_killed(self, test_path, test, solver, killed=True):
        res = self.get_res_dict(test_path, test, solver)
        res["killed"] = bool(killed)

    def is_killed(self, test_path, test, solver):
        res = self.get_res_dict(test_path, test, solver)
        return res.get("killed", False)
        
    def set_unsupported(self, test_path, test, solver, value):
        res = self.get_res_dict(test_path, test, solver)
        res["unsupported"] = value
        
    def set_answer(self, test_path, test, solver, value):
        res = self.get_res_dict(test_path, test, solver)
        res["answer"] = value
        
    def has_answer(self, test_path, test, solver):
        res = self.get_res_dict(test_path, test, solver)
        return res.has_key("answer")
        
    def get_answer(self, test_path, test, solver):
        res = self.get_res_dict(test_path, test, solver)
        return res["answer"]

    def add_log_e_extra(self, test_path, test, solver, line):
        res = self.get_res_dict(test_path, test, solver)
        res.setdefault("log_e_extra", []).append(line)

    def set_last_line(self, test_path, test, solver, line):
        res = self.get_res_dict(test_path, test, solver)
        res["last_line"] = line


    def set_time(self, test_path, test, solver, real, user, sys):
        res = self.get_res_dict(test_path, test, solver)
        res["time"] = (real, user, sys)


    def set_stat(self, test_path, test, solver, stat_name, stat_value):
        res = self.get_res_dict(test_path, test, solver)
        res.setdefault("stats", {})[stat_name] = stat_value

    def to_dict(self):
        """Convert Data to a JSON-compatible dictionary."""
        return {
            "version": 1,
            "root": self.root,
            "timelimit": self.timelimit,
            "results": self.results,
        }

    def from_dict(self, obj):
        """Reconstruct Data from a validated JSON dictionary."""
        if not isinstance(obj, dict):
            raise ValueError("Invalid Data format")

        if obj.get("version") != 1:
            raise ValueError("Unsupported Data format version")

        self.results = obj.get("results")
        if not isinstance(self.results, dict):
            raise ValueError("Invalid results structure")

        # Validate the expected nested dictionary structure.
        for tests in self.results.values():
            if not isinstance(tests, dict):
                raise ValueError("Invalid test structure")
            for solvers in tests.values():
                if not isinstance(solvers, dict):
                    raise ValueError("Invalid solver structure")
                for result in solvers.values():
                    if not isinstance(result, dict):
                        raise ValueError("Invalid result entry")

                    if "time" in result:
                        t = result["time"]
                        if not isinstance(t, list) or len(t) != 3:
                            raise ValueError("Invalid time value")
                        result["time"] = tuple(t)

        self.root = obj.get("root")
        self.timelimit = obj.get("timelimit")

        
    def merge(self, data, prefix_solver_other=""):
        """Merge another Data object into this one.

        Solver names from data are prefixed with prefix_solver_other.
        Existing entries are never overwritten.
        """
        if not isinstance(data, Data):
            raise TypeError("data must be a Data instance")

        if self.timelimit != data.timelimit:
            raise ValueError(
                f"Cannot merge Data with different timelimits: "
                f"{self.timelimit!r} != {data.timelimit!r}"
            )

        # Build and validate the merged results before modifying self.
        merged = {
            path: {
                test: dict(solvers)
                for test, solvers in tests.items()
            }
            for path, tests in self.results.items()
        }

        for path, tests in data.results.items():
            target_tests = merged.setdefault(path, {})

            for test, solvers in tests.items():
                target_solvers = target_tests.setdefault(test, {})

                for solver, result in solvers.items():
                    new_solver = prefix_solver_other + solver

                    if new_solver in target_solvers:
                        raise ValueError(
                            f"Solver conflict at {path!r}, {test!r}: "
                            f"{new_solver!r}"
                        )

                    target_solvers[new_solver] = result.copy()

        # Commit only after the entire merge succeeds.
        self.results = merged
            
        
    def save_to_file(self, filename):
        filename = os.path.abspath(filename)
        directory = os.path.dirname(filename)

        fd, tmp_filename = tempfile.mkstemp(
            dir=directory,
            prefix=".data_",
            suffix=".tmp",
            text=True,
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(
                    self.to_dict(),
                    f,
                    indent=2,
                    ensure_ascii=False,
                    allow_nan=False,
                )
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


    def load_from_file(self, filename):
        with open(filename, "rb") as f:
            obj = json.loads(f.read())
        self.from_dict(obj)


