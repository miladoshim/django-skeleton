import uuid
import secrets
import string
from typing import Any
from django.core.exceptions import ValidationError
from django.contrib.auth.models import UserManager as BaseUserManager
from django.db import models, transaction
from django.utils import timezone
from .constants import OTPVerifyResult


class UserManager(BaseUserManager):
    @transaction.atomic
    def _create_user(
        self,
        mobile: str,
        password: str | None = None,
        **extra_fields,
    ):
        if not mobile:
            raise ValueError("The mobile must be set")

        if not extra_fields.get("username"):
            extra_fields["username"] = self._generate_username()

            user = self.model(mobile=mobile, **extra_fields)

            if password:
                user.set_password(password)
            else:
                user.set_unusable_password()

                user.save(using=self._db)
                return user

def create_user(
    self,
    mobile: str,
    password: str | None = None,
    **extra_fields: Any,
) -> Any:
    extra_fields.setdefault("is_active", True)
    extra_fields.setdefault("is_staff", False)
    extra_fields.setdefault("is_superuser", False)
    return self._create_user(mobile, password, **extra_fields)

def create_superuser(
    self,
    mobile: str,
    password: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    **extra_fields: Any,
) -> Any:
    extra_fields.setdefault("is_staff", True)
    extra_fields.setdefault("is_superuser", True)
    extra_fields.setdefault("is_active", True)

    if extra_fields.get("is_staff") is not True:
        raise ValueError("Superuser must have is_staff=True.")
    if extra_fields.get("is_superuser") is not True:
        raise ValueError("Superuser must have is_superuser=True.")

    if first_name:
        extra_fields["first_name"] = first_name
        if last_name:
            extra_fields["last_name"] = last_name

            user = self._create_user(mobile, password, **extra_fields)
            user.meta.mobile_verified_at = timezone.now()
            user.meta.save(update_fields=["mobile_verified_at"])

            return user

@staticmethod
def _generate_username(prefix: str = "COND") -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(10):
        random_part = "".join(secrets.choice(alphabet) for _ in range(6))
        username = f"{prefix}-{random_part}"
        if not UserManager._username_exists(username):
            return username
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"

@staticmethod
def _username_exists(username: str) -> bool:
from .models import User

return User.objects.filter(username=username).exists()


class OtpRequestQuerySet(models.QuerySet):
    def active(self):
        return self.filter(expired_at__gt=timezone.now(), used_at__isnull=True)

    def expired(self):
        return self.filter(expired_at__lt=timezone.now())

    def for_receiver(self, receiver: str, purpose: int | None = None):
        qs = self.filter(receiver=receiver)
        if purpose is not None:
            qs = qs.filter(purpose=purpose)
            return qs


class OTPManager(models.Manager):
    MAX_ATTEMPTS = 5
    MAX_REQUESTS_PER_MINUTE = 2
    MAX_REQUESTS_PER_HOUR = 10
    OTP_LIFETIME_SECONDS = 120

    def get_queryset(self) -> OtpRequestQuerySet:
        return OtpRequestQuerySet(self.model, using=self._db)

def generate_otp(
    self,
    receiver: str,
    purpose: int,
    channel: int = 1,
    ip_address: str | None = None,
):
    self._check_rate_limit(receiver, ip_address)

    self.get_queryset().for_receiver(receiver, purpose).active().update(
        expired_at=timezone.now()
    )

    code = f"{secrets.randbelow(900000) + 100000}"

    return self.create(
        channel=channel,
        receiver=receiver,
        purpose=purpose,
        code=code,
        expired_at=timezone.now()
        + timezone.timedelta(seconds=self.OTP_LIFETIME_SECONDS),
        ip_address=ip_address,
    )

@transaction.atomic
def verify_otp(
    self,
    receiver: str,
    request_id: str,
    code: str,
    purpose: int,
) -> int:
    otp = (
        self.get_queryset()
        .select_for_update()
        .filter(
            receiver=receiver,
            request_id=request_id,
            purpose=purpose,
        )
        .first()
    )

    if not otp:
        return OTPVerifyResult.NOT_FOUND
    if otp.is_used:
        return OTPVerifyResult.USED
    if otp.is_expired:
        return OTPVerifyResult.EXPIRED
    if otp.attempts >= self.MAX_ATTEMPTS:
        otp.expired_at = timezone.now()
        otp.save(update_fields=["expired_at"])
        return OTPVerifyResult.MAX_ATTEMPTS

    if not secrets.compare_digest(otp.code, str(code)):
        otp.attempts += 1
        otp.save(update_fields=["attempts"])
        return OTPVerifyResult.WRONG_CODE

    otp.used_at = timezone.now()
    otp.save(update_fields=["used_at"])
    return OTPVerifyResult.OK

def _check_rate_limit(self, receiver: str, ip_address: str | None = None) -> None:
    now = timezone.now()
    one_minute_ago = now - timezone.timedelta(minutes=1)
    one_hour_ago = now - timezone.timedelta(hours=1)

    if (
        self.filter(receiver=receiver, created_at__gte=one_minute_ago).count()
        >= self.MAX_REQUESTS_PER_MINUTE
    ):
        raise ValidationError("تعداد درخواست‌ها زیاد است. کمی صبر کنید.")

    if (
        self.filter(receiver=receiver, created_at__gte=one_hour_ago).count()
        >= self.MAX_REQUESTS_PER_HOUR
    ):
        raise ValidationError("تعداد درخواست‌ها در ساعت گذشته زیاد است.")

    if (
        ip_address
        and self.filter(
            ip_address=ip_address, created_at__gte=one_minute_ago
        ).count()
        >= self.MAX_REQUESTS_PER_MINUTE * 3
    ):
        raise ValidationError("تعداد درخواست‌های غیرمجاز از این IP.")

def can_generate(self, receiver: str, purpose: int) -> bool:
    return not self.get_queryset().for_receiver(receiver, purpose).active().exists()

def delete_expired(self) -> int:
    count, _ = self.get_queryset().expired().delete()
    return count