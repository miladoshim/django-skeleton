import os
import sys
from datetime import timedelta
from pathlib import Path

from decouple import config
from django.contrib import messages
from django_guid.integrations import CeleryIntegration
from import_export.formats.base_formats import CSV, XLSX

# ============================================================
# Paths
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent
BASE_BASE_DIR = BASE_DIR.parent
TEMPLATE_DIR = str(BASE_BASE_DIR / "templates" / "skeleton")
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_BASE_DIR / "static" / "skeleton"]
STATICFILES_FINDERS = (
    "django.contrib.staticfiles.finders.FileSystemFinder",
    "django.contrib.staticfiles.finders.AppDirectoriesFinder",
)
LOG_DIR = BASE_DIR / "logs"

sys.path.insert(0, str(BASE_DIR / "apps"))

# ============================================================
# Environment / Security
# ============================================================
DEBUG = config("DEBUG", default=False, cast=bool)
TESTING = "test" in sys.argv or "PYTEST_VERSION" in os.environ

SECRET_KEY = config("SECRET_KEY", default="")
ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    cast=lambda v: [s.strip() for s in v.split(",")],
    default="*",
)

DOMAIN = config("APP_DOMAIN", default="skeleton.ir")
SITE_NAME = config("APP_NAME", default="skeleton")
SITE_ID = 1

# ============================================================
# Whitnoise (dev-friendly; prod override می‌شود)
# ============================================================
WHITENOISE_USE_FINDERS = DEBUG
WHITENOISE_AUTOREFRESH = DEBUG
WHITENOISE_MAX_AGE = 31536000
WHITENOISE_INDEX_FILE = True

# ==========================================================
# Applications
# ==========================================================
DJANGO_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",
    "django.contrib.sitemaps",
    "django.contrib.humanize",
    "django.contrib.postgres",
]

THIRD_PARTY_APPS = [
    # Async
    "channels",
    # Admin
    "admin_interface",
    "colorfield",
    # DRF / API
    "rest_framework",
    "rest_framework.authtoken",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    # "drf_api_logger",
    "corsheaders",
    "django_filters",
    # Auth
    "social_django",
    # Editors
    # "martor",
    "django_ckeditor_5",
    # Content
    "import_export",
    "hitcount",
    "treebeard",
    "meta",
    "taggit",
    "taggit_labels",
    "taggit_selectize",
    # "matomo",
    "pwa",
    # "redirects",
    # "star_ratings",
    "robots",
    # Storage
    "storages",
    # "django_cleanup.apps.CleanupConfig",
    # Celery
    "django_celery_results",
    "django_celery_beat",
    # UI / Templates
    "crispy_forms",
    "django_cotton",
    "django_minify_html",
    # Observability
    "django_guid",
    # Iranian / Local
    "azbankgateways",
    "iranian_cities",
    # Utilities
    "django_extensions",
    "cache_cleaner",
    "schema_viewer",
    "django_admin_trap",
    "utils",
]


LOCAL_APPS = [
    "apps.core.apps.CoreConfig",
    "apps.accounts.apps.AccountsConfig",
    "apps.blog.apps.BlogConfig",
    "apps.api.apps.ApiConfig",
    "apps.financial.apps.FinancialConfig",
    "apps.pages.apps.PagesConfig",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ============================================================
# Middleware
# ============================================================
MIDDLEWARE = [
    "django_guid.middleware.guid_middleware",
    # "redirects.middleware.RedirectMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.cache.UpdateCacheMiddleware",
    "django.middleware.cache.FetchFromCacheMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "csp.middleware.CSPMiddleware",
    # "drf_api_logger.middleware.api_logger_middleware.APILoggerMiddleware",
    "django_minify_html.middleware.MinifyHtmlMiddleware",
    "apps.core.middlewares.RequestIdMiddleware",
    "apps.accounts.middlewares.SaveUserSessionMiddleware",
]

# ============================================================
# URLs / Templates
# ============================================================
ROOT_URLCONF = "skeleton.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [TEMPLATE_DIR],
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "social_django.context_processors.backends",
                "social_django.context_processors.login_redirect",
                "apps.core.context_processors.global_variables",
            ],
            "builtins": ["django_cotton.templatetags.cotton"],
            "loaders": [
                (
                    "django.template.loaders.cached.Loader",
                    [
                        "django_cotton.cotton_loader.Loader",
                        "django.template.loaders.filesystem.Loader",
                        "django.template.loaders.app_directories.Loader",
                    ],
                )
            ],
        },
    },
]

