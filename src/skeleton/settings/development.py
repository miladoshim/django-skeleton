from .common import *

# ============================================================
# Static / Media
# ============================================================
STATIC_URL = "/static/"
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# ============================================================
# Database
# ============================================================
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", ""),
        "USER": config("DB_USERNAME", ""),
        "PASSWORD": config("DB_PASSWORD", ""),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}

# ============================================================
# Storage
# ============================================================
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "import_export": {"BACKEND": "storages.backends.s3boto3.S3Boto3Storage"},
    "sftp": {
        "BACKEND": "storages.backends.sftpstorage.SFTPStorage",
        "OPTIONS": {
            "HOST": "sftp.example.com",
            "PORT": 22,
            "USERNAME": "username",
            "PASSWORD": "password",
            "REMOTE_PATH": "/path/to/remote/directory",
        },
    },
}

DEFAULT_PROTOCOL = "http"

# ============================================================
# Session / CSRF
# ============================================================
SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_COOKIE_AGE = 1209600
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_DOMAIN = "localhost"

# ============================================================
# AWS S3 (dev — مقادیر از env)
# ============================================================
AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID", default="")
AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY", default="")
AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME", default="")
AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL", default="")
AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="us-east-1")
AWS_LOCATION = "static"
AWS_S3_CUSTOM_DOMAIN = (
    f"{AWS_S3_ENDPOINT_URL}/{AWS_STORAGE_BUCKET_NAME}"
    if AWS_S3_ENDPOINT_URL and AWS_STORAGE_BUCKET_NAME
    else ""
)

# ============================================================
# Email (console در dev)
# ============================================================
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
X_FRAME_OPTIONS = "SAMEORIGIN"

# ============================================================
# CORS
# ============================================================
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOWED_ORIGINS = [
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

# ============================================================
# Cache (Redis)
# ============================================================
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/0",
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "IGNORE_EXCEPTIONS": True,
            "SOCKET_CONNECT_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
            "CONNECTION_POOL_KWARGS": {"max_connections": 50, "retry_on_timeout": True},
        },
        "KEY_PREFIX": "skeleton_",
        "TIMEOUT": 300,
    },
    "select2": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/2",
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
        "KEY_PREFIX": "skeleton_select2_",
    },
    "admin_interface": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "TIMEOUT": 60 * 5,
    },
}

# ============================================================
# Celery (dev)
# ============================================================
CELERY_BROKER_URL = "redis://localhost:6379/1"

# ============================================================
# MeiliSearch
# ============================================================
MEILISEARCH = {
    "HOST": config("MEILISEARCH_HOST", default="http://localhost:7700"),
    "API_KEY": config("MEILISEARCH_API_KEY", default=""),
}

# ============================================================
# Dev-only apps & middleware
# ============================================================
INSTALLED_APPS += [
    "debug_toolbar",
    # "zeal",
]
MIDDLEWARE.append("debug_toolbar.middleware.DebugToolbarMiddleware")
# MIDDLEWARE.append("zeal.middleware.zeal_middleware")

ZEAL_RAISE = False
ZEAL_SHOW_ALL_CALLERS = True

INTERNAL_IPS = ["127.0.0.1"]
