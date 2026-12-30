# Scoped Logger Teeing: Implementation Handoff

Superseded September 18, 2026 by the [request-scoped design](request-scoped-log-tee.md). Retained as historical context; implement the revised `tee_logs(path)` design instead.

## Goal And Accepted Decisions

Provide an explicit scoped logger that mirrors its rendered output to a file while preserving its existing primary output destination.

```python
from structlog_config import configure_logger, tee_logger

log = configure_logger(json_logger=True)

with tee_logger(log, "operation.jsonl") as scoped_log:
    scoped_log.info("operation started", operation_id=123)
    scoped_log.bind(step="download").info("step started")

scoped_log.info("operation finished")  # Primary destination only.
```

The user selected these behaviors:

- Capture only calls through the returned logger and its bound derivatives. Calls through the original logger, unrelated structlog loggers, stdlib logging, and `print()` are excluded.
- Creating the scope is the entire opt-in. No configuration flag, special factory, or reconfiguration is required.
- Preserve the primary destination, including stdout, stderr, and configured files.
- Scoping follows logger references, not execution contexts. Any task or thread explicitly given the scoped logger can write to its file while the scope remains open.
- After exit, retained scoped loggers continue writing to their primary destination without writing to the closed scope file.
- JSON logging is a first-class requirement, including structured exceptions and context fields.

Do not implement the alternative ContextVar-backed global stream design. Do not redirect or replace `sys.stdout` or `sys.stderr`, patch existing printer instances, or modify global logging configuration.

## Repository Grounding

These observations were inspected during planning; recheck the relevant code before implementation if the branch has changed.

- `structlog_config/__init__.py` configures a filtering bound logger and the processor chain. Console rendering produces text; JSON rendering uses orjson and produces bytes. `add_simple_context_aliases` installs `context`, `local`, and `clear` convenience methods.
- `structlog_config/factory.py` selects PrintLoggerFactory or BytesLoggerFactory. Default destinations use LazyStream or LazyBuffer, resolving the current destination at emission time. `PYTHON_LOG_PATH` can select stdout, stderr, or a file.
- `structlog_config/stdlib_logging.py` configures a separate handler pipeline. It is intentionally outside the selected capture scope.
- `structlog_config/trace.py` patches the output backends to expose TRACE. The tee printer must support it too.
- Installed structlog source exposes `_logger`, `_processors`, and `_context` as read-only inputs for custom wrappers. Its bound logger constructor accepts `logger`, `processors`, and `context`; `.bind()` constructs a new instance with the same backend and processors.
- PrintLogger and BytesLogger append a newline and flush when emitting. Preserve their primary emission behavior by delegating to the existing printer.
- The declared dependency is `structlog>=25.2.0`, and the package supports Python >=3.12. Use syntax compatible with that Python floor.

Reference: https://www.structlog.org/en/stable/_modules/structlog/_base.html

At handoff creation, unrelated changes existed in levels.py and the pytest plugin, with additional untracked plugin/test files. Preserve them. No implementation or test execution was performed for this feature during planning.

## Public API And File Layout

Add `tee_logger(logger, path: str | Path)` as a synchronous context manager exported from `structlog_config`. It yields a logger compatible with the package's LoggerWithContext interface. A normal `with` statement also works inside async code.

- Implement scope ownership and the internal tee printer in `structlog_config/tee.py`.
- Export the helper from the package and reuse the existing convenience-alias helper without introducing an import cycle. A local import at call time is acceptable.
- Add focused tests in `tests/test_tee.py`.
- Add a README example for console and JSON usage and explain the explicit-logger capture boundary.
- No new dependency, environment variable, default-configuration change, or version bump is needed for this task.

Use concrete types or narrowly scoped protocols for newly added code. Do not introduce Any, type-ignore comments, or broad casts just to bypass type checking. Preserve the repository's existing typing conventions where practical.

## Construction And Emission

On scope entry:

1. Resolve the input through `.bind()` with no new values, supporting both the package's lazy logger and an already-bound logger.
2. Validate that the underlying printer is a supported PrintLogger, BytesLogger, or this feature's tee printer. Reject unsupported backends with TypeError before creating or opening the output file. Arbitrary custom backends and processor chains returning argument dictionaries/tuples are outside v1.
3. Open the supplied path in binary append mode using pathlib. Do not create missing parent directories. Opening failures propagate.
4. Create a tee printer wrapping the original printer, with scope-owned file state and a lock.
5. Construct the same concrete bound-logger class using the tee printer, existing processors, and a copy of its bound context. Never assign to the input logger's internal attributes.
6. Add the package's context convenience aliases to the yielded logger. If construction fails after opening the file, close it before propagating the error.

For each enabled logging call:

- Keep the original filtering bound-logger class, so filtering and async methods retain their existing behavior.
- Let the processor chain run once, then receive its rendered str or bytes at the tee printer.
- Under the scope lock, call the corresponding method on the original printer first. Then, if this scope remains active, append the rendered payload plus a newline to its file and flush.
- Write JSON bytes unchanged; do not decode, parse, or re-serialize them. Encode console strings as UTF-8 and retain ANSI escapes and multiline formatting.
- Cover all backend method names used by the filtering logger, including aliases and TRACE. Public numeric-level logging must continue working through the existing bound logger's dispatch.
- If primary output fails, propagate the exception without writing the mirror. If mirror output fails, propagate the exception; primary output may already have succeeded. There is no transactional rollback or silent recovery.