# ============================================================
# Auth
# ============================================================
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "social_core.backends.github.GithubOAuth2",
    "django.contrib.auth.backends.ModelBackend",
    "apps.accounts.backends.EmailMobileUsernameBackend",
]

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "apps.accounts:login_classic"
LOGIN_REDIRECT_URL = "apps.pages:home_view"
LOGOUT_REDIRECT_URL = "apps.pages:home_view"
ACCOUNT_LOGOUT_REDIRECT_URL = "apps.accounts:login_classic"
ACCOUNT_SIGNUP_REDIRECT_URL = "apps.pages:home_view"
SOCIAL_AUTH_LOGIN_REDIRECT_URL = "/"

# ============================================================
# ASGI / Channels
# ============================================================
ASGI_APPLICATION = "skeleton.asgi.application"
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# ============================================================
# i18n / TZ
# ============================================================
LANGUAGE_CODE = "fa-IR"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_DJANGO_JQUERY = True

# ============================================================
# REST Framework
# ============================================================
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
        "apps.api.renderers.CommonRenderer",
    ],
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "login": "5/minute",
        "register": "10/hour",
        "password_reset": "5/hour",
        "social_auth": "30/hour",
        "verify_email": "5/minute",
        "profile": "1000/day",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 24,
    "EXCEPTION_HANDLER": "utils.exception_handler.custom_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=6),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_BLACKLIST_ENABLED": True,
}

REST_AUTH = {
    "USE_JWT": True,
    "JWT_AUTH_COOKIE": "access_token",
    "JWT_AUTH_REFRESH_COOKIE": "refresh_token",
    "JWT_AUTH_HTTPONLY": True,
}

SPECTACULAR_SETTINGS = {
    "VERSION": "1.0.0",
    "TITLE": "skeleton API V1",
    "DESCRIPTION": "skeleton api project",
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "SERVE_INCLUDE_SCHEMA": False,
}

CORS_ALLOW_METHODS = ["DELETE", "GET", "OPTIONS", "PATCH", "POST", "PUT"]
CORS_ALLOW_CREDENTIALS = True

# ============================================================
# DRF API Logger
# ============================================================
DRF_API_LOGGER_DATABASE = False
DRF_API_LOGGER_SIGNAL = True
DRF_LOGGER_QUEUE_MAX_SIZE = 100
DRF_LOGGER_INTERVAL = 5
DRF_API_LOGGER_SLOW_API_ABOVE = 200
DRF_API_LOGGER_MAX_REQUEST_BODY_SIZE = 32768
DRF_API_LOGGER_MAX_RESPONSE_BODY_SIZE = 65536

# ============================================================
# Celery
# ============================================================
CELERY_TIMEZONE = TIME_ZONE
CELERY_ENABLE_UTC = True
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_RESULT_EXTENDED = True
CELERY_ACCEPT_CONTENT = ["application/json"]
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BEAT_SCHEDULER = "django_celery_beat.schedulers:DatabaseScheduler"
CELERY_RESULT_BACKEND = "django-db"
CELERY_CACHE_BACKEND = "default"
CELERY_TASK_DEFAULT_QUEUE = "default"

# ============================================================
# Cache (session)
# ============================================================
CACHE_MIDDLEWARE_SECONDS = 60
CACHE_TTL = 300
SESSION_CACHE_ALIAS = "default"
SESSION_SAVE_EVERY_REQUEST = True

# ============================================================
# AWS base
# ============================================================
AWS_IS_GZIPPED = True
AWS_QUERYSTRING_EXPIRE = 3600
AWS_S3_FILE_OVERWRITE = False
AWS_S3_OBJECT_PARAMETERS = {"CacheControl": "max-age=86400"}

# ============================================================
# Uploads
# ============================================================
DATA_UPLOAD_MAX_MEMORY_SIZE = 524288000
FILE_UPLOAD_MAX_MEMORY_SIZE = 524288000
FILE_UPLOAD_PERMISSIONS = 0o644
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o755
FILE_UPLOAD_HANDLERS = [
    "django.core.files.uploadhandler.MemoryFileUploadHandler",
    "django.core.files.uploadhandler.TemporaryFileUploadHandler",
]

