import os
import tempfile
from collections.abc import Callable, Generator
from pathlib import Path

import pytest

from structlog_config.levels import resolve_level_name

from .constants import ARTIFACT_DIR_KEY, SUBPROCESS_CAPTURE_ENV
from .record import LogRecord
from .record_collector import RecordCollector
from .subprocess_readback import (
    SubprocessSnapshotKey,
    read_subprocess_records,
    subprocess_files_signature,
)

Predicate = Callable[[LogRecord], bool]


class CapturedLogs:
    "Access to log records captured during a test, with assertion helpers"

    def __init__(
        self,
        records: list[LogRecord],
        artifact_dir: Path | None,
        *,
        active: bool = True,
    ):
        self._records = records
        self._artifact_dir = artifact_dir
        self._active = active
        self._subprocess_records: list[LogRecord] | None = None
        self._subprocess_signature: SubprocessSnapshotKey | None = None

    @property
    def in_process(self) -> list[LogRecord]:
        return list(self._records)

    @property
    def subprocess(self) -> list[LogRecord]:
        if self._artifact_dir is None:
            return []

        current_signature = subprocess_files_signature(self._artifact_dir)
        if (
            self._subprocess_records is None
            or self._subprocess_signature != current_signature
        ):
            self._subprocess_signature = current_signature
            self._subprocess_records = (
                read_subprocess_records(self._artifact_dir)
                if current_signature
                else []
            )

        assert self._subprocess_records is not None
        return list(self._subprocess_records)

    @property
    def records(self) -> list[LogRecord]:
        return self.in_process + self.subprocess

    def refresh(self) -> None:
        "Re-read subprocess capture files after each subprocess exits"

        if self._artifact_dir is None or not self._artifact_dir.exists():
            self._subprocess_signature = ()
            self._subprocess_records = []
            return

        self._subprocess_signature = subprocess_files_signature(self._artifact_dir)
        self._subprocess_records = read_subprocess_records(self._artifact_dir)

    def assert_no_logs_at_or_above(
        self,
        level: str = "error",
        *,
        allow: list[Predicate] | None = None,
        include_unparseable: bool = False,
    ) -> None:
        """
        Fail the test if any captured log is at or above the given level.

        Args:
            level: Threshold level name (e.g. "warning", "error"). Case-insensitive.
            allow: Predicates; a record is exempt if any predicate returns True.
            include_unparseable: Treat records with unknown log levels as violations.
        """

        threshold = resolve_level_name(level)
        if threshold is None:
            raise ValueError(f"Unknown log level: {level!r}")

        if not self._active:
            pytest.fail(
                "Log capture is not active; call configure_logger() before requesting captured_logs"
            )

        violations, unparseable = _find_violations(self.records, threshold, allow or [])
        if not include_unparseable:
            unparseable = []

        if not violations and not unparseable:
            return

        pytest.fail(_format_failure(level, violations, unparseable))


def _find_violations(
    records: list[LogRecord], threshold: int, allow: list[Predicate]
) -> tuple[list[LogRecord], list[LogRecord]]:
    "Separate disallowed records above the threshold from records with unknown levels"

    violations: list[LogRecord] = []
    unparseable: list[LogRecord] = []

    for record in records:
        if any(predicate(record) for predicate in allow):
            continue

        record_level = resolve_level_name(record.level)
        if record_level is None:
            unparseable.append(record)
            continue

        if record_level < threshold:
            continue

        violations.append(record)

    return violations, unparseable


def _format_failure(
    level: str, violations: list[LogRecord], unparseable: list[LogRecord]
) -> str:
    "Format violating records and unparseable lines for pytest's assertion report"

    lines = [f"Unexpected log records at or above {level!r}:"]
    for record in violations:
        pid = f" pid={record.pid}" if record.pid is not None else ""
        logger = f" logger={record.logger!r}" if record.logger else ""
        lines.append(f"  [{record.source}{pid}] {record.level}{logger}: {record.event}")

    if not unparseable:
        return "\n".join(lines)

    lines.append("Unparseable log lines:")
    for record in unparseable:
        pid = f" pid={record.pid}" if record.pid is not None else ""
        lines.append(f"  [{record.source}{pid}]: {record.event}")

    return "\n".join(lines)


@pytest.fixture
def captured_logs(
    request: pytest.FixtureRequest,
) -> Generator[CapturedLogs, None, None]:
    "Collect records while the fixture and its dependent fixtures are active"

    records: list[LogRecord] = []
    collector = RecordCollector(records)
    active = collector.start()

    artifact_dir: Path | None = request.node.stash.get(ARTIFACT_DIR_KEY, None)
    if artifact_dir is not None:
        try:
            yield CapturedLogs(records=records, artifact_dir=artifact_dir, active=active)
        finally:
            collector.stop()
        return

    env_dir = os.environ.get(SUBPROCESS_CAPTURE_ENV)
    if env_dir:
        try:
            yield CapturedLogs(
                records=records, artifact_dir=Path(env_dir), active=active
            )
        finally:
            collector.stop()
        return

    with tempfile.TemporaryDirectory(prefix="structlog-capture-") as temp_dir:
        os.environ[SUBPROCESS_CAPTURE_ENV] = temp_dir
        try:
            yield CapturedLogs(
                records=records, artifact_dir=Path(temp_dir), active=active
            )
        finally:
            collector.stop()
            os.environ.pop(SUBPROCESS_CAPTURE_ENV, None)
