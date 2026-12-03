from django.db import models
from django.contrib.auth import get_user_model
from apps.core.models import BaseModel
from django.contrib.auth.models import User

User = get_user_model()


class NotificationType(models.IntegerChoices):
    SMS = 1, "پیامک"
    PUSH = 2, "اعلان پلتفرم"
    EMAIL = 3, "ایمیل"

class NotificationSentStatus(models.IntegerChoices):
    PENDING = 1, "در حال انتظار"
    SENT = 2, "ارسال شده"
    FAILED = 3, "خطا"
    RETRYING = 4, "در حال تلاش مجدد"



class Message(BaseModel):
    """مدل اصلی برای ذخیره درخواست‌ها"""

    recipient_phone = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )
    recipient_token = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )
    message_body = models.TextField()
    type = models.PositiveSmallIntegerField(
        choices=NotificationType.choices,
        default=NotificationType.PUSH.value,
    )
    attempt = models.PositiveIntegerField(default=0)
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"]),
        ]

        def __str__(self):
            return f"{self.type} - {self.recipient_phone or self.recipient_token}"


class Notification(BaseModel):
    class Meta:
        abstract = True


class PrivateNotification(Notification):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="کاربر",
    )
    message = models.TextField(
        verbose_name="پیام",
        max_length=255,
    )
    is_read = models.BooleanField(
        default=False,
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    status = models.PositiveSmallIntegerField(
        choices=NotificationSentStatus.choices,
        default=NotificationSentStatus.PENDING.value,
    )

    def __str__(self):
        return self.message


class PublicNotification(Notification):
    pass