# ============================================================
# Logging (با django_guid)
# ============================================================
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "default": "django_guid",
    "filters": {
        "correlation_id": {"()": "django_guid.log_filters.CorrelationId"},
        "celery_tracing": {"()": "django_guid.integrations.celery.log_filters.CeleryTracing"},
        "request_filter": {
            "()": "django.utils.log.CallbackFilter",
            "callback": lambda r: r.name != "django.request" or r.levelname != "INFO",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "medium",
            "filters": ["correlation_id", "celery_tracing"],
        },
        "daily_file": {
            "level": "INFO",
            "class": "logging.handlers.TimedRotatingFileHandler",
            "filename": str(LOG_DIR / "system.log"),
            "when": "D",
            "interval": 1,
            "backupCount": 7,
            "encoding": "utf-8",
            "formatter": "medium",
        },
        "error_file": {
            "level": "ERROR",
            "class": "logging.handlers.TimedRotatingFileHandler",
            "filename": str(LOG_DIR / "errors.log"),
            "when": "D",
            "interval": 1,
            "backupCount": 14,
            "encoding": "utf-8",
            "formatter": "medium",
        },
    },
    "formatters": {
        "medium": {
            "format": "%(levelname)s [%(correlation_id)s] [%(celery_parent_id)s-%(celery_current_id)s] %(name)s - %(message)s"
        }
    },
    "loggers": {
        "django_guid": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "import_export": {"handlers": ["console"], "level": "INFO"},
        "django.request": {"handlers": ["console"], "level": "DEBUG", "propagate": True},
    },
}

DJANGO_GUID = {
    "INTEGRATIONS": [
        CeleryIntegration(use_django_logging=True, log_parent=True),
    ],
}

# ============================================================
# Admin interface / Crispy
# ============================================================
CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

# ============================================================
# Taggit
# ============================================================
TAGGIT_CASE_INSENSITIVE = True
TAGGIT_TAGS_FROM_STRING = "taggit_selectize.utils.parse_tags"
TAGGIT_STRING_FROM_TAGS = "taggit_selectize.utils.join_tags"

TAGGIT_SELECTIZE = {
    "MINIMUM_QUERY_LENGTH": 2,
    "RECOMMENDATION_LIMIT": 10,
    "CSS_FILENAMES": ("taggit_selectize/css/selectize.django.css",),
    "JS_FILENAMES": ("taggit_selectize/js/selectize.js",),
    "DIACRITICS": True,
    "CREATE": True,
    "PERSIST": True,
    "OPEN_ON_FOCUS": True,
    "HIDE_SELECTED": True,
    "CLOSE_AFTER_SELECT": False,
    "LOAD_THROTTLE": 300,
    "PRELOAD": False,
    "ADD_PRECEDENCE": False,
    "SELECT_ON_TAB": False,
    "REMOVE_BUTTON": False,
    "RESTORE_ON_BACKSPACE": False,
    "DRAG_DROP": False,
    "DELIMITER": ",",
}

# ============================================================
# Django-cleanup / Orphan files
# ============================================================
DJANGO_CLEANUP = {"EXCLUDE": ("*.tmp",)}
ORPHAN_FILES_CLEANUP = {
    "SCAN_DIRS": [],
    "IGNORE_DIRS": ["cache", "tmp"],
    "IGNORE_FILES": [".gitkeep", "default_man_avatar.jpg"],
    "MIN_AGE_HOURS": 24,
}

# ============================================================
# Jalali Date
# ============================================================
JALALI_DATE_DEFAULTS = {
    "LIST_DISPLAY_AUTO_CONVERT": True,
    "Strftime": {"date": "%y/%m/%d", "datetime": "%H:%M:%S _ %y/%m/%d"},
    "Static": {
        "js": ["admin/js/django_jalali.min.js"],
        "css": {"all": ["admin/css/django_jalali.min.css"]},
    },
}

# ============================================================
# Import/Export
# ============================================================
IMPORT_EXPORT_FORMATS = [CSV, XLSX]

# ============================================================
# Security headers (base — prod سخت‌گیرانه‌تر override می‌کند)
# ============================================================
SILENCED_SYSTEM_CHECKS = ["security.W019"]
USE_X_FORWARDED_HOST = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_PRELOAD = True
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_BROWSER_XSS_FILTER در Django 5.0 حذف شد — نگه نمی‌داریم

