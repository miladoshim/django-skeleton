import dj_database_url

from .common import *

# ============================================================
# Database
# ============================================================
DATABASES = {
    "default": dj_database_url.config(
        default=config("DATABASE_URL", default=""),
        conn_health_checks=True,
        engine="django.db.backends.postgresql",
    )
}

# ============================================================
# Storage (S3)
# ============================================================
STORAGES = {
    "default": {"BACKEND": "apps.core.services.storage_service.MediaStorage"},
    "staticfiles": {"BACKEND": "apps.core.services.storage_service.StaticStorage"},
    "import_export": {"BACKEND": "apps.core.services.storage_service.MediaStorage"},
}

DEFAULT_PROTOCOL = "https"

# ============================================================
# AWS S3 (production — فقط از env)
# ============================================================
AWS_ACCESS_KEY_ID = config("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = config("AWS_SECRET_ACCESS_KEY")
AWS_STORAGE_BUCKET_NAME = config("AWS_STORAGE_BUCKET_NAME")
AWS_S3_ENDPOINT_URL = config("AWS_S3_ENDPOINT_URL")
AWS_S3_REGION_NAME = config("AWS_S3_REGION_NAME", default="us-east-1")
AWS_LOCATION = "uploads"
AWS_STATIC_LOCATION = "static"
AWS_S3_CUSTOM_DOMAIN = config("AWS_S3_CUSTOM_DOMAIN", default="")
AWS_S3_USE_SSL = True
AWS_S3_VERIFY = True
AWS_S3_CHECK_BUCKET = False
AWS_S3_ADDRESSING_STYLE = "path"
AWS_S3_SIGNATURE_VERSION = "s3v4"
AWS_QUERYSTRING_AUTH = False
AWS_DEFAULT_ACL = "public-read"

STATIC_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{AWS_STATIC_LOCATION}/"
MEDIA_URL = f"https://{AWS_S3_CUSTOM_DOMAIN}/{AWS_LOCATION}/"

# ============================================================
# Security
# ============================================================
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_PRELOAD = True
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True

SESSION_ENGINE = "django.contrib.sessions.backends.cached_db"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_DOMAIN = config("CSRF_COOKIE_DOMAIN", default=".skeleton.ir")
CSRF_USE_SESSIONS = False

CSRF_TRUSTED_ORIGINS = config(
    "CSRF_TRUSTED_ORIGINS",
    cast=lambda v: [s.strip() for s in v.split(",")],
    default="http://skeleton.ir,https://skeleton.ir,https://*.skeleton.ir",
)

X_FRAME_OPTIONS = "DENY"
CORS_PREFLIGHT_MAX_AGE = 86400
CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    cast=lambda v: [s.strip() for s in v.split(",")],
    default="http://skeleton.ir,https://skeleton.ir,https://*.skeleton.ir",
)

# ============================================================
# Email (SMTP)
# ============================================================
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = config("MAIL_HOST", default="")
EMAIL_PORT = config("MAIL_PORT", cast=int, default=587)
EMAIL_HOST_USER = config("MAIL_USER", default="")
EMAIL_HOST_PASSWORD = config("MAIL_PASSWORD", default="")
EMAIL_USE_TLS = True
EMAIL_USE_SSL = False

# ============================================================
# Cache (Redis)
# ============================================================
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("REDIS_URL"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "IGNORE_EXCEPTIONS": True,
            "SOCKET_CONNECT_TIMEOUT": 5,
            "SOCKET_TIMEOUT": 5,
            "CONNECTION_POOL_KWARGS": {
                "max_connections": 100,
                "retry_on_timeout": True,
            },
        },
        "KEY_PREFIX": "skeleton_",
        "TIMEOUT": 300,
    },
    "select2": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("SELECT2_CACHE_URL", default=config("REDIS_URL")),
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
        "KEY_PREFIX": "skeleton_select2_",
    },
    "admin_interface": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config("REDIS_URL"),
        "TIMEOUT": 60 * 5,
        "KEY_PREFIX": "skeleton_admin_interface_",
    },
}

# ============================================================
# Channels (Redis)
# ============================================================
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {"hosts": [config("REDIS_URL")]},
    },
}

# ============================================================
# Celery
# ============================================================
CELERY_BROKER_URL = config("CELERY_BROKER_URL")

# ============================================================
# CacheOps (اختیاری — اگر django-cacheops نصب باشد)
# ============================================================
CACHEOPS_REDIS = config("CACHEOPS_REDIS", default=config("REDIS_URL", default=""))
CACHEOPS_ENABLED = True

# ============================================================
# Whitenoise در prod از S3 استفاده می‌کنیم، پس نیازی به finders نیست
# ============================================================
WHITENOISE_USE_FINDERS = False
WHITENOISE_AUTOREFRESH = False
