import json
import re
from pathlib import Path

from .record import LogRecord

_SUBPROCESS_STDOUT_GLOB = "subprocess-*-stdout.txt"
_SUBPROCESS_STDOUT_RE = re.compile(
    r"""
    ^subprocess-
    # child process id written by configure_subprocess_capture
    (?P<pid>\d+)
    -stdout\.txt$
    """,
    re.VERBOSE,
)

SubprocessSnapshotKey = tuple[tuple[Path, int, int], ...]


def subprocess_files_signature(artifact_dir: Path) -> SubprocessSnapshotKey:
    "Return modification metadata for subprocess stdout files to detect updates"

    if not artifact_dir.exists():
        return ()

    entries: list[tuple[Path, int, int]] = []
    for path in sorted(artifact_dir.glob(_SUBPROCESS_STDOUT_GLOB)):
        stat = path.stat()
        entries.append((path, stat.st_mtime_ns, stat.st_size))

    return tuple(entries)


def read_subprocess_records(artifact_dir: Path) -> list[LogRecord]:
    "Parse JSON log lines from subprocess capture files in the artifact dir"

    records: list[LogRecord] = []

    for path in sorted(artifact_dir.glob(_SUBPROCESS_STDOUT_GLOB)):
        pid = _extract_pid(path.name)
        lines = path.read_text(encoding="utf-8").splitlines()
        for line in lines:
            line = line.strip()
            if not line:
                continue

            records.append(_parse_line(line, pid))

    return records


def _extract_pid(filename: str) -> int | None:
    match = _SUBPROCESS_STDOUT_RE.match(filename)
    if match is None:
        return None

    return int(match.group("pid"))


def _parse_line(line: str, pid: int | None) -> LogRecord:
    "Parse a JSON log object, returning an UNKNOWN record for non-JSON lines"

    try:
        data = json.loads(line)
    except json.JSONDecodeError:
        return LogRecord(level="UNKNOWN", event=line, source="subprocess", pid=pid)

    if not isinstance(data, dict):
        return LogRecord(level="UNKNOWN", event=line, source="subprocess", pid=pid)

    return LogRecord.from_mapping(data, source="subprocess", pid=pid)
