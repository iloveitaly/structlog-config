from structlog.processors import ExceptionRenderer
from structlog.typing import EventDict, WrappedLogger

from structlog_config._log_capture import start_capture, stop_capture
from structlog_config.formatters import get_json_exception_formatter

from .record import LogRecord


class RecordCollector:
    "Structlog processor that captures log records into a list during a test"

    def __init__(self, records: list[LogRecord]):
        self._records = records
        self._exception_renderer = ExceptionRenderer(get_json_exception_formatter())
        self.active = False

    def _extract_exception_extra(
        self, logger: WrappedLogger, method: str, event_dict: EventDict
    ) -> dict[str, object]:
        "Render exc_info into a structured exception field without mutating event_dict"

        if "exception" in event_dict or "exc_info" not in event_dict:
            return {}

        rendered = self._exception_renderer(
            logger, method, {"exc_info": event_dict["exc_info"]}
        )
        if "exception" not in rendered:
            return {}

        return {"exception": rendered["exception"]}

    def _processor(
        self, logger: WrappedLogger, method: str, event_dict: EventDict
    ) -> EventDict:
        "Normalize and collect an event without changing the processor input"

        self._records.append(
            LogRecord.from_mapping(
                event_dict,
                source="in_process",
                default_level=method,
                extra_overrides=self._extract_exception_extra(
                    logger, method, event_dict
                ),
            )
        )

        return event_dict

    def start(self) -> bool:
        self.active = start_capture(self._processor)
        return self.active

    def stop(self) -> None:
        stop_capture(self._processor)
        self.active = False
