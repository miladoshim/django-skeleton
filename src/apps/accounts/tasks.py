import logging
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.db.models import Q
from celery import shared_task
from apps.core.services.sms_service import Kavenegar
from .models import OtpRequest, User

logger = logging.getLogger(__name__)

@shared_task
def users_count():
    count = User.objects.count()
    return f"Count of Users: {count}"


@shared_task(bind=True, max_retries=3)
def send_welcome_message(receiver: str):
    new_user = User.objects.filter("username" == receiver)
    pass


@shared_task(bind=True, max_retries=3)
def send_login_message(receiver: str):
    user = User.objects.get(mobile=receiver)
    pass


@shared_task
def send_password_changed_message(receiver: str):
    pass


@shared_task
def delete_user_account(user: User):
    try:
        pass
    except Exception as e:
        pass


@shared_task(bind=True, max_retries=3)
def send_activation_email(email: str):
    pass

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=5,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    acks_late=True,
    ignore_result=True,
)
def send_otp_code(self, receiver: str, otp: str) -> bool:
    Kavenegar.send_otp(receptor=receiver, otp=otp)
    logger.info("OTP sent | receiver=%s | task_id=%s", receiver, self.request.id)



@shared_task
def cleanup_expired_otp():
    count = OtpRequest.delete_expired()
    if count:
        print(f"🧹 {count} OTP قدیمی پاکسازی شد")
        logger.info("Cleaned up %s expired OTPs", count)

    return count


@shared_task
def cleanup_inactive_users():
    now = timezone.now()

    with transaction.atomic():
        query = Q(is_active=False | Q(created_at__lt=now - timedelta(days=1)))

        deleted_count = User.objects.filter(query).delete()[0]

        if deleted_count:
            print(f"🧹 deleted inactive and not registered users.")

        return deleted_count
