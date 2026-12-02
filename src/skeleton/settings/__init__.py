import sys

from decouple import config

_ENV_ALIASES = {
    "dev": "development",
    "development": "development",
    "test": "development",
    "prod": "production",
    "production": "production",
}

_raw = config("APP_ENV", default="development").strip().lower()

if _raw not in _ENV_ALIASES:
    raise ValueError(
        f"Invalid APP_ENV={_raw!r}. "
        f"Expected one of: {', '.join(sorted(_ENV_ALIASES))}"
    )

ENVIRONMENT = _ENV_ALIASES[_raw]


if ENVIRONMENT == "production":
    from .production import *  
else:
    from .development import *

print(f"[django-skeleton] settings: {ENVIRONMENT}", file=sys.stderr)
