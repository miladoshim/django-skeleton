from rest_framework import status
from rest_framework.exceptions import APIException


class BusinessError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "خطای کسب‌وکار"
    default_code = "business_error"


class InsufficientBalance(BusinessError):
    default_detail = "موجودی کیف پول کافی نیست"
    default_code = "insufficient_balance"


class AlreadyEnrolled(BusinessError):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "شما قبلاً ثبت‌نام کرده‌اید"
    default_code = "already_enrolled"