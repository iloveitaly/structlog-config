from collections.abc import Mapping
from typing import Literal, Self

from pydantic import BaseModel, Field

_KNOWN_FIELDS = frozenset(
    {"level", "logger", "logger_name", "event", "timestamp", "_record", "exc_info"}
)
_LEVEL_ALIASES = {"WARN": "WARNING", "FATAL": "CRITICAL"}


class LogRecord(BaseModel):
    "A normalized record from in-process or subprocess logging"

    level: str
    event: str
    logger: str | None = None
    timestamp: str | None = None
    extra: dict[str, object] = Field(default_factory=dict)
    source: Literal["in_process", "subprocess"] = "in_process"
    pid: int | None = None

    @classmethod
    def from_mapping(
        cls,
        data: Mapping[str, object],
        *,
        source: Literal["in_process", "subprocess"],
        default_level: str = "unknown",
        pid: int | None = None,
        extra_overrides: Mapping[str, object] | None = None,
    ) -> Self:
        "Normalize a structlog event dict or parsed JSON object into a LogRecord"

        raw_level = data.get("level") or default_level or "unknown"
        level = str(raw_level).strip().upper() or "UNKNOWN"
        level = _LEVEL_ALIASES.get(level, level)

        raw_event = data.get("event")
        event = str(raw_event) if raw_event is not None else ""

        raw_logger = data.get("logger")
        if raw_logger is None or raw_logger == "":
            raw_logger = data.get("logger_name")
        logger_name = (
            str(raw_logger) if raw_logger is not None and raw_logger != "" else None
        )

        raw_timestamp = data.get("timestamp")
        timestamp = str(raw_timestamp) if raw_timestamp is not None else None

        extra = {key: value for key, value in data.items() if key not in _KNOWN_FIELDS}
        if extra_overrides:
            extra.update(extra_overrides)

        return cls(
            level=level,
            event=event,
            logger=logger_name,
            timestamp=timestamp,
            extra=extra,
            source=source,
            pid=pid,
        )