Preserving the original printer, instead of recreating it from its destination, keeps its lazy stream behavior and synchronization intact. Scope creation must not depend on the current global processor configuration, because the supplied logger may already have its own bound configuration.

The promise of unchanged rendering applies to the package's supported processor pipeline. Processors receive the tee printer as their logger argument; supporting third-party processors that require the exact original printer identity is outside v1.

## Lifetime, Concurrency, And Nesting

All derivatives created by `.bind()`, `.unbind()`, or `.new()` share the tee printer and its lifetime state through normal structlog behavior. Do not wrap or override those operations merely for this feature. Preserve the package's existing behavior for convenience aliases on derivatives.

- Hold the scope lock across primary and mirror emission, and use the same lock for deactivation and closure.
- On normal or exceptional exit, detach/deactivate the mirror and close it under the lock. Deactivation must remain effective even if closing fails.
- After closure, logging through retained derivatives delegates only to the wrapped printer. Do not retain an active reference to the closed file.
- A concurrent log call that acquires the lock before closure finishes emission before the file closes. A call that acquires it after closure emits only to the wrapped printer.
- Await async logging calls inside the block when capture is required. An unawaited operation that executes after closure is not guaranteed file capture.
- Calls through the original logger do not acquire the tee's lock or become captured.

Nested scopes compose by wrapping the existing tee printer:

```python
with tee_logger(log, "outer.log") as outer:
    with tee_logger(outer, "inner.log") as inner:
        inner.info("both files and primary once")
    inner.info("outer file and primary only")
```

Acquire locks from the calling inner wrapper toward its wrapped outer printer; closure only acquires its own lock. Do not add an inverse lock acquisition path. Independent scopes created from the original logger write only to their respective files.

Each scope appends independently. Do not add path deduplication, file rotation, interprocess locking, or atomic ordering across independent scopes. Using the same physical file as multiple destinations can duplicate records; examples and concurrency acceptance tests should use distinct files.

## Tests And Acceptance Criteria

Use the existing capture and environment helpers. The feature itself must never replace process streams; existing test-only capture infrastructure can still observe output. Prefer real loggers and temporary files over mocks. Use deterministic task/thread synchronization rather than sleeps for concurrency tests.

### Rendering And Logger Behavior

- Parameterize console and JSON modes. Emit unique events before, during, and after the scope; assert that only scoped emissions appear in the file and that primary output contains each event once.
- For captured events, compare the rendered file payload with the corresponding primary payload, including newlines. Parse JSON lines as an additional semantic check, not a replacement for byte-preservation checks.
- Include Unicode, bound fields, merged context variables, exception output, and console ANSI escapes when colors are enabled.
- Verify disabled levels and processor-dropped events appear in neither destination. Exercise TRACE and normal level aliases.
- Verify `.bind()` and other standard derivatives retain tee behavior and do not mutate the original logger's context.
- Exercise awaited async logger methods inside an async function using the existing test setup or asyncio.run; no additional async testing dependency is required.

### Scope Boundaries And Destinations

- Inside the block, emit through the original logger, an unrelated logger, stdlib logging, and print; none may appear in the scope file.
- Assert stdout and stderr object identities are unchanged across scope entry and exit relative to the test's already-established capture environment.
- Exercise both a lazy logger and an already-bound logger, including a logger obtained before finalized configuration.
- Verify stdout, stderr, and PYTHON_LOG_PATH file destinations in both rendering modes. Exercise explicit supported factory destinations as well.
- Verify finalized configuration does not prevent creating a scope and that entering/exiting a scope does not reconfigure logging.

### Cleanup And Concurrency

- Verify append behavior with a pre-existing file, invalid parent paths, and unsupported backends rejected before file creation.
- Raise inside the block, then reuse both the scoped logger and a bound derivative; the original exception propagates and later events go only to the primary output.
- Verify nested scope behavior shown above, including retained inner loggers after inner and outer closure.
- Run independent asyncio tasks with separate scoped loggers and distinct files; assert no cross-file leakage. Pass a scoped logger explicitly to another task and verify its events are captured while open.
- Use threads to verify shared-logger writes and emission concurrent with closure cause no closed-file writes or corrupted records. Do not assert which side wins the closure race unless synchronization establishes it.
- Verify failure propagation for file writes using an available real failing destination or an existing approved testing pattern. Do not introduce production injection options or silent fallback solely for testing.

Run the repository-required non-integration suite with `pytest --ignore=tests/integration`, without `-q`. Run `pytest tests/integration` only if that directory exists. If environment/configuration failures block execution, report them rather than changing unrelated infrastructure. Run a non-mutating diff whitespace check and the project's applicable type/lint checks without unsolicited formatting changes.

Completion requires passing relevant tests, documented JSON and lifetime behavior, no global stream/configuration mutation, and an explicit report of any validation that could not run. This handoff is a plan, not evidence that those checks have passed.
