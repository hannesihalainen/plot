import tarfile
from pathlib import Path
import include_exclude_matching
import job_script_reader
import log_reader


def read_tar_xz(data, filename, include_solvers, exclude_solvers):
    timelimit = None
    root = None

    # Record the archive's modification timestamp.
    data.set_timestamp(Path(filename).stat().st_mtime)

    with tarfile.open(filename, mode="r|xz") as tar:
        for member in tar:
            if not member.isfile():
                continue

            name = member.name.lstrip("./")
            parts = name.split("/")

            # Discover RUN_NAME.
            if root is None:
                root = parts[0]
                data.set_root(root)

            # Read TIMELIMIT.
            if name == f"{root}/TIMELIMIT":
                f = tar.extractfile(member)
                timelimit = int(f.read().strip())
                data.set_timelimit(timelimit)
                continue

            # Read the solver command from a job script.
            if len(parts) == 3 and parts[0] == root and parts[1] == "scripts" and parts[2].endswith(".sh"):
                f = tar.extractfile(member)
                if f is None:
                    continue
                script = f.read().decode("utf-8", errors="replace")
                solver, command = job_script_reader.parse_job_script(script)
                if solver is None or command is None:
                    print(f"Warning: could not read solver command from {name}")
                    continue
                data.set_command(solver, command)
                continue

            # Ignore everything outside results/.
            if len(parts) < 5 or parts[0] != root or parts[1] != "results":
                continue
                
            log_type = parts[-1]
            
            if log_type not in ("log_o", "log_e"):
                continue

            # Handle result file log_e or log_o
            
            test_path = "/".join(parts[2:-3])
            test = parts[-3]
            solver = parts[-2]
            
            if not include_exclude_matching.matches_pattern(solver, include_solvers, exclude_solvers):
                continue

            f = tar.extractfile(member)
            if f is None:
                continue

            log = f.read().decode("utf-8", errors="replace")

            if log_type == "log_o":
                log_reader.read_log_o(test_path, test, solver, log, data)
            else:
                log_reader.read_log_e(test_path, test, solver, log, data)

    if timelimit is None:
        raise FileNotFoundError("TIMELIMIT not found in archive")

    return timelimit

