# Request-Scoped Log Teeing: Revised Implementation Handoff

## Goal And Status

Design revised September 18, 2026. This supersedes [the explicit-logger design](scoped-log-tee.md). The user confirmed that capture includes existing structlog loggers and configured stdlib loggers, and that `tee_logs(path)` replaces `tee_logger(logger, path)`.

This is a design handoff. The code still implements the explicit-logger API; the revised behavior and README examples require implementation.

```python
from structlog_config import configure_logger, tee_logs

log = configure_logger(json_logger=True)
service_log = log.bind(service="billing")


def process_operation():
    service_log.info("operation started")


with tee_logs("operation.jsonl"):
    process_operation()
    log.info("operation finished")

log.info("outside capture")
```

All enabled records emitted through configured loggers in the active execution context are mirrored. The original destination receives its normal output. Concurrent requests can share exactly the same logger instance while writing to different request files. Sharing a logger reference alone does not share capture state.

## Public API And Capture Contract

- Export `tee_logs(path: str | Path)` as a synchronous context manager yielding None. Normal `with` works inside sync and async functions.
- Remove the unreleased `tee_logger` API, logger cloning, and its explicit-logger docs/tests. Do not retain a compatibility overload or two capture models.
- Install support through ordinary `configure_logger()` for default and explicit PrintLoggerFactory/BytesLoggerFactory instances. No extra flag or caller-supplied adapter is required.
- Scope entry/exit must not reconfigure logging, change levels, attach handlers, mutate logger instances, or replace stdout/stderr.
- Include existing lazy and bound/cached loggers created by the revised configuration, other module loggers using it, and stdlib library logs handled by structlog-config.
- Preserve level filtering and dropped-event behavior. "All logs" does not bypass existing filters.
- Exclude print/direct stream writes, subprocess output, independent custom logging pipelines, and records outside the active context or after its sink closes.
- Open binary files in append mode; require existing parent directories. Preserve console text as UTF-8 with colors and JSON payloads without re-serialization.
- Nested scopes mirror to every active sink. Use distinct paths; no deduplication, rotation, retention policy, or interprocess coordination is added.

## Context And Sink Ownership

Keep state in `structlog_config/tee.py`. Use one module-level `ContextVar[tuple[ScopeSink, ...]]` with an empty-tuple default. Use a dedicated variable, not structlog's event context: sink objects must never appear in records, and `log.clear()` must not disable capture.

Each sink owns a binary file and a threading lock. Write one complete rendered record and flush under the lock. Close under the same lock, clearing the file reference before closing; closed sinks ignore subsequent writes.

On entry, validate that the current structlog configuration has the integration installed before opening the file. Raise RuntimeError with an actionable configuration message otherwise, rather than creating an empty capture for an unsupported setup. Append the sink to the current immutable tuple and save the ContextVar token. On all exits, restore the token and close the sink with nested finally blocks so cleanup still happens if restoration or closure fails. Use explicit set/reset for Python >=3.12 compatibility.

Copied contexts share sink objects. Resetting the parent's token does not remove the sink from an already-created child task. Closing the shared sink is essential: a late child must not write to a closed file, reopen it, or continue extending a completed request log.

Only sink writes and closure share the sink lock. Do not hold sink locks while invoking the primary printer, formatter, or another sink. An emission reaching a sink before closure completes its write; one reaching it after closure is skipped. Primary output may already have succeeded in that race. Await request work inside the scope when full capture is needed. Do not promise total ordering across independent writers.

## Structlog Integration

Refactor the existing tee printer into a context-aware printer adapter installed once through an internal factory adapter in `configure_logger()`:

1. Resolve the original factory as today, including explicit factory precedence over PYTHON_LOG_PATH.
2. Determine effective JSON mode from the original factory before wrapping it, preserving BytesLoggerFactory auto-detection.
3. Pass the original factory to stdlib destination coordination so stream introspection is not confused by the adapter.
4. Wrap supported PrintLoggerFactory/BytesLoggerFactory instances once before passing them to structlog.configure. Forward factory arguments unchanged and wrap the resulting printer.
5. At every printer method call, read the current sink tuple, call the original printer method with the unchanged rendered payload, then mirror to the selected sinks. With no active sinks, simply delegate.

