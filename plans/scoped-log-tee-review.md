# Scoped Log Teeing: Implementation Review

Reviewed September 18, 2026 against the [implementation plan](scoped-log-tee.md).

Status: this review describes the earlier explicit-logger implementation. The [request-scoped design](request-scoped-log-tee.md) replaces that API and its capture boundaries; rendering and test-quality findings remain relevant.

The core design matches the plan, including default JSON logging. The findings below identify one behavior issue and improvements to tests, cleanup, and documentation. Line references describe the implementation at review time.

## 1. [P2] Preserve The Original Printer Payload

Location: `structlog_config/tee.py:49`, `_TeePrinter._emit`.

The tee converts between text and bytes before forwarding to the original printer. With `json_logger=True` and an explicit `PrintLoggerFactory`, ordinary logging prints the bytes representation, while the scoped logger decodes it first. This changes primary output, even when using the retained scoped logger after scope exit.

Forward the original payload unchanged and perform encoding only for the mirror. Do not silently decode bytes with replacement or repair a renderer/backend mismatch in the tee layer.

Add a regression test comparing original and scoped primary output for JSON rendering with an explicit PrintLoggerFactory, including use after scope exit. This finding is based on code inspection; the separate runtime probe was blocked by uv cache permissions.

## 2. [P2] Strengthen Concurrency Tests

Locations: `tests/test_tee.py:588` and `tests/test_tee.py:576`.

The thread test sleeps, signals workers to stop before closing, and only checks that the file is nonempty. It does not establish that closure overlaps emission or verify complete records. Worker failures are not explicitly propagated to the test thread.

- Use events or barriers to establish emission before closure and emission after closure without relying on timing sleeps.
- Exercise closure while an emission is in progress and verify that closing waits for that emission.
- Propagate worker exceptions to the test thread and assert complete records and expected counts.
- Run the relevant checks in JSON mode as well, parsing every mirrored record to detect corruption.

The task-passing test directly awaits a coroutine, so it does not test a separate task. Use `asyncio.create_task()` and await completion while the scope is open.

## 3. [P2] Assert Exact Output Preservation

Locations: `tests/test_tee.py:67` and `tests/test_tee.py:145`.

The rendering comparison strips whitespace and checks line membership. Duplicate primary records, altered trailing whitespace, or newline changes can pass. Compare complete captured payloads for scoped emissions and assert exact record counts. Retain JSON parsing as an additional semantic check rather than replacing byte comparisons.

The ANSI check only asserts nonempty output after rendering with colors disabled. Changing NO_COLOR after emission does not exercise colored rendering. Explicitly enable colors before configuring the logger, assert escape sequences are present, and verify that the mirror preserves them.

Include Unicode and multiline exception output in preservation checks.

## 4. Simplify Dispatch And Cleanup

Locations: `structlog_config/tee.py:47` and `structlog_config/tee.py:185`.

- Once payload conversion is removed, use one forwarding path instead of separate PrintLogger, BytesLogger, and nested-tee branches.
- Remove redundant active-state tracking: `_file is not None` already indicates whether the mirror remains active.
- Wrap scoped logger construction and yielding in one `try/finally` so cleanup also covers BaseException during construction. The current construction handler catches only Exception.
- Preserve the lock shared by emission and closure, and detach the file before closing so a close failure cannot reactivate mirroring.

These are focused simplifications; retain supported backend validation, method dispatch, and existing scope semantics.

## 5. Document Operational Boundaries And Complete Destination Coverage

Location: `README.md:164` and `tests/test_tee.py`.

Document the following behavior alongside the examples:

- Mirror files are opened in append mode, and parent directories must already exist.
- Any task or thread explicitly given the scoped logger can mirror while the scope is open.
- Retained scoped loggers write only to their wrapped destination after scope exit.
- File failures propagate. If mirror output fails, primary output may already have succeeded.

Add coverage for stderr destinations and explicit BytesLoggerFactory destinations, verifying both primary routing and mirror contents.

## Validation And Limits

- `.venv/bin/pytest --ignore=tests/integration`: **166 passed**.
- The test run also emitted stdlib logging errors, including a text write to a binary stream. Passing assertions do not establish a clean logging run; these errors were not attributed to the tee implementation in this review.
- No `tests/integration` directory was present.
- `git diff --check` passed for tracked changes. Newly untracked implementation files are not covered by that command.
- Bare `pytest` was unavailable on the shell PATH; the existing virtualenv executable was used.
- An additional standalone runtime probe using uv was blocked by cache permissions. No environment repair was attempted.
- No implementation code was changed during the review.
