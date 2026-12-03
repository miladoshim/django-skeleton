from django.db import models
from django.conf import settings
from auditlog.registry import auditlog
from azbankgateways.models import Bank
from apps.academy.models import Course
from apps.core.models import BaseModel
from .constants import PaymentFor, PaymentMethods

User = settings.AUTH_USER_MODEL


class Payment(BaseModel):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name="کاربر پرداخت کننده",
        related_name="payments",
    )
    tracking_code = models.CharField(
        max_length=255,
        verbose_name="کد پیگیری",
        unique=True,
    )
    result = models.OneToOneField(
        Bank,
        on_delete=models.CASCADE,
        verbose_name="نتیجه درگاه پرداخت",
        related_name="result",
        blank=True,
        null=True,
    )
    final_amount = models.PositiveBigIntegerField(
        verbose_name="مبلغ نهایی",
    )
    payment_method = models.PositiveSmallIntegerField(
        choices=PaymentMethods.choices,
        blank=True,
        default=PaymentMethods.ONLINE.value,
        verbose_name="روش پرداخت",
    )
    payment_for = models.PositiveSmallIntegerField(
        choices=PaymentFor.choices,
        verbose_name="دلیل پرداخت",
    )
    object_id_for = models.PositiveBigIntegerField(
        null=True,
        blank=True,
    )

    @property
    def payment_for_title(self):
        if self.payment_for == PaymentFor.WALLET_CHARGE:
            return "شارژ کیف پول"
        elif self.payment_for == PaymentFor.COURSE:
            return "خرید دوره"
        elif self.payment_for == PaymentFor.COACHING:
            return "ثبت نام در کوچینگ"
        else:
            return "خرید از فروشگاه"

    @property
    def method_title(self):
        if self.payment_method == PaymentMethods.WALLET:
            return "از کیف پول"
        elif self.payment_method == PaymentMethods.ONLINE:
            return "پرداخت آنلاین"

    @property
    def status_title(self):
        if self.result is None:
            return "موفق و تکمیل شده"
        elif self.result.status == "WAITING":
            return "در حال انتظار"
        elif self.result.status == "REDIRECT_TO_BANK":
            return "به بانک هدایت شده"
        elif self.result.status == "RETURN_FROM_BANK":
            return "از بانک برگشت داده شده"
        elif self.result.status == "CANCEL_BY_USER":
            return "کنسل شده توسط کاربر"
        elif self.result.status == "EXPIRE_GATEWAY_TOKEN":
            return "EXPIRE_GATEWAY_TOKEN"
        elif self.result.status == "EXPIRE_VERIFY_PAYMENT":
            return "EXPIRE_VERIFY_PAYMENT"
        elif self.result.status == "COMPLETE" or self.result.status == "COMPLETED":
            return "موفق و تکمیل شده"
        else:
            return "نامشخص"

    @property
    def status_color(self):
        if self.result is None:
            return "secondary"
        elif self.result.status == "WAITING":
            return "warning"
        elif self.result.status == "REDIRECT_TO_BANK":
            return "warning"
        elif self.result.status == "RETURN_FROM_BANK":
            return "warning"
        elif self.result.status == "CANCEL_BY_USER":
            return "danger"
        elif self.result.status == "EXPIRE_GATEWAY_TOKEN":
            return "danger"
        elif self.result.status == "EXPIRE_VERIFY_PAYMENT":
            return "danger"
        elif self.result.status == "COMPLETE" or self.result.status == "COMPLETED":
            return "success"
        else:
            return "secondary"

    class Meta:
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت ها"
        indexes = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["result", "created_at"]),
        ]

    def __str__(self):
        return f"Payment by {self.user} amount {self.final_amount}"


class IrBank(BaseModel):
    title = models.CharField(
        max_length=100,
        verbose_name="عنوان",
        unique=True,
    )
    logo = models.ImageField(
        upload_to="banks/",
        verbose_name="لوگو",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "بانک"
        verbose_name_plural = "بانک ها"

    def __str__(self):
        return self.title


class UserBank(BaseModel):

    class Meta:
        verbose_name = "حساب بانکی کاربر"
        verbose_name_plural = "حساب‌های بانکی کاربران"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=["user", "-created_at"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "shaba_number"],
                name="unique_user_shaba",
            ),
            models.UniqueConstraint(
                fields=["user", "cart_number"],
                name="unique_user_cart",
            ),
        ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name="کاربر",
        related_name="banks",
    )
    bank = models.ForeignKey(
        IrBank,
        on_delete=models.PROTECT,
        verbose_name="بانک",
        related_name="user_banks",
    )
    title = models.CharField(
        max_length=150,
        verbose_name="عنوان",
    )
    shaba_number = models.CharField(
        max_length=26,
        verbose_name="شماره شبا",
    )
    cart_number = models.CharField(
        max_length=16,
        verbose_name="شماره کارت",
    )

    def __str__(self):
        return f"{self.bank.title} - {self.title}"