Keep the existing filtering bound-logger class, processors, binding, context helpers, async methods, TRACE, and numeric-level dispatch. Render once. Do not clone bound loggers or capture scope state at factory/printer construction: cached global loggers must select sinks at emission time.

Normal JSON configuration supplies orjson bytes; append these exact bytes plus a newline. For console output, encode the rendered string only for the mirror. Do not convert payload types on the primary path or repair a mismatched custom renderer/factory.

Arbitrary custom backends and processors requiring the original printer's exact identity are outside this change. Preserve their ordinary configuration behavior and reject tee activation for unsupported factory configurations. Retain lazy destinations and original printer synchronization. The no-scope path must avoid file I/O, extra rendering, and scope locks. Remove cloning-related constructor protocols and deepcopy machinery that are no longer needed; do not add Any-based typing escapes.

## Stdlib Integration

Add tee-aware emission to every handler created by `redirect_stdlib_loggers`: default lazy streams, explicit supported stream destinations, PYTHON_LOG_PATH files, and per-logger path overrides.

Use a shared emission routine and minimal StreamHandler/FileHandler subclasses preserving current destination and file lifecycle behavior. `_LazyStreamHandler` should retain its lazy stream property while using that routine. Stream/path helpers should return tee-aware handlers.

- Select active sinks in the emitting thread, format the LogRecord once, write the result plus the handler terminator to primary, flush, and mirror that exact string encoded as UTF-8.
- Preserve filtering, handler locks, levels, propagation, formatting, and primary-error handling. Keep mirror writes outside stdlib's broad primary-error handler so mirror failures propagate rather than disappearing through handleError.
- On primary failure, use the existing handler error behavior and skip the mirror. Structlog primary failures still propagate. Mirror write/flush failures propagate after primary success; destinations are not transactional.
- Do not add a second FileHandler on scope entry or format the same event twice. Do not attach a root-only hook: configured per-logger paths may disable propagation.
- FileHandler.emit in the inspected Python implementation explicitly calls StreamHandler.emit. A mixin relying only on cooperative super() will be bypassed. Give the tee file handler an explicit emission path retaining open/reopen behavior and invoking the shared routine once.

Stdlib JSON formatting produces text while structlog produces bytes. Both can append to a single binary JSONL sink. Preserve each stack's rendered record rather than making their serializers identical. Keep the current renderer-last processor contract intact, including the stdlib code replacing the final orjson renderer.

## Configuration And Migration

Configure once at startup using the revised implementation; scopes then work after `finalize_configuration=True`. Loggers cached/bound after this setup but before a request must work without replacement.

A lazy logger acquired before setup can resolve to the revised configuration on first use. A logger already bound to an old or independent backend cannot be retrofitted by a ContextVar alone. Do not traverse and patch live objects: normal application restart/configuration after upgrading is the migration path.

Preserve unrelated working-tree changes. Adapt the current tee implementation and tests; do not revert another engineer's work wholesale. The previous review's rendering and deterministic-test recommendations remain relevant, but its explicit-logger capture assumptions are superseded.

## HTTP Request Integration And Context Boundaries

Keep the package framework-independent. Document a small pure ASGI wrapper in README rather than adding a FastAPI dependency or middleware API.

- Generate a UUID filename per HTTP request under an application-created directory. Use `.jsonl` with JSON logging and never derive paths directly from unchecked request input.
- Use the existing `log.context(request_id=...)` helper and enter tee_logs around the entire `await app(scope, receive, send)` call.
- Wrap the completed FastAPI/Starlette application externally so application middleware, error responses, streaming bodies, and framework background work awaited before app return stay inside the scope.
- Keep per-request state local to `__call__`. Pass lifespan and websocket scopes through unchanged.
- Log request start and explicitly log an uncaught exception inside the scope before re-raising. The tee only captures emitted records; it does not log exceptions automatically.
- Server logs emitted outside the wrapper are not guaranteed capture. Detached tasks after app return are beyond the file lifetime. Sharing a request_id field does not activate capture.
- Use pure ASGI instead of closing a scope after only `call_next()`, since streaming can continue afterward and BaseHTTPMiddleware has context propagation limitations.

