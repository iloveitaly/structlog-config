# Observer-Based Log Tee: Implementation Plan

Status: proposed; no runtime changes made. Based on the current request-scoped `tee_logs` implementation and `_log_capture.py`, rather than the older implementation status in the other tee plans.

## Recommendation And Contract Decision

Reuse `capture_event` to write scoped **structured JSONL events**. Preserve the `tee_logs(path_or_stream)` API, execution-context isolation, and sink ownership. Replace the printer/factory wrappers and tee-specific stdlib handlers with one observer.

This requires accepting a change from copying output to recording events. `capture_event` runs before rendering and primary output, so it cannot preserve all existing tee guarantees:

| Behavior | Current tee | Proposed observer tee |
| --- | --- | --- |
| Capture format | Exact rendered output, including console colors and handler terminators | JSONL regardless of primary format |
| Rendering work | Reuses the primary payload | Serializes a separate capture payload |
| Primary write fails | No mirror write | Event may already be captured |
| Capture write fails, structlog | Primary has already succeeded; error propagates | Error propagates before primary output |
| Capture write fails, stdlib | Mirror error propagates after primary success | Ordinary handler error policy handles formatter/observer failure; primary may be skipped |
| Application replaces a handler's formatter | Tee still copies its output | Capture requires retaining the configured processor formatter |

Confirm these contract changes before implementation. If byte-for-byte output copying or primary-first failure semantics remain requirements, retain the current output hooks; the existing event observer cannot provide them. A separate post-output observer would still need integration with printers and handlers.

## Keep

- `configure_logger(enable_tee=True)` as startup opt-in; disabled by default
- Configuration before logger creation; no processor-list mutation
- `tee_logs` yielding `None`, append mode, existing parent directory requirement
- Text/binary caller streams staying open and at their current position
- `_ACTIVE_SINKS` as a separate ContextVar, nesting, and request isolation
- `ScopeSink` locking, flushing, ownership, and disabling shared sinks on closure
- Context propagation and closed-sink behavior for child tasks and threads
- Level filtering, context fields, exception information, and configured stdlib logger coverage

## Implementation

1. **Use one long-lived tee observer.** Register a single module-level callback through `start_capture` after `configure_logger` installs the processor chain. It reads `_ACTIVE_SINKS` at event emission. Never register individual request sinks in the global observer list: that would mix concurrent requests. Leave pytest's collector registration independent.

2. **Keep scope entry and exit local.** `tee_logs` opens or accepts a stream, adds its sink to the ContextVar tuple, and resets/closes it in `finally`. It does not change observers, processors, handlers, or logging levels. Return before copying or serializing events when there are no open sinks, including inherited references to closed sinks.

3. **Serialize a copied event once.** Create an explicit dictionary copy, normalize exceptions using the package's existing JSON exception formatter, and serialize with orjson plus one newline. Distribute those bytes to all active sinks; text sinks decode UTF-8 as today. Never run the primary processor chain again or mutate the event passed to other observers and the primary renderer. Preserve already-formatted JSON exceptions; console-mode events still need raw `exc_info` normalized on the copy. Do not add blanket string coercion for unsupported values.

4. **Use the same hook for stdlib records.** `redirect_stdlib_loggers` already includes `capture_event` through `get_default_processors`. Keep that integration and the final renderer contract, including stdlib's text JSON renderer. Verify default handlers, per-logger file overrides, warnings, and non-propagating configured loggers deliver each event once. Independently configured handlers/formatters are outside this capture contract.

5. **Remove output interception.** Delete `_TeePrinter`, `_TeeLoggerFactory`, factory wrapping, `_emit_with_tee`, and the tee-specific handler classes. Use ordinary StreamHandler/FileHandler instances while preserving destination resolution, binary stream adapters, lazy stdout/stderr lookup, and file ownership. Replace factory-type detection in `is_tee_configured` with observer registration and hook presence checks.

6. **Define configuration lifecycle.** Repeated `enable_tee=True` configuration registers the callback idempotently. `enable_tee=False` unregisters only the tee callback; pytest collectors remain registered. Disabling therefore stops tee delivery even through retained loggers; open scopes still close normally. New scope entry retains the existing RuntimeError for disabled teeing. Missing `capture_event` during registration logs ERROR and skips registration, matching the agreed observer behavior. No assertions or insertion into processor lists.

7. **Update documentation.** Describe tee files as JSONL event captures, distinguish them from exact primary-output copies, and explain error ordering and the configured-formatter requirement. Update examples to use `.jsonl`. Preserve the HTTP request usage pattern. Mark the older rendered-output tee plan as superseded for this contract after the decision is accepted.

## Validation

- Adapt `tests/tee/test_capture.py` to assert parsed event contents/counts and unchanged primary output independently. Cover console and JSON primaries, Unicode, exceptions, TRACE, dropped events, text/binary streams, destinations, append mode, and missing configuration. Replace exact-copy/custom-terminator expectations explicitly.
- Keep `tests/tee/test_contexts.py` and `tests/tee/test_asgi.py` coverage for concurrent requests, nesting, cancellation, inherited tasks, explicit thread context propagation, closure races, and caller-stream ownership. Use events/barriers for concurrency tests.
- Verify capture serialization occurs once per event across nested sinks, primary processors run once, and original event fields survive observer serialization. Test the changed primary/capture failure ordering for structlog and stdlib separately.
- Run teeing and `captured_logs` together: both receive the event once, stopping either leaves the other working, and reconfiguration does not duplicate observer registration.
- Benchmark disabled teeing, enabled teeing without an active scope, and active JSONL capture. Compare with the current implementation. Report the additional serialization cost; do not assume the refactor improves performance.
- Run `uv run pytest --ignore=tests/integration`, then `uv run pytest tests/integration` only if that directory exists. Stop on environment/system failures. Run `git diff --check`; no lint or new dependencies are needed.

## References

- [Structlog processor execution](https://www.structlog.org/en/stable/processors.html): processors execute before the output logger
- [Structlog standard-library integration](https://www.structlog.org/en/stable/standard-library.html): ProcessorFormatter bridges configured stdlib records into the processor pipeline
- [Python context variables](https://docs.python.org/3/library/contextvars.html): scope state and restoration

Source and existing tests were inspected for this plan. No implementation or tests were run.
