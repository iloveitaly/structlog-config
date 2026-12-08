"""
Share log capture across existing structlog logger instances.

An observer is a registered callback receiving the underlying logger, method
name, and event dictionary before rendering. Here, RecordCollector._processor
uses that callback to append a LogRecord; callback return values are ignored.

A bound logger is structlog's wrapper around an underlying logger, stored
context fields, and a processor chain (the ordered callbacks that transform
an event before output). For example, log.bind(component="api") creates a
bound logger that includes component="api" in subsequent events. It retains
its processor chain when structlog's global configuration changes, so capture
must remain reachable through that existing chain.

Configure logging before creating loggers or registering observers.
"""

import structlog
from structlog.typing import EventDict, Processor, WrappedLogger

from .constants import package_logger

_observers: list[Processor] = []


def capture_event(logger: WrappedLogger, method: str, event_dict: EventDict) -> EventDict:
    if not _observers:
        return event_dict

    for observer in tuple(_observers):
        observer(logger, method, event_dict)

    return event_dict


def start_capture(observer: Processor) -> bool:
    "Register an observer after verifying that logging includes the capture hook"

    processors = structlog.get_config()["processors"]
    # bound loggers retain their processor list, so the hook must already be configured
    if capture_event not in processors:
        package_logger.error(
            "capture_event is missing; call configure_logger() before starting log capture"
        )
        return False

    if observer not in _observers:
        _observers.append(observer)

    return True


def stop_capture(observer: Processor) -> None:
    if observer not in _observers:
        return

    # retained chains keep the stateless hook; unregistering releases the test's records
    _observers.remove(observer)