# ============================================================
# Email base
# ============================================================
MAIL_FROM = "skeleton <info@skeleton.ir>"
DEFAULT_FROM_EMAIL = "info@skeleton.ir"
MAIL_FROM_ADDRESS = "info@skeleton.ir"

# ============================================================
# Third-party base config
# ============================================================
SELECT2_CACHE_BACKEND = "select2"
GUNICORN_MAX_REQUESTS = 2000
SILKY_PYTHON_PROFILER = True       # ← اگر django-silk نداری، حذف کن
ATOMIC_REQUESTS = True
MAINTENANCE_MODE = config("MAINTENANCE_MODE", cast=bool, default=False)

MESSAGE_TAGS = {
    messages.DEBUG: "debug",
    messages.INFO: "info",
    messages.SUCCESS: "alert-success",
    messages.WARNING: "warning",
    messages.ERROR: "danger",
}

# ============================================================
# Iranian cities
# ============================================================
IRANIAN_CITIES_ADMIN_ADD_READONLY_ENABLED = False
IRANIAN_CITIES_ADMIN_DELETE_READONLY_ENABLED = False
IRANIAN_CITIES_ADMIN_CHANGE_READONLY_ENABLED = True
IRANIAN_CITIES_ADMIN_INLINE_ENABLED = False

# ============================================================
# CKEditor 5
# ============================================================
customColorPalette = [
    {"color": "hsl(4, 90%, 58%)", "label": "Red"},
    {"color": "hsl(340, 82%, 52%)", "label": "Pink"},
    {"color": "hsl(291, 64%, 42%)", "label": "Purple"},
    {"color": "hsl(262, 52%, 47%)", "label": "Deep Purple"},
    {"color": "hsl(231, 48%, 48%)", "label": "Indigo"},
    {"color": "hsl(207, 90%, 54%)", "label": "Blue"},
]

CKEDITOR_5_CONFIGS = {
    "default": {
        "language": "fa",
        "toolbar": {
            "items": [
                "heading", "|", "bold", "italic", "link", "underline",
                "strikethrough", "subscript", "superscript", "highlight",
                "fontSize", "fontColor", "fontBackgroundColor", "removeFormat",
                "insertTable", "|", "outdent", "indent", "|", "bulletedList",
                "numberedList", "blockQuote", "todoList", "insertImage", "mediaEmbed",
            ],
            "shouldNotGroupWhenFull": "true",
        },
    },
    "extends": {
        "language": "fa",
        "blockToolbar": [
            "heading1", "heading2", "heading3", "paragraph", "|",
            "bulletedList", "numberedList", "|", "blockQuote",
        ],
        "toolbar": {
            "items": [
                "heading", "|", "outdent", "indent", "|", "bold", "italic",
                "link", "underline", "strikethrough", "code", "subscript",
                "superscript", "highlight", "|", "insertImage", "bulletedList",
                "numberedList", "todoList", "|", "blockQuote", "imageUpload",
                "|", "fontSize", "fontFamily", "fontColor", "fontBackgroundColor",
                "mediaEmbed", "removeFormat", "insertTable",
            ],
            "shouldNotGroupWhenFull": "true",
        },
        "image": {
            "toolbar": [
                "imageTextAlternative", "|", "imageStyle:alignLeft",
                "imageStyle:alignRight", "imageStyle:alignCenter", "imageStyle:side", "|",
            ],
            "styles": ["full", "side", "alignLeft", "alignRight", "alignCenter"],
        },
        "table": {
            "contentToolbar": [
                "tableColumn", "tableRow", "mergeTableCells",
                "tableProperties", "tableCellProperties",
            ],
            "tableProperties": {
                "borderColors": customColorPalette,
                "backgroundColors": customColorPalette,
            },
            "tableCellProperties": {
                "borderColors": customColorPalette,
                "backgroundColors": customColorPalette,
            },
        },
        "heading": {
            "options": [
                {"model": "paragraph", "title": "Paragraph", "class": "ck-heading_paragraph"},
                {"model": "heading1", "view": "h1", "title": "Heading 1", "class": "ck-heading_heading1"},
                {"model": "heading2", "view": "h2", "title": "Heading 2", "class": "ck-heading_heading2"},
                {"model": "heading3", "view": "h3", "title": "Heading 3", "class": "ck-heading_heading3"},
            ]
        },
    },
    "list": {"properties": {"styles": "true", "startIndex": "true", "reversed": "true"}},
}
CKEDITOR_5_FILE_UPLOAD_PERMISSION = "staff"

