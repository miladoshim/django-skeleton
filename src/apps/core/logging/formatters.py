import json
import logging
import traceback
from datetime import datetime, timezone


class JSONFormatter(logging.Formatter):
    """فرمت JSON برای پروداکشن — مناسب ELK/Loki/Datadog."""

    def format(self, record):
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            # استفاده از فیلد correlation_id که توسط django_guid تزریق می‌شود
            "correlation_id": getattr(record, "correlation_id", None),
        }

        if record.exc_info:
            payload["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "stack": "".join(traceback.format_exception(*record.exc_info)),
            }

        return json.dumps(payload, ensure_ascii=False, default=str)


class ConsoleFormatter(logging.Formatter):
    """فرمت رنگی برای توسعه."""

    COLORS = {
        "DEBUG": "\033[36m",
        "INFO": "\033[32m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[41m",
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelname, "")
        rid = getattr(record, "correlation_id", "-")
        out = f"{color}{record.levelname:<8}{self.RESET} [{record.name}] [{rid}] {record.getMessage()}"
        if record.exc_info:
            out += "\n" + "".join(traceback.format_exception(*record.exc_info))
        return out