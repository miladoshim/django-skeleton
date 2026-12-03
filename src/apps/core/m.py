from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from auditlog.registry import auditlog
from utils.helpers import generate_unique_uuid
from .managers import CommentManager
from .constants import MediaType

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

    uuid = models.UUIDField(
        default=generate_unique_uuid,
        editable=False,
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


class Commentable(models.Model):
    comments = GenericRelation(Comment)

    class Meta:
        abstract = True


class FaqModel(BaseModel):
    question = models.CharField(
        max_length=1024,
        verbose_name="سوال",
    )

    answer = models.CharField(
        max_length=1024,
        verbose_name="پاسخ",
    )

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
    )
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        verbose_name = "سوال متداول"
        verbose_name_plural = "سوال متداول ها"

    def __str__(self) -> str:
        return self.question


class Faqable(models.Model):
    faqs = GenericRelation(FaqModel)

    class Meta:
        abstract = True


class Testimonial(BaseModel):
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="testimonials",
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")
    name = models.CharField("نام", max_length=100)
    media_type = models.PositiveSmallIntegerField(
        choices=MediaType.choices,
        db_index=True,
        verbose_name="نوع رسانه",
    )
    media_file = models.FileField(
        "فایل",
        upload_to="testimonials/%Y/%m/",
        null=True,
        blank=True,
    )
    media_url = models.URLField(
        "لینک",
        blank=True,
        help_text="لینک آپارات/یوتیوب (اگر فایل نداری)",
    )
    is_approved = models.BooleanField("تایید", default=True, db_index=True)
    order = models.PositiveSmallIntegerField("ترتیب", default=0)

    class Meta:
        verbose_name = "رضایت هنرجو"
        verbose_name_plural = "رضایت‌های هنرجو"
        ordering = ("order", "-created_at")
        indexes = [
            models.Index(fields=["content_type", "object_id", "is_approved"]),
            models.Index(fields=["media_type", "is_approved"]),
        ]

    def __str__(self):
        return self.name

    @property
    def src(self):
        if self.media_file and hasattr(self.media_file, "url"):
            try:
                return self.media_file.url
            except ValueError:
                pass
        return self.media_url or ""


class BannerSection(models.IntegerChoices):
    MAIN_HOME = 1, "بنر اصلی صفحه اصلی"
    SUB_SLIDER_HOME = 2, "بنر اسلایدر فرعی صفحه اصلی"
    SHOP_SLIDER = 3, "بنر اسلایدر صفحه فروشگاه"


class Banner(BaseModel):

    title = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="عنوان بنر",
        help_text="عنوان بنر برای سئو",
    )
    slug = models.SlugField(
        verbose_name="نامک",
        unique=True,
        allow_unicode=True,
        blank=True,
    )
    image = models.ImageField(
        upload_to="banners/",
        verbose_name="تصویر بنر",
        help_text="تصویر بنر برای نمایش",
    )
    link = models.URLField(
        verbose_name="لینک بنر",
        help_text="لینک مرتبط با بنر",
    )
    section = models.PositiveSmallIntegerField(
        verbose_name="بخش",
        help_text="مکان نمایش بنر در سایت",
        choices=BannerSection.choices,
        default=BannerSection.MAIN_HOME,
    )

    def __str__(self):
        return "%s" % self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "بنر"
        verbose_name_plural = "بنر ها"

    class Media:
        js = ("admin/js/upload_progress.js",)
        css = {"all": ("admin/css/upload_progress.css",)}


class TopBarTimerMessage(BaseModel):
    message = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="متن پیام",
    )
    link_text = models.CharField(
        max_length=50,
        verbose_name="متن لینک",
        help_text="برای مثال: کلیک کنید",
        null=True,
        blank=True,
    )
    link = models.URLField(
        verbose_name="لینک مرتبط",
        null=True,
        blank=True,
    )

    def __str__(self):
        return "%s" % self.message

    class Meta:
        verbose_name = "پیام زمان دار هدر سایت"
        verbose_name_plural = "پیام زمان دار هدر سایت ها"


class QRCode(BaseModel):

    class Meta:
        verbose_name = "QRCode"
        verbose_name_plural = "QRCodeها"
        constraints = [
            models.UniqueConstraint(
                fields=["content_type", "object_id"],
                name="unique_qrcode_per_object",
            ),
        ]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
        ]

    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name="نوع محتوا",
    )
    object_id = models.PositiveIntegerField("آی‌دی محتوا")
    content_object = GenericForeignKey("content_type", "object_id")
    image = models.ImageField(
        "تصویر QR",
        upload_to="qrcodes/%Y/%m/",
    )
    url = models.URLField("لینک", max_length=500)
    size = models.PositiveSmallIntegerField(
        "سایز",
        default=10,
        help_text="box_size در کتابخانه qrcode",
    )

    def __str__(self) -> str:
        return f"QR - {self.content_type.model}#{self.object_id}"

    @property
    def filename(self) -> str:
        obj = self.content_object
        model_name = self.content_type.model
        obj_name = self._object_slug(obj)
        return f"{model_name}_{obj_name}_qrcode_{self.size}.png"

    @staticmethod
    def _object_slug(obj) -> str:

        if obj is None:
            return "unknown"

        if hasattr(obj, "slug") and obj.slug:
            return obj.slug

        for attr in ("title", "name", "get_full_name"):
            value = getattr(obj, attr, None)
            if callable(value):
                value = value()
            if value:
                return slugify(str(value), allow_unicode=True)
        return f"id-{obj.pk}"


class QRCodeable(models.Model):
    class Meta:
        abstract = True

    qr_codes = GenericRelation(QRCode)

    def get_qr_url(self) -> str:
        path = self.get_absolute_url()
        site_url = getattr(settings, "SITE_URL", "").rstrip("/")
        return f"{site_url}{path}" if site_url else path

    @property
    def qr(self):
        return self.qr_codes.first()

    def get_or_create_qr(self) -> QRCode:
        from .services.qrcode_service import QRCodeService

        return QRCodeService().get_or_create_for(self)


auditlog.register(Comment, serialize_data=True)