import logging
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from apps.core.services.base_service import BaseService
from ..models import OtpPurpose, User, UserMeta, OtpRequest
from .otp_service import OtpService

logger = logging.getLogger(__name__)


class AccountService(BaseService):
    model = User

    @transaction.atomic
    def update_profile(self, user, *, cleaned_data: dict):
        first_name = cleaned_data.get("first_name", user.first_name)
        last_name = cleaned_data.get("last_name", user.last_name)
        email = (cleaned_data.get("email") or "").strip().lower()
        mobile = (cleaned_data.get("mobile") or "").strip()

        if email and email != user.email:
            if not user.can_edit_email:
                return False, "امکان تغییر ایمیل تأییدشده وجود ندارد."
            if User.objects.filter(email=email).exclude(pk=user.pk).exists():
                return False, "این ایمیل قبلاً ثبت شده است."

        if mobile and mobile != user.mobile:
            if not user.can_edit_mobile:
                return False, "امکان تغییر موبایل تأییدشده وجود ندارد."
            if User.objects.filter(mobile=mobile).exclude(pk=user.pk).exists():
                return False, "این موبایل قبلاً ثبت شده است."

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        if mobile:
            user.mobile = mobile
        user.save(update_fields=["first_name", "last_name", "email", "mobile"])

        profile = user.profile
        profile.bio = cleaned_data.get("bio", profile.bio) or ""
        profile.gender = cleaned_data.get("gender", profile.gender)
        profile.site = (cleaned_data.get("site") or "").strip()
        profile.instagram = (cleaned_data.get("instagram") or "").strip().lstrip("@")

        update_fields = ["bio", "gender", "site", "instagram"]
        avatar = cleaned_data.get("avatar")
        if avatar is not None:
            profile.avatar = avatar
            update_fields.append("avatar")
        profile.save(update_fields=update_fields)

        return True, "پروفایل با موفقیت بروزرسانی شد."


    def send_contact_otp(self, user, *, purpose: int):
        if purpose == OtpPurpose.VERIFY_EMAIL:
            if user.is_email_verified:
                return False, "ایمیل شما قبلاً تأیید شده است.", {}
            receiver = user.email
        elif purpose == OtpPurpose.VERIFY_MOBILE:
            if user.is_mobile_verified:
                return False, "موبایل شما قبلاً تأیید شده است.", {}
            receiver = user.mobile
        else:
            return False, "نوع تأیید نامعتبر است.", {}

        if not receiver:
            return False, "ابتدا ایمیل/موبایل را ذخیره کنید.", {}

        return OtpService().send(receiver=receiver, purpose=purpose)

    @transaction.atomic
    def verify_contact_otp(self, user, *, request_id: str, code: str, purpose: int,):

        if purpose == OtpPurpose.VERIFY_EMAIL:
            receiver = user.email
            field = "email_verified_at"
        elif purpose == OtpPurpose.VERIFY_MOBILE:
            receiver = user.mobile
            field = "mobile_verified_at"
        else:
            return False, "نوع تأیید نامعتبر است."

        if not receiver:
            return False, "مقصد یافت نشد."

        ok, msg = OtpService().verify_and_consume(
            receiver=receiver,
            request_id=request_id,
            code=code,
            purpose=purpose,
        )
        if not ok:
            return False, msg

        meta, _ = UserMeta.objects.get_or_create(user=user)
        setattr(meta, field, timezone.now())
        meta.save(update_fields=[field])

        return True, "تأیید شد."


    @transaction.atomic
    def change_password(
        self,
        user,
        *,
        old_password: str,
        new_password: str,
        confirmation: str,
        request=None,
    ):
        if not user.check_password(old_password):
            return False, "رمز عبور فعلی درست نیست."

        if new_password != confirmation:
            return False, "رمز عبورها یکسان نیستند."

        try:
            validate_password(new_password, user=user)
        except ValidationError as e:
            return False, " ".join(e.messages)

        user.set_password(new_password)
        user.save(update_fields=["password"])

        meta, _ = UserMeta.objects.get_or_create(user=user)
        meta.password_changed_at = timezone.now()
        meta.save(update_fields=["password_changed_at"])

        if request:
            update_session_auth_hash(request, user)

        logger.info("Password changed | user_id=%s", user.id)
        return True, "رمز عبور شما تغییر کرد."