import re
from pathlib import Path

import pytest
import structlog
from pytest_plugin_utils import set_pytest_option
from pydantic import BaseModel

logger = structlog.get_logger(logger_name="structlog_config.pytest")


class CapturedTestFailure(BaseModel):
    "Describe a failed test and the files containing its captured output"

    nodeid: str
    # source file path from the innermost traceback entry
    file: str
    # 1-indexed line number from the innermost traceback entry; None if no traceback
    line: int | None
    # directory containing the stdout/stderr/exception capture files for this test
    artifact_dir: Path
    # one-line summary from ExceptionInfo.exconly(): type + message, no traceback
    exception_summary: str | None
    # duration of the test's call phase in seconds
    duration: float | None = None


CAPTURE_KEY = pytest.StashKey[dict]()
"Stash key for the plugin's config dict on pytest.Config."

CAPTURED_TESTS_KEY = pytest.StashKey[list[CapturedTestFailure]]()
"Stash key for the list of failed tests that had output captured."

SLOW_THRESHOLD_KEY = pytest.StashKey[float | None]()
"Stash key for the slow test threshold in seconds; None means slow reporting is disabled."

SLOW_TESTS_DISPLAY_LIMIT = 10
"Max number of slow tests listed in the terminal summary before truncating."

PLUGIN_NAMESPACE: str = "structlog_config"
"Namespace used when registering options and artifact dirs with pytest-plugin-utils."

SUBPROCESS_CAPTURE_ENV = "STRUCTLOG_CAPTURE_DIR"
"Env var set per-test so spawned subprocesses know which artifact directory to write into."

CAPTURE_ENABLED_KEY = "enabled"
"Key in the CAPTURE_KEY stash dict that indicates whether the plugin is active."

CAPTURE_OUTPUT_DIR_KEY = "output_dir"
"Key in the CAPTURE_KEY stash dict that holds the root output directory path."

CAPTURE_PERSIST_ALL_KEY = "persist_all"
"Key in the CAPTURE_KEY stash dict that controls whether passing test artifacts are kept."

ARTIFACT_DIR_KEY = pytest.StashKey[Path | None]()
"Stash key for the per-test artifact directory set during pytest_runtest_protocol"

_ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m", re.VERBOSE)


def _strip_ansi(text: str) -> str:
    return _ANSI_ESCAPE_RE.sub("", text)


set_pytest_option(
    PLUGIN_NAMESPACE,
    "structlog_output",
    default=None,
    help="Enable output capture on test failure and write to DIR",
    available="cli_option",
    type_hint=Path,
)

set_pytest_option(
    PLUGIN_NAMESPACE,
    "no_structlog",
    default=False,
    help="Disable all structlog pytest capture functionality",
    available="cli_option",
    type_hint=bool,
)

set_pytest_option(
    PLUGIN_NAMESPACE,
    "structlog_persist_all",
    default=False,
    help="Keep passing-test artifacts for local debugging when a test may have succeeded unexpectedly",
    available="cli_option",
    type_hint=bool,
)

set_pytest_option(
    PLUGIN_NAMESPACE,
    "slow_test_threshold",
    default=1.0,
    help="Duration threshold in seconds above which passing tests are reported as slow (0 to disable)",
    available="cli_option",
    type_hint=float,
)
