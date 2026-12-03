from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from jalali_date import date2jalali
from persiantools.jdatetime import JalaliDate
from apps.core.managers import CommentManager
from utils.helpers import generate_unique_uuid

User = settings.AUTH_USER_MODEL

class TimeStampedModel(models.Model):
    class Meta:
        abstract = True

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاریخ بروزرسانی",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت",
        db_index=True,
    )
class BaseModel(TimeStampedModel):
    class Meta:
        abstract = True
        ordering = ["-created_at"]

    uuid = models.UUIDField(
        default=generate_unique_uuid,
        editable=False,
        db_index=True,
        unique=True,
    )

class Comment(BaseModel):
    user = models.ForeignKey(
        User,
        related_name="comments",
        on_delete=models.CASCADE,
        verbose_name="کاربر",
    )
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        related_name="children",
        null=True,
        blank=True,
    )
    comment = models.TextField(
        verbose_name="نظر",
        max_length=1024,
    )
    is_approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    objects = CommentManager()

    class Meta:
        verbose_name = "نظر"
        verbose_name_plural = "نظرات"

    def __str__(self) -> str:
        if not self.parent:
            return f"{self.comment[:20]}"
        else:
            return f"[RE] ({self.parent.comment[:10]}) : {self.comment[:15]}"

    @property
    def is_parent(self):
        return self.parent is None


class Like(BaseModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="likes",
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        unique_together = ["user", "content_type", "object_id"]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username} ❤️ {self.content_object}"