Direct calls/awaited coroutines use the active context. Child asyncio tasks normally inherit it at creation. Awaited structlog async methods and asyncio.to_thread propagate it; test both. A task created before scope entry does not gain capture simply because it is awaited inside the block.

For raw threads/direct executor submissions, explicitly propagate a fresh copy_context for each concurrent job. Do not promise implicit propagation across runtimes/thread configurations. Queue listeners, independent workers, and subprocesses are outside v1; consumers cannot infer the scope from logger references or request_id. Detached children may retain a closed sink reference but must not extend its lifetime.

Mark README examples as planned until implementation is delivered, then remove that marker.

## Acceptance Tests

Use real loggers, temporary files, and existing capture helpers. Synchronize concurrency with events/barriers instead of sleeps, propagate thread failures, and do not replace process streams in production code.

1. Reuse the same global logger and bound derivative before, during, and after tee_logs. Capture only in-scope events while keeping primary output unchanged. Include another module's existing logger and a newly acquired logger.
2. Include stdlib library logs, warnings routed through this package, and non-propagating per-logger path overrides once each. Preserve level overrides and dropped-event filtering.
3. Interleave requests A/B and an unscoped task, all using identical shared structlog and stdlib logger instances. Assert exact file event sets/counts and no leakage; primary receives all events once.
4. Test child tasks created in scope, tasks created beforehand, awaited async logger methods, asyncio.to_thread, explicit copy_context executor work, and an explicitly empty-context negative case.
5. Let a child outlive its parent using deterministic synchronization. Its later log must reach primary only, without closed-file errors or file growth. Exercise simultaneous sink writes/closure and verify complete records.
6. Test nested scopes, exception/cancellation cleanup, restoration, and log.clear not changing tee state. No sink remains active after a failing request.
7. Parameterize console/JSON. Compare complete mirrored payloads with compatible primary output, including newlines, Unicode, explicitly enabled colors, structured exceptions, and context fields. Assert single processor execution, filtering, TRACE, and aliases.
8. Cover stdout/stderr, PYTHON_LOG_PATH files, explicit PrintLoggerFactory/BytesLoggerFactory, lazy resolution, factory precedence, finalized configuration, and cached loggers.
9. Test missing/unsupported configuration rejection before file creation, append mode, missing parents, mirror failures, and each stack's existing primary-error behavior. Entry/exit must not alter global config, handlers, streams, or levels.
10. Exercise the README ASGI pattern with concurrent HTTP scopes, streaming, awaited framework background work, exception logging before closure, and non-HTTP pass-through. A direct ASGI harness can avoid new dependencies.

Run `pytest --ignore=tests/integration` using the project environment and integration tests only if the directory exists. Report environment failures rather than repairing unrelated infrastructure. Check diff whitespace. Replace tests asserting the old explicit-logger boundaries; those expectations are now reversed.

## Sources And Evidence

- [Python contextvars](https://docs.python.org/3/library/contextvars.html): context-local state, tokens, and restoration.
- [Python asyncio tasks](https://docs.python.org/3/library/asyncio-task.html): task context copying and to_thread propagation.
- [Structlog async implementation](https://www.structlog.org/en/stable/_modules/structlog/_native.html): context copying before executor dispatch.
- [Starlette middleware](https://starlette.dev/middleware/): pure ASGI wrapping and context limitations.

Current configuration, factories, handlers, and tee code were inspected for this revision. No revised runtime code or new behavioral tests were executed. The previous implementation's test results do not validate the broader capture model.
