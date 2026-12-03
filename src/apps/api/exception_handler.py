import logging
from datetime import datetime, timezone
from django.conf import settings
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    Throttled,
    ValidationError as DRFValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_handler

logger = logging.getLogger(__name__)


MESSAGES = {
    400: "داده‌های ورودی معتبر نیست.",
    401: "احراز هویت لازم است.",
    403: "شما اجازه دسترسی به این عملیات را ندارید.",
    404: "منبع مورد نظر یافت نشد.",
    405: "متد HTTP مجاز نیست.",
    429: "تعداد درخواست‌ها زیاد است. لطفاً بعداً تلاش کنید.",
    500: "خطای سرور پیش آمد، لطفاً بعداً تلاش کنید.",
}


def _clean_validation(detail) -> dict:
    if isinstance(detail, dict):
        result = {}
        for k, v in detail.items():
            if isinstance(v, list):
                result[str(k)] = [str(m) for m in v]
            elif isinstance(v, dict):
                result[str(k)] = _clean_validation(v)
            else:
                result[str(k)] = [str(v)]
        return result
    if isinstance(detail, list):
        return {"non_field_errors": [str(m) for m in detail]}
    return {"non_field_errors": [str(detail)]}


def _envelope(message: str, details, request) -> dict:
    try:
        from django_guid.context import guid

        correlation_id = guid.get()
    except Exception:
        correlation_id = None

        return {
            "success": False,
            "message": message,
            "details": details,
            "meta": {
                "correlation_id": correlation_id,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "path": request.path if request else None,
                "method": request.method if request else None,
            },
        }


def _log(request, status_code: int, exc) -> None:
    method = request.method if request else "-"
    path = request.path if request else "-"

    if status_code >= 500:
        logger.error(
            "Unhandled | %s %s | status=%s | %s",
            method,
            path,
            status_code,
            exc.__class__.__name__,
            exc_info=exc,
        )
    else:
        logger.warning(
            "Handled | %s %s | status=%s | %s",
            method,
            path,
            status_code,
            exc.__class__.__name__,
        )


def _report_to_sentry(exc) -> None:
    try:
        import sentry_sdk

        sentry_sdk.capture_exception(exc)
    except ImportError:
        pass


def _report_to_prometheus(exc, status_code) -> None:
    try:
        from apps.core.metrics import API_ERRORS

        API_ERRORS.labels(
            status=status_code,
            exception=exc.__class__.__name__,
        ).inc()
    except (ImportError, AttributeError):
        pass


def custom_exception_handler(exc, context):
    request = context.get("request")
    response = drf_handler(exc, context)

    if response is None:
        if isinstance(exc, Http404):
            response = Response(status=status.HTTP_404_NOT_FOUND)
        elif isinstance(exc, DjangoPermissionDenied):
            response = Response(status=status.HTTP_403_FORBIDDEN)
        else:
            _log(request, 500, exc)
            _report_to_sentry(exc)
            _report_to_prometheus(exc, 500)

            debug = getattr(settings, "DEBUG", False)
            return Response(
                _envelope(
                    message=str(exc) if debug else MESSAGES[500],
                    details={"exception": exc.__class__.__name__} if debug else None,
                    request=request,
                ),
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    status_code = response.status_code

    if isinstance(exc, DRFValidationError):
        message = "داده‌های ورودی معتبر نیست."
        details = _clean_validation(exc.detail)
    else:
        detail = getattr(exc, "detail", None)
        if detail and not isinstance(detail, (dict, list)):
            message = str(detail)
        else:
            message = MESSAGES.get(status_code, "خطایی رخ داد.")
        details = None

    response.data = _envelope(message, details, request)

    if isinstance(exc, Throttled) and getattr(exc, "wait", None):
        response["Retry-After"] = str(int(exc.wait))

    _log(request, status_code, exc)
    _report_to_prometheus(exc, status_code)

    return response
