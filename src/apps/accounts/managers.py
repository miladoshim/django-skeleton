from typing import Any
from django.contrib.auth.models import UserManager as BaseUserManager
from django.utils import timezone
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import models, transaction


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("ایمیل باید وارد شود")

        email = self.normalize_email(email)

        mobile = extra_fields.pop('mobile', None)

        user = self.model(email=email, **extra_fields)

        if mobile:
            user.mobile = self._clean_mobile(mobile)

        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self._create_user(email, password, **extra_fields)


    def create_user_with_mobile(self, mobile, password=None, **extra_fields):
        if self.filter(mobile=mobile).exists():
            raise ValueError("این شماره موبایل قبلاً ثبت شده است")

        temp_email = f"{mobile.replace('+', '')}@temp.com"

        extra_fields['mobile'] = mobile
        extra_fields['is_mobile_verified'] = True

        return self.create_user(temp_email, password, **extra_fields)

    def create_user_with_email_or_mobile(self, identifier, password=None, **extra_fields):
        """ثبت‌نام خودکار - ایمیل یا موبایل"""
        if '@' in identifier:
            return self.create_user(identifier, password, **extra_fields)
        else:
            return self.create_user_with_mobile(identifier, password, **extra_fields)

    def get_by_identifier(self, identifier):
        """جستجوی کاربر با ایمیل یا موبایل"""
        if '@' in identifier:
            return self.get(email__iexact=identifier)
        else:
            mobile = self._clean_mobile(identifier)
            return self.get(mobile=mobile)

    def get_or_create_by_identifier(self, identifier, defaults=None):
        """دریافت یا ایجاد کاربر با ایمیل یا موبایل"""
        if '@' in identifier:
            return self.get_or_create(email__iexact=identifier, defaults=defaults or {})
        else:
            mobile = self._clean_mobile(identifier)
            return self.get_or_create(mobile=mobile, defaults=defaults or {})

    def authenticate_by_identifier(self, identifier, password):
        """احراز هویت با ایمیل یا موبایل"""
        from django.contrib.auth import authenticate

        try:
            user = self.get_by_identifier(identifier)
            if user.check_password(password):
                return user
        except self.model.DoesNotExist:
            pass

        return None


    def _validate_email(self, email):
        try:
            validate_email(email)
            return True
        except ValidationError:
            return False


    def active_users(self):
        """کاربران فعال"""
        return self.filter(is_active=True)

    def verified_users(self):
        """کاربران با ایمیل تایید شده"""
        return self.filter(is_email_verified=True)

    def mobile_users(self):
        """کاربران با موبایل"""
        return self.exclude(mobile__isnull=True).exclude(mobile='')

    def email_users(self):
        """کاربران با ایمیل"""
        return self.exclude(email__isnull=True).exclude(email='')


class UserManager(BaseUserManager):

    use_in_migrations = True

    def _create_user(self, mobile, password, **extra_fields):
        if not mobile:
            raise ValueError("The mobile must be set")

        user = self.model(mobile=mobile, **extra_fields)
        user.set_password(str(password))
        user.save(using=self._db)

        return user

    def create_user(
        self, mobile: str, password: str | None = ..., **extra_fields: Any
    ) -> Any:
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(mobile, password, **extra_fields)

    def create_superuser(
        self, mobile: str, password: str | None = ..., **extra_fields: Any
    ) -> Any:
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(mobile, password, **extra_fields)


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