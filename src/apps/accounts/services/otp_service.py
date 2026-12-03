import secrets
import logging
from django.conf import settings
from django.utils import timezone
from django.core.mail import send_mail
from django.urls import reverse
from django.core.exceptions import ValidationError
from apps.core.services.base_service import BaseService
from ..models import OtpRequest
from ..tasks import send_otp_code
from ..constants import OTPVerifyResult, OtpChannel

logger = logging.getLogger(__name__)


class OtpService(BaseService):
    model = OtpRequest

    _RESULT_TO_MSG = {
        OTPVerifyResult.NOT_FOUND: "کد تأیید یافت نشد.",
        OTPVerifyResult.EXPIRED: "کد تأیید منقضی شده است.",
        OTPVerifyResult.USED: "این کد قبلاً استفاده شده است.",
        OTPVerifyResult.MAX_ATTEMPTS: "تعداد تلاش‌ها بیش از حد مجاز. کد جدید بگیرید.",
        OTPVerifyResult.WRONG_CODE: "کد تأیید اشتباه است.",
    }


    def send(
        self,
        *,
        receiver: str,
        purpose: int,
        channel: int | None = None,
        context: dict | None = None,
        ip_address: str | None = None,
    ) -> dict:
        channel = channel or (OtpChannel.EMAIL if "@" in receiver else OtpChannel.PHONE)

        try:
            otp = OtpRequest.objects.generate_otp(
                receiver=receiver,
                purpose=purpose,
                channel=channel,
                ip_address=ip_address,
            )
        except ValidationError as e:
            return False, " ".join(e.messages), {}
        except Exception:
            logger.exception("OTP generation failed | receiver=%s", receiver)
            return False, "خطا در ارسال کد. لطفاً بعداً تلاش کنید.", {}

        try:
            if channel == OtpChannel.EMAIL:
                self._send_email(otp, context or {})
            else:
                self._send_sms(otp)
        except Exception:
            logger.exception("OTP dispatch failed | receiver=%s", receiver)
            otp.delete()
            return False, "خطا در ارسال کد.", {}

        data = {
            "request_id": str(otp.request_id),
            "receiver": receiver,
            "purpose": purpose,
            "channel": channel,
        }
        if settings.DEBUG:
            data["code"] = otp.code

        return True, "کد تأیید ارسال شد.", data


    def verify_and_consume(
        self,
        *,
        receiver: str,
        request_id: str,
        code: str,
        purpose: int,
    ):
        result = OtpRequest.objects.verify_otp(
            receiver=receiver,
            request_id=request_id,
            code=code,
            purpose=purpose,
        )
        if result == OTPVerifyResult.OK:
            return True, "تأیید شد."

        return False, self._RESULT_TO_MSG.get(result, "کد تأیید نامعتبر است.")


    def check(
        self,
        *,
        receiver: str,
        request_id: str,
        code: str,
        purpose: int,
    ) -> tuple[bool, str]:

        otp = (
            self.model.objects.filter(
                receiver=receiver,
                request_id=request_id,
                purpose=purpose,
                used_at__isnull=True,
            )
            .order_by("-created_at")
            .first()
        )

        if not otp:
            return False, "کد تأیید یافت نشد."
        if otp.is_expired:
            return False, "کد تأیید منقضی شده است."
        if otp.attempts >= self.model.objects.MAX_ATTEMPTS:
            otp.expired_at = timezone.now()
            otp.save(update_fields=["expired_at"])
            return False, "تعداد تلاش‌ها بیش از حد مجاز. کد جدید بگیرید."
        if not secrets.compare_digest(otp.code, str(code)):
            otp.attempts += 1
            otp.save(update_fields=["attempts"])
            return False, "کد تأیید اشتباه است."

        return True, "کد تأیید صحیح است."


    def invalidate(
        self,
        *,
        receiver: str,
        purpose: int | None = None,
    ) -> int:
        qs = self.list(receiver=receiver)
        if purpose is not None:
            qs = qs.filter(purpose=purpose)
        return qs.active().update(expired_at=timezone.now())


    def cleanup_expired(self) -> int:
        return OtpRequest.delete_expired()


    def _send_sms(self, otp: OtpRequest) -> None:
        send_otp_code.apply_async(
            kwargs={"receiver": otp.receiver, "otp": otp.code},
            task_id=f"otp-sms-{otp.request_id}",
        )


    def _send_email(self, otp: OtpRequest, context: dict) -> None:
        magic_url = ""
        if context.get("include_magic_link"):
            try:
                path = reverse(
                    "apps.accounts:verify_magic_link",
                    kwargs={"token": str(otp.request_id)},
                )
                magic_url = f"{settings.SITE_URL}{path}"
            except Exception:
                logger.warning("Failed to build magic link | otp=%s", otp.id)

        message = context.get("message") or self._default_email_message(
            otp, magic_url
        )

        send_mail(
            subject=context.get("subject", "کد تأیید"),
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[otp.receiver],
            fail_silently=False,
        )


    @staticmethod
    def _default_email_message(otp: OtpRequest, magic_url: str = "") -> str:
        parts = [f"کد تأیید شما: {otp.code}", "", "این کد تا ۲ دقیقه اعتبار دارد."]
        if magic_url:
            parts.extend(["", "یا روی این لینک کلیک کنید:", magic_url])
        return "\n".join(parts)
