from pathlib import Path


def build_logging_config(log_dir) -> dict:
    """
    LOGGING config builder.
    LOG_DIR رو به‌عنوان پارامتر می‌گیرد (نه از settings)
    تا در سطح ماژول به settings دست نزند و circular import نسازد.
    """
    log_dir = Path(log_dir)

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "filters": {
            "correlation_id": {
                "()": "django_guid.log_filters.CorrelationId",
            },
        },
        "formatters": {
            "medium": {
                "format": "%(levelname)s [%(correlation_id)s] %(name)s - %(message)s"
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "medium",
                "filters": ["correlation_id"],
            },
            "daily_file": {
                "level": "INFO",
                "class": "logging.handlers.TimedRotatingFileHandler",
                "filename": str(log_dir / "system.log"),
                "when": "D",
                "interval": 1,
                "backupCount": 7,
                "encoding": "utf-8",
                "formatter": "medium",
            },
            "error_file": {
                "level": "ERROR",
                "class": "logging.handlers.TimedRotatingFileHandler",
                "filename": str(log_dir / "errors.log"),
                "when": "D",
                "interval": 1,
                "backupCount": 14,
                "encoding": "utf-8",
                "formatter": "medium",
            },
        },
        "loggers": {
            "django_guid": {
                "handlers": ["console"],
                "level": "WARNING",
                "propagate": False,
            },
            "import_export": {"handlers": ["console"], "level": "INFO"},
            "django.request": {
                "handlers": ["console"],
                "level": "DEBUG",
                "propagate": True,
            },
        },
    }
