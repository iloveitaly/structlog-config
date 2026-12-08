[![Release Notes](https://img.shields.io/github/release/iloveitaly/structlog-config)](https://github.com/iloveitaly/structlog-config/releases)
[![Downloads](https://static.pepy.tech/badge/structlog-config/month)](https://pepy.tech/project/structlog-config)
![GitHub CI Status](https://github.com/iloveitaly/structlog-config/actions/workflows/build_and_publish.yml/badge.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Docs](https://img.shields.io/badge/docs-github%20pages-blue)](https://iloveitaly.github.io/structlog-config/)

# Opinionated Defaults for Structlog

Logging is really important. Getting logging to work well in python feels like black magic: there's a ton of configuration
across structlog, warnings, std loggers, fastapi + celery context, JSON logging in production, etc that requires lots of
fiddling and testing to get working. I finally got this working for me in my [project template](https://github.com/iloveitaly/python-starter-template)
and extracted this out into a nice package.

Here are the main goals:

* High performance JSON logging in production
* All loggers, even plugin or system loggers, should route through the same formatter
* Structured logging everywhere
* Pytest plugin to easily capture logs and dump to a directory on failure. This is really important for LLMs so they can
  easily consume logs and context for each test and handle them sequentially.
* Ability to easily set thread-local log context
* Nice log formatters for stack traces, ORM ([ActiveModel/SQLModel](https://github.com/iloveitaly/activemodel)), etc
* Ability to log level and output (i.e. file path) *by logger* for easy development debugging
* If you are using fastapi, structured logging for access logs
* [Improved exception logging with beautiful-traceback](https://github.com/iloveitaly/beautiful-traceback)

## Installation

```bash
uv add structlog-config
```

## Usage

```python
from structlog_config import configure_logger

log = configure_logger()

log.info("the log", key="value")

# named logger just like stdlib
import structlog

custom_named_logger = structlog.get_logger(logger_name="test")
```

## JSON Logging

JSON logging can be easily enabled:

```python
from structlog_config import configure_logger

# Automatic JSON logging in production
log = configure_logger(json_logger=True)
log.info("user login", user_id="123", action="login")
# Output: {"action":"login","event":"User login","level":"info","timestamp":"2025-09-24T18:03:00Z","user_id":"123"}
```

JSON logs use [orjson](https://github.com/ijl/orjson) for performance, include sorted keys and ISO timestamps, and serialize exceptions cleanly. See [Rendering Exceptions](#rendering-exceptions).

## Finalizing Configuration

In complex applications, multiple components might try to configure the logger. You can finalize the configuration to prevent accidental reinitialization without the correct state:

```python
from structlog_config import configure_logger

# Initialize and lock the configuration
configure_logger(finalize_configuration=True)

# Any subsequent calls will log a warning and return the existing logger
configure_logger(json_logger=True)
```

## TRACE Logging Level

This package adds support for a custom `TRACE` logging level (level 5) that's even more verbose than `DEBUG`.

The `TRACE` level is automatically set up when you call `configure_logger()`. You can use it like any other logging level:

```python
import logging
from structlog_config import configure_logger

log = configure_logger()

# Using structlog
log.info("This is info")
log.debug("This is debug")
log.trace("This is trace")  # Most verbose

# Using stdlib logging
logging.trace("Module-level trace message")
logger = logging.getLogger(__name__)
logger.trace("Instance trace message")
```

Set the log level to TRACE using the environment variable:

```bash
LOG_LEVEL=TRACE
```

## Stdlib Log Management

By default, all stdlib loggers are:

1. Given the same global logging level, with some default adjustments for noisy loggers (looking at you, `httpx`)
2. Use a structlog formatter (you get structured logging, context, etc in any stdlib logger calls)
3. The root processor is overwritten so any child loggers created after initialization will use the same formatter

You can customize loggers by name (i.e. the name used in `logging.getLogger(__name__)`) using ENV variables.

For example, if you wanted to [mimic `OPENAI_LOG` functionality](https://github.com/openai/openai-python/blob/de7c0e2d9375d042a42e3db6c17e5af9a5701a99/src/openai/_utils/_logs.py#L16):

* `LOG_LEVEL_OPENAI=DEBUG`
* `LOG_PATH_OPENAI=tmp/openai.log`
* `LOG_LEVEL_HTTPX=DEBUG`
* `LOG_PATH_HTTPX=tmp/openai.log`

## Redirecting Output

By default all logs go to stdout.

`PYTHON_LOG_PATH` supports three destination forms in both JSON and non-JSON modes:

* `stdout`: the default destination, useful when you want to set it explicitly via environment
* `stderr`: redirect everything to stderr without custom Python code
* a filesystem path: append logs to a file; in JSON mode this produces newline-delimited JSON

Examples:

```bash
PYTHON_LOG_PATH=stderr
PYTHON_LOG_PATH=stdout
PYTHON_LOG_PATH=tmp/app.log
```

`stdout` and `stderr` are treated as reserved keywords for `PYTHON_LOG_PATH`, not literal filenames.

To redirect everything (structlog and stdlib) to stderr with an explicit factory instead:

```python
import sys
import structlog
from structlog_config import configure_logger

log = configure_logger(logger_factory=structlog.PrintLoggerFactory(file=sys.stderr))
```

For JSON mode, pass a `BytesLoggerFactory` pointing to `stderr.buffer`. The `.buffer` is required because orjson serializes to `bytes` and `sys.stderr` only accepts `str`:

```python
log = configure_logger(
    json_logger=True,
    logger_factory=structlog.BytesLoggerFactory(file=sys.stderr.buffer),
)
```

Both structlog and stdlib loggers will write to the same destination.

An explicit `logger_factory` takes precedence over `PYTHON_LOG_PATH`.

## Scoped Log Teeing

Capture logs from a function call or request without passing a special logger through your code.

This must be enabled at startup with `enable_tee=True`.

```python
from structlog_config import configure_logger, tee_logs

log = configure_logger(enable_tee=True)

with tee_logs("operation.log"):
    log.info("captured in operation.log and normal output")

log.info("outside capture")
```

`tee_logs` also accepts an open file, `io.StringIO()`, or `io.BytesIO()` instead of a path. Caller-provided streams are flushed but left open, and writes use their current position. Text streams receive text (JSON bytes are decoded as UTF-8); binary streams receive UTF-8 bytes. Custom text streams must inherit `io.TextIOBase`.

### A Separate File For Each HTTP Request

The original use-case was dumping per-request logs to a unique file:


```python
from uuid import uuid4

log = configure_logger(json_logger=True, enable_tee=True)

with tee_logs(f"request-{uuid4().hex}.jsonl"):
    log.info("handling request")

log.info("outside request capture")
```

Place the scope around request processing in your handler or middleware. Keep it open through any response streaming or background work you want captured. Exceptions are captured only when logged.

## Custom Formatters

This package includes several custom formatters that automatically clean up log output:

### Path Prettifier

Automatically formats `pathlib.Path` and `PosixPath` objects to show relative paths when possible, removing the wrapper class names:

```python
from pathlib import Path

log.info("Processing file", file_path=Path.cwd() / "data" / "users.csv")
# Output: file_path=data/users.csv (instead of PosixPath('/home/user/data/users.csv'))
```

### Whenever Datetime Formatter

Formats [whenever](https://github.com/ariebovenberg/whenever) datetime objects without their class wrappers for cleaner output:

```python
from whenever import ZonedDateTime

log.info("Event scheduled", event_time=ZonedDateTime(2025, 11, 2, 0, 0, 0, tz="UTC"))
# Output: event_time=2025-11-02T00:00:00+00:00[UTC]
# Instead of: event_time=ZonedDateTime("2025-11-02T00:00:00+00:00[UTC]")
```

Supports all whenever datetime types: `ZonedDateTime`, `Instant`, `LocalDateTime`, `PlainDateTime`, etc.

### ActiveModel Object Formatter

Automatically converts [ActiveModel](https://github.com/iloveitaly/activemodel) BaseModel instances to their ID representation and TypeID objects to strings:

```python
from activemodel import BaseModel

user = User(id="user_123", name="Alice")
log.info("User action", user=user)
# Output: user_id=user_123 (instead of full object representation)
```

### FastAPI Context

Automatically includes all context data from [starlette-context](https://github.com/tomwojcik/starlette-context) in your logs, useful for request tracing:

```python
# Context data (request_id, correlation_id, etc.) automatically included in all logs
log.info("Processing request")
# Output includes: request_id=abc-123 correlation_id=xyz-789 ...
```

All formatters are optional and automatically enabled when their respective dependencies are installed. They work seamlessly in both development (console) and production (JSON) logging modes.

## FastAPI Access Logger

**Note:** Requires `uv add structlog-config[fastapi]` for FastAPI dependencies.

Structured, simple access log with request timing to replace the default fastapi access log. Why?

1. It's less verbose
2. Uses structured logging params instead of string interpolation
3. debug level logs any static assets

Here's how to use it:

1. [Disable fastapi's default logging.](https://github.com/iloveitaly/python-starter-template/blob/f54cb47d8d104987f2e4a668f9045a62e0d6818a/main.py#L55-L56)
2. [Add the middleware to your FastAPI app.](https://github.com/iloveitaly/python-starter-template/blob/f54cb47d8d104987f2e4a668f9045a62e0d6818a/app/routes/middleware/__init__.py#L63-L65)

## Pytest Plugin: Capture Output on Failure

A pytest plugin that captures stdout, stderr, and exceptions from failing tests and writes them to organized output files. This is useful for debugging test failures, especially in CI/CD environments where you need to inspect output after the fact.

### Features

- Captures stdout, stderr, and exception tracebacks for failing tests
- Only creates output for failing tests by default (keeps directories clean)
- Separate files for each output type (stdout.txt, stderr.txt, exception.txt)
- Captures all test phases (setup, call, teardown)
- Optional fd-level capture for file descriptor output

### Usage

Enable the plugin with the `--structlog-output` flag and `-s` (to disable pytest's built-in capture):

```bash
pytest --structlog-output=./test-output -s
```

Disable all structlog pytest capture functionality with `--no-structlog` or explicitly with `-p no:structlog_config`.

The `--structlog-output` flag both enables the plugin and specifies where output files should be written.

Add `--structlog-persist-all` when a test succeeds but you still want to inspect what happened, for example when the test may have passed unexpectedly:

```bash
pytest --structlog-output=./test-output --structlog-persist-all -s
```

This is mainly a local debugging mode. It is usually not a good default for CI or other large test runs because keeping passing-test artifacts makes the output directories noisier and harder to inspect.

**Recommended:** Also disable pytest's logging plugin with `-p no:logging` to avoid duplicate/interfering capture:

```bash
pytest --structlog-output=./test-output -s -p no:logging
```

While the plugin works without this flag, disabling pytest's logging capture ensures cleaner output and avoids any potential conflicts between the two capture mechanisms.

### Assert Against Captured Logs

The `captured_logs` fixture collects structured structlog records and provides an explicit assertion for unexpected log levels. Both in-process and subprocess collection work without `--structlog-output` or `-s`; when `--structlog-output -s` is enabled, subprocess capture shares the per-test artifact directory.

Call `configure_logger()` before creating loggers or starting the fixture. For example, configure logging in `conftest.py`:

```python
from structlog_config import configure_logger


def pytest_configure():
    configure_logger()
```

```python
from structlog_config import get_logger


def test_operation(captured_logs):
    log = get_logger()
    log.warning("retry scheduled", component="upstream")
    log.info("operation complete")

    captured_logs.assert_no_logs_at_or_above(
        "warning",
        allow=[lambda record: record.event == "retry scheduled"],
    )
```

The default threshold is `"error"`; level names are case-insensitive. Any matching `allow` predicate exempts a record. Requesting the fixture alone does not assert anything.

Use `captured_logs.in_process`, `.subprocess`, or `.records` (both sources) to inspect records directly. Each record has `level`, `event`, `logger`, `timestamp`, `extra`, `source`, and `pid` fields. Known levels are uppercase; additional event fields are in `extra`.

Capture runs while the fixture is active. Other fixtures that emit setup logs should depend on `captured_logs`. Assertions inspect records collected so far.

#### Why Extend Structlog's Built-in Capture?

[`structlog.testing.capture_logs()`](https://www.structlog.org/en/stable/testing.html) already collects event dictionaries suitable for level assertions and allow predicates. Our additional requirements are:

| Requirement | Built-in `capture_logs()` | `captured_logs` |
| --- | --- | --- |
| Preserve normal log output | Suppresses captured events | Continues normal output |
| Preserve configured enrichment and formatting | Replaces processors; selected enrichment must be supplied explicitly | Leaves the configured pipeline running |
| Continue capture through `configure_logger()` calls | A replacement processor chain bypasses capture | Captures through reconfiguration |
| Capture previously created loggers across reconfiguration | Changes the current processor list; older lists are unaffected | Supports loggers created by this package, including retained older instances |
| Include subprocess logs in the same assertion | Captures only the current process | Reads subprocess JSON output files |

A bound logger is a structlog instance holding context fields and a processor list. Existing instances retain that list when global configuration changes. The shared capture hook lets those instances use the active test collector without replacing their configuration. Registering a collector checks that the current processor list contains the hook; if missing, it logs an error, skips registration, and calling `assert_no_logs_at_or_above()` fails the test rather than silently passing. It does not modify that list. This check cannot validate older logger instances, so all loggers must be created after `configure_logger()` runs. On teardown, the fixture unregisters its collector without restoring stale logging configuration. Structlog's [capture implementation](https://www.structlog.org/en/stable/_modules/structlog/testing.html) instead temporarily modifies and restores the current processor list.

#### Include Subprocess Logs

Call [`configure_subprocess_capture()`](#subprocess-output-capture) and `configure_logger(json_logger=True)` with stdout output in the child process. `captured_logs` sets `STRUCTLOG_CAPTURE_DIR` to a temporary directory automatically in plain `pytest` runs, or shares the per-test artifact directory when `--structlog-output=./test-output -s` is enabled.

Readback parses `subprocess-<pid>-stdout.txt` files and automatically re-reads them whenever files are added or modified (`.refresh()` remains available if needed). Blank lines are ignored. Non-JSON or non-object stdout lines are captured as `level="UNKNOWN"` subprocess records without stopping parsing of subsequent JSON records in the same file. Records with unknown levels are skipped by level assertions unless `include_unparseable=True`; allow predicates apply to those records too. Stderr files remain available as artifacts when `--structlog-output` is enabled, but are not included in these assertions.

### Output Structure

Each failing test gets its own directory with separate files by default. When
`--structlog-persist-all` is enabled, passing tests keep the same artifact layout too so you can inspect a suspicious success after the run.

```
test-output/
    test_module__test_name/
        stdout.txt      # stdout from test (includes setup, call, and teardown phases)
        stderr.txt      # stderr from test (includes setup, call, and teardown phases)
        exception.txt   # exception traceback
```

The plugin clears the per-test artifact directory before each test runs, so files from previous runs do not linger.

### Subprocess output capture

`spawn` is the default multiprocessing start method on macOS and Windows (and the recommended method on Linux). With `spawn`, child processes start as fresh Python interpreters and do not inherit any file descriptor redirections from the parent, so there is no transparent way to capture their output from the outside.

Instead, call `configure_subprocess_capture()` at the top of your subprocess entrypoint. It reads the `STRUCTLOG_CAPTURE_DIR` env var that the plugin sets automatically per-test and redirects the child's own fds to write there.

The child will create files alongside the normal `stdout.txt`/`stderr.txt`:

- `subprocess-<pid>-stdout.txt`
- `subprocess-<pid>-stderr.txt`

Example:

```python
# tests/conftest.py
import pytest
from multiprocessing import Process
from structlog_config.pytest_plugin import configure_subprocess_capture


def run_server():
    # Must be called before any output; redirects this process's fds to the capture files
    configure_subprocess_capture()

    start_my_server()


@pytest.fixture
def server():
    proc = Process(target=run_server, daemon=True)
    proc.start()

    yield

    proc.terminate()
    proc.join()
```

For a real-world example of this pattern see [python-starter-template/tests/integration/server.py](https://github.com/iloveitaly/python-starter-template/blob/07bedecd35282805f0cdbd1c23dfb4d83eea1f00/tests/integration/server.py#L127-L169).

The parent process does not merge or modify subprocess output files.

### Example

When a test fails:

```python
def test_user_login():
    print("Starting login process")
    print("ERROR: Connection failed", file=sys.stderr)
    assert False, "Login failed"
```

You'll get:

```
test-output/test_user__test_user_login/
    stdout.txt: "Starting login process"
    stderr.txt: "ERROR: Connection failed"
    exception.txt: Full traceback with "AssertionError: Login failed"
```

## Rendering Exceptions

Pass an exception object directly. `str()` is unnecessary.

Any keyword other than `exc_info` is a normal field, rendered with `repr()`. That is the type and message, with no traceback:

```python
log.info("message", error=err)
# console: error=ValueError('boom')
# JSON:    "error": "ValueError('boom')"
```

Only `exc_info` renders the full exception. This works on any level, including `info`, and the level you call is the level that is logged. JSON output adds a structured `exception` field. Console output appends a formatted traceback. The `exc_info` key itself is dropped.

`exc_info=True` means "look up the exception currently being handled" (`sys.exc_info()`). Inside an `except` block, that lookup returns the active exception:

```python
try:
    raise ValueError("boom")
except ValueError:
    log.info("message", exc_info=True)
```

`log.exception("message")` is `log.error("message", exc_info=True)`.

Outside an `except` block the lookup is empty, so `exc_info=True` adds nothing. Pass the exception you kept:

```python
log.info("message", exc_info=err)
```

That uses `err.__traceback__`, so it still works after the `except` block ends. The exception has to have been raised. One you constructed and never raised has no frames. A `(type, value, traceback)` tuple is also accepted.

Stdlib loggers routed through this package take the same `exc_info` argument. With [beautiful-traceback](#beautiful-traceback-support) installed, it formats these tracebacks.

## Beautiful Traceback Support

Optional support for [beautiful-traceback](https://github.com/iloveitaly/beautiful-traceback) (`>=0.8.0`) provides enhanced exception formatting with improved readability, smart coloring, path aliasing (e.g., `<pwd>`, `<site>`), and better alignment. Automatically activates when installed:

```bash
uv add beautiful-traceback --group dev
```

No configuration needed - just install and `configure_logger()` will use it automatically.

## Exception Hook

Replaces Python's default exception handler to log uncaught exceptions through structlog instead of printing them to stderr. This ensures all exceptions are formatted consistently with your logging configuration and includes support for threading exceptions.

When installed, the hook intercepts both main thread exceptions (`sys.excepthook`) and thread exceptions (`threading.excepthook`), preserving standard behavior for `KeyboardInterrupt` while logging all other uncaught exceptions with full traceback information.

```python
from structlog_config import configure_logger

# Install exception hook during logger configuration
configure_logger(install_exception_hook=True)

# Uncaught exceptions now go through structlog
raise ValueError("This will be logged, not printed to stderr")
```

For threading exceptions, the hook automatically includes thread metadata:

```python
import threading


def worker():
    raise RuntimeError("Error in thread")


thread = threading.Thread(target=worker, name="worker-1")
thread.start()
thread.join()
# Logs: uncaught_exception thread={'name': 'worker-1', 'id': ..., 'is_daemon': False}
```

## iPython

Often it's helpful to update logging level within an iPython session. You can do this and make sure all loggers pick up on it.

```
%env LOG_LEVEL=DEBUG
from structlog_config import configure_logger
configure_logger()
```

## Related Projects

* https://github.com/underyx/structlog-pretty
* https://pypi.org/project/httpx-structlog/

## References

General logging:

- https://github.com/replicate/cog/blob/2e57549e18e044982bd100e286a1929f50880383/python/cog/logging.py#L20
- https://github.com/apache/airflow/blob/4280b83977cd5a53c2b24143f3c9a6a63e298acc/task_sdk/src/airflow/sdk/log.py#L187
- https://github.com/kiwicom/structlog-sentry
- https://github.com/jeremyh/datacube-explorer/blob/b289b0cde0973a38a9d50233fe0fff00e8eb2c8e/cubedash/logs.py#L40C21-L40C42
- https://stackoverflow.com/questions/76256249/logging-in-the-open-ai-python-library/78214464#78214464
- https://github.com/openai/openai-python/blob/de7c0e2d9375d042a42e3db6c17e5af9a5701a99/src/openai/_utils/_logs.py#L16
- https://www.python-httpx.org/logging/

FastAPI access logger:

- https://github.com/iloveitaly/fastapi-logger/blob/main/fastapi_structlog/middleware/access_log.py#L70
- https://github.com/fastapiutils/fastapi-utils/blob/master/fastapi_utils/timing.py
- https://pypi.org/project/fastapi-structlog/
- https://pypi.org/project/asgi-correlation-id/
- https://gist.github.com/nymous/f138c7f06062b7c43c060bf03759c29e
- https://github.com/sharu1204/fastapi-structlog/blob/master/app/main.py

---

*This project was created from [iloveitaly/python-package-template](https://github.com/iloveitaly/python-package-template)*