class GiftCode(BaseModel):
    title = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="عنوان کد هدیه",
    )
    code = models.CharField(
        max_length=255,
        unique=True,
        verbose_name="کد",
        help_text="یک کد یکتا وارد کنید",
        db_index=True,
    )
    description = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="توضیحات",
        help_text="توضیحات در مورد مناسبت کد هدیه",
    )
    value = models.PositiveBigIntegerField(
        verbose_name="مقدار (تومان)",
        help_text="مقدار شارژ کیف پول کاربر به تومان",
    )
    is_infinity = models.BooleanField(
        verbose_name="نامحدود",
        default=False,
        help_text="این کد به صورت نامحدود قابل استفاده باشد؟",
    )
    count_use = models.PositiveIntegerField(
        default=0,
        verbose_name="تعداد قابل استفاده",
    )
    used = models.PositiveIntegerField(
        default=0,
        verbose_name="تعداد استفاده شده",
    )
    is_active = models.BooleanField(
        "فعال",
        default=True,
        db_index=True,
    )
    expires_at = models.DateTimeField(
        "تاریخ انقضا",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "کد هدیه"
        verbose_name_plural = "کد هدیه ها"
        ordering = ("-created_at",)

    def __str__(self):
        return self.code

    @property
    def is_expired(self):
        from django.utils import timezone

        return self.expires_at and self.expires_at < timezone.now()

    @property
    def has_remaining(self):
        return self.is_infinite or self.count_use > 0

    @property
    def can_use(self):
        return self.is_active and not self.is_expired and self.has_remaining


class UserGiftCodeUsed(BaseModel):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name="کاربر",
        help_text="کاربری که از کد هدیه استفاده کرده است",
        related_name="gift_codes_used",
    )
    gift_code = models.ForeignKey(
        GiftCode,
        on_delete=models.CASCADE,
        verbose_name="کد هدیه",
        help_text="کد هدیه که کاربر از آن استفاده کرده است",
        related_name="users_used",
    )
    amount = models.PositiveBigIntegerField(
        "مبلغ شارژ",
        default=0,
    )

    class Meta:
        verbose_name = "کد هدیه استفاده شده"
        verbose_name_plural = "کد های هدیه استفاده شده"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "gift_code"],
                name="unique_user_gift_code",
            ),
        ]

    def __str__(self):
        return f"{self.user.first_name} - {self.gift_code.title}"


class Wallet(BaseModel):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="wallet",
    )
    balance = models.PositiveBigIntegerField(
        verbose_name="موجودی",
        default=0,
    )

    class Meta:
        verbose_name = "کیف پول"
        verbose_name_plural = "کیف پول ها"

    def __str__(self):
        return f"Wallet({self.user.id}) - {self.balance}"

    def charge(self, amount):
        amount = int(amount)
        if amount <= 0:
            raise ValueError("مبلغ باید مثبت باشد.")
        self.balance += amount
        self.save(update_fields=["balance", "updated_at"])

    def spend(self, amount: int):
        if amount <= 0:
            raise ValueError("مبلغ باید مثبت باشد.")
        if self.balance < amount:
            raise ValueError("موجودی کیف پول کافی نیست.")
        self.balance -= amount
        self.save(update_fields=["balance", "updated_at"])


class WalletTransaction(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    tracking_code = models.CharField(
        max_length=255,
        verbose_name="کد پیگیری",
        unique=True,
    )
    amount = models.PositiveBigIntegerField(
        verbose_name="مبلغ",
        default=0,
    )
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["tracking_code"]),
            models.Index(fields=["user", "is_processed"]),
        ]


auditlog.register(Payment, serialize_data=True)
auditlog.register(GiftCode, serialize_data=True)
auditlog.register(UserGiftCodeUsed, serialize_data=True)
auditlog.register(Wallet, serialize_data=True)
auditlog.register(WalletTransaction, serialize_data=True)