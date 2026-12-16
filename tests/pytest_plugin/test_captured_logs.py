"Tests for the captured_logs fixture"

import json
import logging
import os
import subprocess
import sys
import warnings
from pathlib import Path

import pytest
import structlog
from structlog.testing import CapturingLoggerFactory

from structlog_config import configure_logger
from structlog_config.pytest_plugin import CapturedLogs, LogRecord, Predicate
from structlog_config.pytest_plugin.record_collector import RecordCollector
from structlog_config.pytest_plugin.subprocess_readback import read_subprocess_records


@pytest.fixture(autouse=True)
def configure_capture_logging(reset_structlog_config, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    configure_logger()


def test_capture_logs_error_when_processor_missing():
    "Report missing capture configuration without modifying the processor chain"

    processors = [structlog.processors.JSONRenderer()]
    output = CapturingLoggerFactory()
    structlog.configure(processors=processors, logger_factory=output)
    records: list[LogRecord] = []
    collector = RecordCollector(records)

    try:
        started = collector.start()
        assert started is False

        assert len(output.logger.calls) == 1
        call = output.logger.calls[0]
        assert call.method_name == "error"
        assert "call configure_logger()" in json.loads(call.args[0])["event"]
        assert structlog.get_config()["processors"] is processors
        assert len(processors) == 1

        configure_logger().error("after rejected capture")
        assert records == []
    finally:
        collector.stop()


def test_captured_logs_fixture_fails_assertion_when_unconfigured(request):
    "Fail explicit log assertions if capture registration was rejected"

    structlog.reset_defaults()
    logs = request.getfixturevalue("captured_logs")

    assert logs.in_process == []
    assert logs.records == []
    with pytest.raises(pytest.fail.Exception, match="call configure_logger\\(\\)"):
        logs.assert_no_logs_at_or_above()


def test_captures_structlog_records(captured_logs):
    "Capture event messages and normalize structlog levels"

    log = structlog.get_logger()
    log.info("hello world")
    log.warning("something odd")

    assert len(captured_logs.in_process) == 2
    assert captured_logs.in_process[0].event == "hello world"
    assert captured_logs.in_process[0].level == "INFO"
    assert captured_logs.in_process[1].event == "something odd"
    assert captured_logs.in_process[1].level == "WARNING"


def test_captures_extra_fields(captured_logs):
    log = structlog.get_logger()
    log.info("user action", user_id=42, action="login")

    record = captured_logs.in_process[0]
    assert record.extra["user_id"] == 42
    assert record.extra["action"] == "login"


@pytest.mark.parametrize("json_logger", [False, True])
def test_capture_survives_logger_reconfiguration(captured_logs, json_logger, capsys):
    "Keep capturing existing and reconfigured loggers without suppressing output"

    first = configure_logger(json_logger=json_logger).bind(component="first")
    first.error("first error")
    second = configure_logger(json_logger=json_logger)
    second.error("second error")
    first.error("retained logger error")

    assert [record.event for record in captured_logs.in_process] == [
        "first error",
        "second error",
        "retained logger error",
    ]
    assert captured_logs.in_process[-1].extra["component"] == "first"
    with pytest.raises(pytest.fail.Exception, match="second error"):
        captured_logs.assert_no_logs_at_or_above()

    output = capsys.readouterr().out
    assert "first error" in output
    assert "second error" in output
    assert "retained logger error" in output


@pytest.fixture
def reconfigured_logger(captured_logs):
    log = configure_logger()
    log.error("fixture error")
    return log


def test_captures_dependent_fixture_reconfiguration(captured_logs, reconfigured_logger):
    reconfigured_logger.error("test error")

    assert [record.event for record in captured_logs.in_process] == [
        "fixture error",
        "test error",
    ]


def test_captures_logger_bound_before_fixture(request):
    "Include loggers bound before the capture fixture starts"

    log = structlog.get_logger().bind(component="existing")
    captured_logs = request.getfixturevalue("captured_logs")
    log.error("existing bound logger")

    assert len(captured_logs.in_process) == 1
    assert captured_logs.in_process[0].extra["component"] == "existing"
    with pytest.raises(pytest.fail.Exception, match="existing bound logger"):
        captured_logs.assert_no_logs_at_or_above()


def test_captures_logger_bound_before_an_earlier_reconfiguration(request):
    log = configure_logger().bind(component="older configuration")
    configure_logger()
    captured_logs = request.getfixturevalue("captured_logs")
    log.error("older bound logger")

    assert len(captured_logs.in_process) == 1
    assert captured_logs.in_process[0].extra["component"] == "older configuration"


@pytest.mark.parametrize("reconfigure", [False, True])
def test_retained_logger_uses_only_active_collector(reconfigure):
    "Route retained logger events exclusively to the active collector"

    first_records: list[LogRecord] = []
    first = RecordCollector(first_records)
    first.start()
    try:
        log = structlog.get_logger().bind(component="retained")
        log.error("first test")
        if reconfigure:
            configure_logger()
    finally:
        first.stop()

    log.error("between tests")
    second_records: list[LogRecord] = []
    second = RecordCollector(second_records)
    second.start()
    try:
        log.error("second test")
    finally:
        second.stop()

    log.error("after tests")
    assert [record.event for record in first_records] == ["first test"]
    assert [record.event for record in second_records] == ["second test"]


def test_collector_stop_preserves_reconfiguration():
    "Stop capture without restoring stale structlog configuration"

    records: list[LogRecord] = []
    collector = RecordCollector(records)
    processors = structlog.get_config()["processors"]
    original_processors = processors.copy()
    collector.start()
    try:
        assert structlog.get_config()["processors"] is processors
        assert processors == original_processors

        configure_logger(json_logger=True)
        configured_processors = structlog.get_config()["processors"]
    finally:
        collector.stop()

    assert structlog.get_config()["processors"] is configured_processors
    structlog.get_logger().error("after capture")
    assert records == []


@pytest.mark.parametrize("json_logger", [False, True])
def test_captures_enriched_context(captured_logs, json_logger):
    "Capture bound and scoped context in both renderer modes"

    log = configure_logger(json_logger=json_logger)
    log.clear()
    try:
        log.local(component="expected")
        with log.context(request_id="request-123", logger_name="context-logger"):
            log.error("expected error", operation="read")
    finally:
        log.clear()

    record = captured_logs.in_process[0]
    assert record.level == "ERROR"
    assert record.logger == "context-logger"
    assert record.timestamp is not None
    assert record.extra == {
        "component": "expected",
        "request_id": "request-123",
        "operation": "read",
    }
    captured_logs.assert_no_logs_at_or_above(
        allow=[lambda record: record.extra.get("request_id") == "request-123"]
    )


def test_assert_no_logs_passes_when_no_violations(captured_logs):
    log = structlog.get_logger()
    log.info("all good")
    log.debug("verbose detail")

    captured_logs.assert_no_logs_at_or_above("error")
    captured_logs.assert_no_logs_at_or_above("warning")


def test_assert_no_logs_fails_on_error(captured_logs):
    log = structlog.get_logger()
    log.error("something broke")

    with pytest.raises(pytest.fail.Exception, match="something broke"):
        captured_logs.assert_no_logs_at_or_above("error")


def test_assert_no_logs_fails_on_warning_when_threshold_is_warning(captured_logs):
    log = structlog.get_logger()
    log.warning("heads up")

    with pytest.raises(pytest.fail.Exception, match="heads up"):
        captured_logs.assert_no_logs_at_or_above("warning")


def test_assert_no_logs_passes_on_warning_when_threshold_is_error(captured_logs):
    log = structlog.get_logger()
    log.warning("heads up")

    captured_logs.assert_no_logs_at_or_above("error")


def test_allow_predicate_exempts_record(captured_logs):
    "Keep unrelated violations when a predicate permits an expected log"

    log = structlog.get_logger()
    log.error("expected noise", component="legacy")
    log.error("real problem")

    def is_legacy(record: LogRecord) -> bool:
        return record.extra.get("component") == "legacy"

    with pytest.raises(pytest.fail.Exception, match="real problem"):
        captured_logs.assert_no_logs_at_or_above("error", allow=[is_legacy])


def test_allow_predicate_exempts_all(captured_logs):
    log = structlog.get_logger()
    log.error("expected noise")

    captured_logs.assert_no_logs_at_or_above(
        "error", allow=[lambda record: record.event == "expected noise"]
    )


def test_empty_logs_always_passes(captured_logs):
    captured_logs.assert_no_logs_at_or_above("error")
    captured_logs.assert_no_logs_at_or_above("warning")
    captured_logs.assert_no_logs_at_or_above("debug")


def test_records_property_includes_in_process(captured_logs):
    log = structlog.get_logger()
    log.info("one")
    log.info("two")

    assert len(captured_logs.records) >= 2


def test_source_is_in_process(captured_logs):
    log = structlog.get_logger()
    log.info("check source")

    assert captured_logs.in_process[0].source == "in_process"


def test_invalid_level_raises(captured_logs):
    with pytest.raises(ValueError, match="Unknown log level"):
        captured_logs.assert_no_logs_at_or_above("bogus")


def test_subprocess_records_empty_without_output_dir(captured_logs):
    # no --structlog-output configured, so artifact_dir is None
    assert captured_logs.subprocess == []


def test_subprocess_readback_parses_json_lines(tmp_path):
    "Read structured subprocess records and skip empty lines"

    from structlog_config.pytest_plugin.subprocess_readback import read_subprocess_records

    log_file = tmp_path / "subprocess-12345-stdout.txt"
    log_file.write_text(
        "\n".join(
            [
                json.dumps({"level": "warning", "event": "low disk", "logger": "monitor"}),
                json.dumps({"level": "error", "event": "disk full", "extra_key": "val"}),
                "",
                "",
            ]
        ),
        encoding="utf-8",
    )

    records = read_subprocess_records(tmp_path)

    assert len(records) == 2
    assert records[0].level == "WARNING"
    assert records[0].event == "low disk"
    assert records[0].logger == "monitor"
    assert records[0].pid == 12_345
    assert records[0].source == "subprocess"

    assert records[1].level == "ERROR"
    assert records[1].extra["extra_key"] == "val"


@pytest.mark.parametrize("invalid_line", ["not json", "[]", "null"])
def test_subprocess_readback_retains_unparseable_and_subsequent_records(
    tmp_path, captured_logs, invalid_line
):
    "Retain non-JSON lines as UNKNOWN records and continue parsing the file without logging"

    log_file = tmp_path / "subprocess-10-stdout.txt"
    log_file.write_text(
        "\n".join(
            [
                json.dumps({"level": "info", "event": "before invalid line"}),
                invalid_line,
                json.dumps({"level": "error", "event": "after invalid line"}),
            ]
        ),
        encoding="utf-8",
    )
    other_file = tmp_path / "subprocess-20-stdout.txt"
    other_file.write_text(
        json.dumps({"level": "info", "event": "other file"}) + "\n",
        encoding="utf-8",
    )

    logs = CapturedLogs(records=[], artifact_dir=tmp_path)
    assert [(record.level, record.event) for record in logs.subprocess] == [
        ("INFO", "before invalid line"),
        ("UNKNOWN", invalid_line),
        ("ERROR", "after invalid line"),
        ("INFO", "other file"),
    ]
    assert captured_logs.in_process == []

    with pytest.raises(pytest.fail.Exception, match="after invalid line"):
        logs.assert_no_logs_at_or_above("error")

    with pytest.raises(pytest.fail.Exception) as exc_info:
        logs.assert_no_logs_at_or_above(
            "error",
            allow=[lambda record: record.event == "after invalid line"],
            include_unparseable=True,
        )

    assert "Unparseable log lines:" in str(exc_info.value)
    assert invalid_line in str(exc_info.value)


def test_subprocess_readback_normalizes_edge_cases(tmp_path):
    "Handle non-string fields, null timestamps/events, fatal aliases, and non-numeric pids"

    log_file = tmp_path / "subprocess-worker-stdout.txt"
    log_file.write_text(
        json.dumps(
            {
                "level": "fatal",
                "event": None,
                "logger": 123,
                "timestamp": None,
                "extra_key": "kept",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    records = read_subprocess_records(tmp_path)

    assert len(records) == 1
    record = records[0]
    assert record.level == "CRITICAL"
    assert record.event == ""
    assert record.logger == "123"
    assert record.timestamp is None
    assert record.pid is None
    assert record.extra == {"extra_key": "kept"}


@pytest.mark.parametrize("json_logger", [False, True])
def test_captures_exceptions_in_console_and_json_modes(
    captured_logs, json_logger, capsys
):
    "Attach structured exception info in both console and JSON modes without dropping output"

    log = configure_logger(json_logger=json_logger)
    try:
        raise ValueError("boom")
    except ValueError:
        log.exception("caught boom")

    assert len(captured_logs.in_process) == 1
    record = captured_logs.in_process[0]
    assert record.level == "ERROR"
    assert record.event == "caught boom"
    assert "exception" in record.extra

    if not json_logger:
        output = capsys.readouterr().out
        assert "caught boom" in output
        assert "ValueError" in output


def test_captures_redirected_stdlib_and_warnings(captured_logs):
    "Capture stdlib loggers and Python warnings routed through structlog_config"

    logging.getLogger("demo.stdlib").warning("stdlib problem")
    warnings.simplefilter("always")
    warnings.warn("deprecation problem", UserWarning, stacklevel=1)

    events = [(record.level, record.logger, record.event) for record in captured_logs.in_process]
    assert ("WARNING", "demo.stdlib", "stdlib problem") in events
    assert any(
        level == "WARNING" and "deprecation problem" in event
        for level, _logger_name, event in events
    )

    with pytest.raises(pytest.fail.Exception) as exc_info:
        captured_logs.assert_no_logs_at_or_above("warning")

    assert "stdlib problem" in str(exc_info.value)
    assert "deprecation problem" in str(exc_info.value)


def test_subprocess_cache_invalidates_automatically(tmp_path):
    "Re-read subprocess files automatically when files are added or appended"

    logs = CapturedLogs(records=[], artifact_dir=tmp_path)
    assert logs.records == []

    first_file = tmp_path / "subprocess-1-stdout.txt"
    first_file.write_text(
        json.dumps({"level": "info", "event": "one"}) + "\n",
        encoding="utf-8",
    )
    assert [record.event for record in logs.subprocess] == ["one"]

    second_file = tmp_path / "subprocess-2-stdout.txt"
    second_file.write_text(
        json.dumps({"level": "info", "event": "two"}) + "\n",
        encoding="utf-8",
    )
    first_file.write_text(
        json.dumps({"level": "info", "event": "one"})
        + "\n"
        + json.dumps({"level": "error", "event": "appended boom"})
        + "\n",
        encoding="utf-8",
    )

    assert [record.event for record in logs.subprocess] == [
        "one",
        "appended boom",
        "two",
    ]
    with pytest.raises(pytest.fail.Exception, match="appended boom"):
        logs.assert_no_logs_at_or_above("error")


def test_end_to_end_subprocess_capture_in_plain_pytest(captured_logs):
    "Capture child stdout JSON logs and raw lines in plain pytest without --structlog-output"

    child_script = "\n".join(
        [
            "import logging",
            "from structlog_config import configure_logger",
            "from structlog_config.pytest_plugin import configure_subprocess_capture",
            "configure_subprocess_capture()",
            "print('worker starting')",
            "log = configure_logger(json_logger=True)",
            "log.error('child boom', worker_id=7)",
            "logging.getLogger('child.lib').warning('child warn')",
        ]
    )
    env = os.environ.copy()
    env.pop("PYTHON_LOG_PATH", None)

    completed = subprocess.run(
        [sys.executable, "-c", child_script],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0

    records = captured_logs.subprocess
    assert len(records) == 3
    assert all(record.source == "subprocess" and record.pid is not None for record in records)
    assert (records[0].level, records[0].event) == ("UNKNOWN", "worker starting")
    assert (records[1].level, records[1].event) == ("ERROR", "child boom")
    assert records[1].extra["worker_id"] == 7
    assert (records[2].level, records[2].logger, records[2].event) == (
        "WARNING",
        "child.lib",
        "child warn",
    )

    allow_warning: Predicate = lambda record: record.event == "child warn"
    with pytest.raises(pytest.fail.Exception, match="child boom"):
        captured_logs.assert_no_logs_at_or_above("warning", allow=[allow_warning])


def test_end_to_end_subprocess_capture_with_structlog_output(pytester):
    "Share artifact directory with --structlog-output -s and retain subprocess files on failure"

    pytester.makeconftest(
        """
        from structlog_config import configure_logger

        def pytest_configure():
            configure_logger()
        """
    )
    pytester.makepyfile(
        """
        import os
        import subprocess
        import sys

        def test_child_failure(captured_logs):
            child_script = "\\n".join(
                [
                    "from structlog_config import configure_logger",
                    "from structlog_config.pytest_plugin import configure_subprocess_capture",
                    "configure_subprocess_capture()",
                    "log = configure_logger(json_logger=True)",
                    "log.error('fatal child error')",
                ]
            )
            env = os.environ.copy()
            env.pop("PYTHON_LOG_PATH", None)
            subprocess.run([sys.executable, "-c", child_script], env=env, check=True)
            captured_logs.assert_no_logs_at_or_above("error")
        """
    )

    result = pytester.runpytest("--structlog-output=test-output", "-s")
    assert result.ret == 1

    output_dir = Path(pytester.path / "test-output")
    test_dirs = [path for path in output_dir.iterdir() if path.is_dir()]
    assert len(test_dirs) == 1
    subprocess_files = list(test_dirs[0].glob("subprocess-*-stdout.txt"))
    assert len(subprocess_files) == 1
    assert "fatal child error" in subprocess_files[0].read_text(encoding="utf-8")


def test_subprocess_readback_assert_fails_on_error(tmp_path):
    "Include subprocess error records when asserting against captured logs"

    log_file = tmp_path / "subprocess-99-stdout.txt"
    log_file.write_text(
        json.dumps({"level": "error", "event": "subprocess exploded"}) + "\n",
        encoding="utf-8",
    )

    logs = CapturedLogs(records=[], artifact_dir=tmp_path)
    with pytest.raises(pytest.fail.Exception, match="subprocess exploded"):
        logs.assert_no_logs_at_or_above("error")


@pytest.mark.parametrize("level", ["unknown", "UNKNOWN", "unrecognized"])
def test_allow_predicate_exempts_unparseable_records(level):
    "Apply allow predicates to unparseable records when they are included"

    record = LogRecord(level=level, event="expected noise", source="subprocess", pid=99)
    logs = CapturedLogs(records=[record], artifact_dir=None)

    with pytest.raises(pytest.fail.Exception, match="expected noise"):
        logs.assert_no_logs_at_or_above(include_unparseable=True)

    logs.assert_no_logs_at_or_above(
        include_unparseable=True, allow=[lambda record: True]
    )


def test_allow_predicate_leaves_other_unparseable_records():
    "Report only unparseable records that are not explicitly allowed"

    records = [
        LogRecord(level="unknown", event="expected noise", source="subprocess"),
        LogRecord(level="unknown", event="unexpected noise", source="subprocess"),
    ]
    logs = CapturedLogs(records=records, artifact_dir=None)

    with pytest.raises(pytest.fail.Exception) as exc_info:
        logs.assert_no_logs_at_or_above(
            include_unparseable=True,
            allow=[lambda record: record.event == "expected noise"],
        )

    assert "  [subprocess]: unexpected noise" in str(exc_info.value)
    assert "  [subprocess]: expected noise" not in str(exc_info.value)