# ============================================================
# Payment gateway (AZ Iranian)
# ============================================================
AZ_IRANIAN_BANK_GATEWAYS = {
    "GATEWAYS": {
        "ZARINPAL": {
            "MERCHANT_CODE": config("ZARINPAL_MERCHANT_CODE", default=""),
            "SANDBOX": config("ZARINPAL_SANDBOX", default=True, cast=bool),
        },
    },
    "IS_SAMPLE_FORM_ENABLE": True,
    "DEFAULT": "ZARINPAL",
    "CURRENCY": "IRT",
    "TRACKING_CODE_QUERY_PARAM": "tc",
    "TRACKING_CODE_LENGTH": 16,
    "SETTING_VALUE_READER_CLASS": "azbankgateways.readers.DefaultReader",
    "IS_SAFE_GET_GATEWAY_PAYMENT": True,
}

# ============================================================
# SMS
# ============================================================
KAVENEGAR_API_KEY = config("KAVENEGAR_API_KEY", default="")
KAVENEGAR_SENDER = config("KAVENEGAR_SENDER", cast=int, default=1)
KAVENEGAR_OTP_TEMPLATE = config("KAVENEGAR_OTP_TEMPLATE", default="otp")

# ============================================================
# PWA
# ============================================================
PWA_APP_NAME = config("APP_NAME", default="skeleton")
PWA_APP_DESCRIPTION = config("APP_DESCRIPTION", default="skeleton Application")
PWA_APP_THEME_COLOR = "#6a1e55"
PWA_APP_BACKGROUND_COLOR = "#ffffff"
PWA_APP_DISPLAY = "standalone"
PWA_APP_SCOPE = "/"
PWA_APP_ORIENTATION = "any"
PWA_APP_START_URL = "/"
PWA_APP_STATUS_BAR_COLOR = "default"
PWA_APP_DEBUG_MODE = config("PWA_APP_DEBUG_MODE", cast=bool, default=True)
PWA_APP_SPLASH_SCREEN = [
    {
        "src": "/static/images/icons/splash-640x1136.png",
        "media": "(device-width: 320px) and (device-height: 568px) and (-webkit-device-pixel-ratio: 2)",
    }
]
PWA_APP_DIR = "rtl"
PWA_APP_LANG = "fa-IR"
PWA_APP_SHORTCUTS = [
    {"name": "Shortcut", "url": "/academy/courses", "description": "آکادمی"}
]
PWA_APP_SCREENSHOTS = [
    {"src": "/static/images/icons/splash-750x1334.png", "sizes": "750x1334", "type": "image/png"}
]

# ============================================================
# Matomo
# ============================================================
MATOMO_URL = config("MATOMO_URL", default="")
MATOMO_SITE_ID = config("MATOMO_SITE_ID", cast=int, default=1)

# ============================================================
# Social Auth (GitHub, GitLab, Google)
# ============================================================
GITHUB_CLIENT_ID = config("GITHUB_CLIENT_ID", "")
GITHUB_CLIENT_SECRET = config("GITHUB_CLIENT_SECRET", "")
GITHUB_REDIRECT_URI = config("GITHUB_REDIRECT_URI", "")

GITLAB_CLIENT_ID = config("GITLAB_CLIENT_ID", "")
GITLAB_CLIENT_SECRET = config("GITLAB_CLIENT_SECRET", "")
GITLAB_REDIRECT_URI = config("GITLAB_REDIRECT_URI", "")

GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = config("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = config("GOOGLE_REDIRECT_URI", "")

# ============================================================
# ARCaptcha
# ============================================================
ARCAPTCHA_SECRET_KEY = config("ARCAPTCHA_SECRET_KEY", "")
ARCAPTCHA_SITE_KEY = config("ARCAPTCHA_SITE_KEY", "")
ARCAPTCHA_VERIFY_URL = "https://api.arcaptcha.co/arcaptcha/api/verify"

# ============================================================
# Robots
# ============================================================
ROBOTS_USE_HOST = False
ROBOTS_USE_SITEMAP = False