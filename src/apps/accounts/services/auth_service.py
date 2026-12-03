import logging
from django.db import transaction
from django.core.cache import cache
from django.contrib.auth import login as django_login
from django.contrib.auth import authenticate
from django.utils import timezone
from apps.core.services.base_service import BaseService
from ..models import User, OtpPurpose, UserMeta
from .otp_service import OtpService
from utils.helpers import get_client_ip, get_user_agent

logger = logging.getLogger(__name__)


class AuthService(BaseService):
    model = User

    RATE_LIMIT_MAX = 5
    RATE_LIMIT_TTL = 3600

    def login(self, request, mobile: str, password: str):
        user = authenticate(request, username=mobile, password=password)

        if user is None:
            if User.objects.filter(mobile=mobile).exists():
                logger.warning("Login failed (wrong password) | mobile=%s", mobile)
                return False, "شماره موبایل یا رمز عبور اشتباه است.", None
            logger.warning("Login failed (not found) | mobile=%s", mobile)
            return False, "شماره موبایل یا رمز عبور اشتباه است.", None

        if not user.is_active:
            return False, "حساب شما فعال نیست. لطفاً ثبت‌نام را تکمیل کنید.", None

        if user.is_banned:
            return False, "حساب شما مسدود شده است.", None

        if request is not None:
            django_login(request, user)

        # self._record_login(user, request)
        logger.info("Login success | mobile=%s", mobile)
        return True, "ورود موفق.", user

    def _record_login(self, user, request) -> None:
        meta, _ = UserMeta.objects.get_or_create(user=user)
        meta.last_login_at = timezone.now()
        meta.last_login_ip = get_client_ip(request)
        meta.last_login_agent = get_user_agent(request)
        meta.save(update_fields=["last_login_at", "last_login_ip", "last_login_agent"])

    def logout(self, request, user) -> None:
        if user is None or not user.is_authenticated:
            return
        meta, _ = UserMeta.objects.get_or_create(user=user)
        meta.last_logout_at = timezone.now()
        meta.save(update_fields=["last_logout_at"])

    def initiate_registration(self, request, mobile: str, ip_address: str | None = None):
        if User.objects.filter(mobile=mobile, is_active=True).exists():
            return False, "این شماره قبلاً ثبت‌نام کرده است. لطفاً وارد شوید.", {}

        if self._is_rate_limited(mobile, purpose="register"):
            return False, "تعداد درخواست‌ها زیاد است. لطفاً بعداً تلاش کنید.", {}

        User.objects.get_or_create(mobile=mobile, defaults={"is_active": False})

        return OtpService().send(
            receiver=mobile,
            purpose=OtpPurpose.REGISTER,
            ip_address=ip_address,
        )

    def verify_registration(
        self,
        mobile: str,
        request_id: str,
        code: str,
    ):
        return OtpService().check(
            receiver=mobile,
            request_id=request_id,
            code=code,
            purpose=OtpPurpose.REGISTER,
        )

    @transaction.atomic
    def complete_registration(
        self,
        mobile: str,
        request_id: str,
        code: str,
        first_name: str,
        last_name: str,
        password: str,
    ):
        ok, msg = OtpService().verify_and_consume(
            receiver=mobile,
            request_id=request_id,
            code=code,
            purpose=OtpPurpose.REGISTER,
        )
        if not ok:
            return False, msg, None

        user = User.objects.filter(mobile=mobile, is_active=False).first()
        if not user:
            return False, "این شماره در فرآیند ثبت‌نام نیست.", None

        user.first_name = first_name
        user.last_name = last_name
        user.set_password(password)
        user.is_active = True
        user.save(update_fields=["first_name", "last_name", "password", "is_active"])

        meta, _ = UserMeta.objects.get_or_create(user=user)
        meta.mobile_verified_at = timezone.now()
        meta.save(update_fields=["mobile_verified_at"])

        logger.info("Registration completed | mobile=%s", mobile)
        return True, "ثبت‌نام با موفقیت انجام شد.", user

    def initiate_password_reset(self, mobile: str, ip_address: str | None = None):

        if not User.objects.filter(mobile=mobile, is_active=True).exists():
            return False, "شماره موبایل صحیح نیست.", {}

        if self._is_rate_limited(mobile, purpose="reset"):
            return False, "تعداد درخواست‌ها زیاد است.", {}

        return OtpService().send(
            receiver=mobile,
            purpose=OtpPurpose.RESET_PASSWORD,
            ip_address=ip_address,
        )

    @transaction.atomic
    def reset_password(
        self,
        mobile: str,
        request_id: str,
        code: str,
        new_password: str,
    ):

        ok, msg = OtpService().verify_and_consume(
            receiver=mobile,
            request_id=request_id,
            code=code,
            purpose=OtpPurpose.RESET_PASSWORD,
        )
        if not ok:
            return False, msg, None

        user = User.objects.filter(mobile=mobile, is_active=True).first()
        if not user:
            return False, "کاربری با این شماره یافت نشد.", None

        user.set_password(new_password)
        user.save(update_fields=["password"])

        meta, _ = UserMeta.objects.get_or_create(user=user)
        meta.password_changed_at = timezone.now()
        meta.save(update_fields=["password_changed_at"])

        logger.info("Password reset success | mobile=%s", mobile)
        return True, "رمز عبور شما با موفقیت تغییر کرد.", user

    def _is_rate_limited(self, mobile: str, purpose: str = "otp") -> bool:
        key = f"otp:rate:{purpose}:{mobile}"
        try:
            cache.add(key, 0, self.RATE_LIMIT_TTL)
            count = cache.incr(key)
        except ValueError:
            cache.set(key, 1, self.RATE_LIMIT_TTL)
            count = 1
        except Exception:
            logger.exception("Rate limit check failed | mobile=%s", mobile)
            return True
        return count > self.RATE_LIMIT_MAX







