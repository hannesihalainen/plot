# Read the solver id and solver command from a SLURM job script
# (<root>/scripts/job_*.sh in a run archive).
#
# Two script styles are supported:
#
#   LOG_PATH="$LOG_DIR/$INSTANCE_NAME/<solver>"
#   COMMAND=(/path/to/solver --opt "$file")
#   (time -p timeout -sTERM 4500 "${COMMAND[@]}") 1>"$LOG_FILE" 2>"$ELOG_FILE";
#
# and the older inline form:
#
#   LOG_PATH=$LOG_DIR"/"$INSTANCE_NAME"/<solver>"
#   (time -p timeout -sTERM 4500 /path/to/solver --opt $file) 1>"$LOG_FILE" 2>"$ELOG_FILE";

import re

_LOG_PATH_RE = re.compile(r"^\s*LOG_PATH=(.*?)\s*$", re.MULTILINE)
_COMMAND_RE = re.compile(r"^\s*COMMAND=\((.*)\)\s*$", re.MULTILINE)
_TIMEOUT_RE = re.compile(
    r"\(\s*time\s+(?:-p\s+)?timeout\s+(?:-\S+\s+)*\S+\s+(.*?)\)\s*[12]?>",
)


def _normalize(command):
    return " ".join(command.split())


def parse_job_script(text):
    """Return (solver, command); either may be None if not found."""
    solver = None
    match = _LOG_PATH_RE.search(text)
    if match:
        log_path = match.group(1).replace('"', "").replace("'", "").rstrip("/")
        solver = log_path.rsplit("/", 1)[-1] or None

    command = None
    match = _COMMAND_RE.search(text)
    if match:
        command = _normalize(match.group(1))
    else:
        match = _TIMEOUT_RE.search(text)
        if match:
            command = _normalize(match.group(1))

    return solver, command
