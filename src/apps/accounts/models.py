from django.db import models
from django.urls import reverse
from django.templatetags.static import static
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.sessions.models import Session
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from apps.core.models import BaseModel
from .constants import GenderChoices, OtpChannel, OtpPurpose
from utils.helpers import generate_unique_uuid
from .managers import OTPManager, UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model that have extra fields
    """

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربر ها"
        swappable = "AUTH_USER_MODEL"

    uuid = models.UUIDField(
        default=generate_unique_uuid,
        editable=False,
        unique=True,
    )
    username = models.CharField(
        "نام کاربری",
        blank=True,
        null=True,
        editable=False,
        unique=True,
        max_length=35,
    )
    email = models.EmailField(
        verbose_name="ایمیل",
        blank=True,
        null=True,
        unique=True,
    )
    mobile = models.CharField(
        "موبایل",
        unique=True,
        blank=True,
        null=True,
        max_length=11,
    )
    first_name = models.CharField(
        "نام",
        max_length=150,
        blank=True,
        default="",
    )
    last_name = models.CharField(
        "نام خانوادگی",
        max_length=150,
        blank=True,
        default="",
    )
    password = models.CharField(
        "رمز عبور",
        max_length=128,
        blank=True,
    )
    is_staff = models.BooleanField(
        verbose_name="کاربر مدیر باشد؟",
        default=False,
        help_text="با این کزینه کاربر توانایی ورود به پنل مدیریت را دارا می باشد.",
    )
    is_active = models.BooleanField(
        verbose_name="فعال باشد؟",
        default=False,
        help_text="با این گزینه کاربر فعال می باشد.",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="تاریخ بروزرسانی",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="تاریخ ثبت",
    )

    USERNAME_FIELD = "mobile"
    REQUIRED_FIELDS = ["first_name", "last_name"]
    objects = UserManager()

    def __str__(self):
        return self.get_full_name() or self.mobile

    def get_absolute_url(self):
        return reverse("accounts:profile_view", kwargs={"username": self.username})

    def get_full_name(self) -> str:
        return f"{self.first_name or ''} {self.last_name or ''}".strip()

    @property
    def meta(self):
        try:
            return self._meta_relation
        except UserMeta.DoesNotExist:
            return None

    @property
    def is_banned(self) -> bool:
        meta = self.meta
        return bool(meta and meta.is_banned)

    @property
    def is_mobile_verified(self) -> bool:
        meta = self.meta
        return bool(meta and meta.mobile_verified_at)

    @property
    def is_email_verified(self) -> bool:
        meta = self.meta
        return bool(meta and meta.email_verified_at)

    @property
    def can_edit_mobile(self) -> bool:
        return not self.is_mobile_verified

    @property
    def can_edit_email(self) -> bool:
        return not self.is_email_verified


class UserProfile(BaseModel):
    DEFAULT_AVATAR = "images/default_man_avatar.jpg"
    DEFAULT_BANNER = "images/default_banner.jpg"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="کاربر",
    )
    avatar = models.ImageField(
        upload_to="users/avatars/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name="تصویر پروفایل",
    )
    banner = models.ImageField(
        upload_to="users/banners/%Y/%m/%d/",
        blank=True,
        null=True,
        verbose_name="بنر پروفایل",
    )
    gender = models.PositiveSmallIntegerField(
        choices=GenderChoices.choices,
        default=GenderChoices.UNKNOWN,
        verbose_name="جنسیت",
    )
    short_bio = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name="تیتر شغلی یا تخصص",
    )
    bio = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name="بیوگرافی",
    )
    birthday_day = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="روز تولد",
        help_text="00",
    )
    birthday_month = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="ماه تولد",
        help_text="00",
    )
    birthday_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="سال تولد",
        help_text="0000",
    )

    def __str__(self):
        return self.user.get_full_name() + " profile"

    @property
    def avatar_url(self) -> str:
        return self._file_url(self.avatar, self.DEFAULT_AVATAR)

    @property
    def banner_url(self) -> str:
        return self._file_url(self.banner, self.DEFAULT_BANNER)

    @staticmethod
    def _file_url(file_field, default: str) -> str:
        if file_field and hasattr(file_field, "url"):
            try:
                return file_field.url
            except ValueError:
                pass
        return static(default)

    class Meta:
        verbose_name = "پروفایل"
        verbose_name_plural = "پروفایل ها"


class UserMeta(BaseModel):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="meta",
        verbose_name="کاربر",
    )
    last_logout_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ آخرین خروج",
    )
    email_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تایید ایمیل",
    )
    email_changed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تغییر ایمیل",
    )
    mobile_changed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تغییر موبایل",
    )
    mobile_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تایید موبایل",
    )
    username_changed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ تغییر نام کاربری",
    )
    is_banned = models.BooleanField(
        default=False,
        verbose_name="کاربر مسدود می باشد؟",
    )
    banned_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ مسدود شدن کاربر",
    )
    unbanned_at = models.DateTimeField(
        "تاریخ رفع مسدودی",
        null=True,
        blank=True,
    )
    banned_reason = models.CharField(
        null=True,
        blank=True,
        verbose_name="دلیل مسدود شدن کاربر",
        max_length=256,
    )
    banned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="banned_users",
        verbose_name="مسدود شده توسط",
    )

    @property
    def is_fully_verified(self) -> bool:
        return bool(self.mobile_verified_at and self.email_verified_at)


class UserSession(BaseModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="sessions", verbose_name="کاربر"
    )
    session_key = models.CharField(
        max_length=40,
        unique=True,
    )
    ip = models.GenericIPAddressField(null=True)
    device = models.CharField(max_length=20, blank=True)  # mobile, tablet, desktop
    browser = models.CharField(max_length=50, blank=True)
    os = models.CharField(max_length=50, blank=True)
    is_current = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    last_login_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تاریخ آخرین ورود",
    )

    class Meta:
        ordering = ["-last_login_at"]

    def __str__(self):
        return f"{self.user.username} - {self.browser} ({self.device})"

    def terminate(self):
        self.is_active = False
        self.is_current = False
        self.save()
        Session.objects.filter(session_key=self.session_key).delete()


class SocialAccountProvider(models.IntegerChoices):
    GITHUB = 1
    GITLAB = 2
    BITBUCKET = 3
    GOOGLE = 4


class SocialAccount(BaseModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="social_accounts",
    )
    provider = models.PositiveSmallIntegerField(
        verbose_name="provider",
        choices=SocialAccountProvider.choices,
    )
    provider_id = models.CharField(
        max_length=255,
        db_index=True,
    )
    provider_username = models.CharField(
        max_length=255,
        blank=True,
    )
    provider_email = models.EmailField(blank=True)
    provider_avatar_url = models.URLField(blank=True)
    access_token = models.TextField()
    refresh_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(
        null=True,
        blank=True,
    )
    extra_data = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "حساب سوشیال"
        verbose_name_plural = "حسابهای سوشیال"
        unique_together = [["user", "provider"]]
        indexes = [
            models.Index(fields=["provider", "provider_id"]),
            models.Index(fields=["user", "provider"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.provider}"

    @property
    def is_token_valid(self):
        if self.token_expires_at:
            return self.token_expires_at > timezone.now()
        return True


class OtpRequest(BaseModel):
    def default_otp_expiry():
        return timezone.now() + timezone.timedelta(seconds=120)

    objects = OTPManager()
    request_id = models.UUIDField(
        default=generate_unique_uuid,
        editable=False,
        unique=True,
    )
    channel = models.PositiveSmallIntegerField(
        "کانال",
        choices=OtpChannel.choices,
        default=OtpChannel.PHONE,
    )
    purpose = models.PositiveSmallIntegerField(
        "هدف",
        choices=OtpPurpose.choices,
        default=OtpPurpose.REGISTER,
        db_index=True,
    )
    receiver = models.CharField(
        verbose_name="گیرنده",
        max_length=256,
        db_index=True,
    )
    code = models.CharField(
        max_length=6,
        verbose_name="رمز یکبار مصرف",
    )
    expired_at = models.DateTimeField(
        default=default_otp_expiry,
        db_index=True,
    )
    used_at = models.DateTimeField(
        "تاریخ مصرف",
        null=True,
        blank=True,
    )
    attempts = models.PositiveSmallIntegerField(
        "تعداد تلاش اشتباه",
        default=0,
    )
    ip_address = models.GenericIPAddressField(
        "IP درخواست",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "درخواست رمز یکبار مصرف"
        verbose_name_plural = "درخواست‌های رمز یکبار مصرف"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["receiver", "purpose", "-created_at"]),
            models.Index(fields=["request_id", "receiver"]),
        ]
        
    def __str__(self):
        return (
            f"{self.get_channel_display()}-{self.get_purpose_display()}-{self.receiver}"
        )

    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expired_at

    @property
    def is_used(self) -> bool:
        return self.used_at is not None

    @property
    def is_valid(self) -> bool:
        return not self.is_expired and not self.is_used

    @classmethod
    def delete_expired(cls) -> int:
        count, _ = cls.objects.expired().delete()
        return count



class Bookmark(BaseModel):
    class Meta:
        verbose_name = "علاقه‌مندی"
        verbose_name_plural = "علاقه‌مندی‌ها"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=["user", "content_type", "object_id"],
                name="unique_user_bookmark",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["content_type", "object_id"]),
        ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="bookmarks",
        verbose_name="کاربر",
    )
    content_type = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        verbose_name="نوع محتوا",
    )
    object_id = models.PositiveIntegerField(verbose_name="آی‌دی محتوا")
    content_object = GenericForeignKey("content_type", "object_id")

    def __str__(self):
        return f"{self.user_id} → {self.content_type.model}#{self.object_id}"


class Bookmarkable(models.Model):
    class Meta:
        abstract = True

    bookmarks = GenericRelation(Bookmark)

    
class Follow(BaseModel):
    follower = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="following",  # افرادی که من دنبال می‌کنم
    )
    following = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="followers",  # افرادی که من را دنبال می‌کنند
    )

    class Meta:
        unique_together = ["follower", "following"]  # جلوگیری از تکرار
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.follower} → {self.following}"

# auditlog.register(User, serialize_data=True)
# auditlog.register(UserMeta, serialize_data=True)