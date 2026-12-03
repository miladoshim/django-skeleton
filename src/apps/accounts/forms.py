from django import forms
from django.core import validators
from django.contrib.auth.forms import UserChangeForm
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from apps.accounts.backends import EmailMobileUsernameBackend
from .constants import GenderChoices
from .models import User

MOBILE_REGEX = r"^09\d{9}$"
MOBILE_ERROR = "شماره موبایل معتبر نیست."


def build_mobile_field(**kwargs):
    defaults = {
        "label": "شماره موبایل",
        "required": True,
        "regex": MOBILE_REGEX,
        "error_messages": {"invalid": MOBILE_ERROR},
        "widget": forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "مثال: 09128330988",
                "inputmode": "numeric",
                "autocomplete": "tel",
            }
        ),
    }
    defaults.update(kwargs)
    return forms.RegexField(**defaults)


def build_code_field(**kwargs):
    defaults = {
        "label": "کد تأیید",
        "required": True,
        "max_length": 6,
        "min_length": 6,
        "widget": forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "کد ۶ رقمی",
                "inputmode": "numeric",
                "autocomplete": "one-time-code",
                "maxlength": 6,
            }
        ),
    }
    defaults.update(kwargs)
    return forms.CharField(**defaults)


def validate_password_field(value):
    try:
        validate_password(value)
    except ValidationError as e:
        raise forms.ValidationError(e.messages)
    return value


class UserEmailRegisterForm(forms.Form):
    first_name = forms.CharField(
        validators=[
            validators.MinLengthValidator(3),
        ],
        label="نام",
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "نام", "class": "form-control"}),
    )

    last_name = forms.CharField(
        validators=[
            validators.MinLengthValidator(3),
        ],
        label="نام خانوادگی",
        required=True,
        widget=forms.TextInput(
            attrs={"placeholder": "نام خانوادگی", "class": "form-control"},
        ),
    )
    email = forms.EmailField(
        min_length=5,
        max_length=150,
        label="ایمیل",
        required=True,
        widget=forms.TextInput(
            attrs={
                "placeholder": "مثال : youremail@email.com",
                "class": "form-control",
            },
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": "رمز عبور قوی انتخاب کنید", "class": "form-control"},
        ),
        validators=[
            validators.MinLengthValidator(8),
        ],
        label="رمز عبور",
    )



class UserLoginForm(forms.Form):
    mobile = build_mobile_field()
    password = forms.CharField(
        label="رمز عبور",
        required=True,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "رمز عبور",
                "autocomplete": "current-password",
            }
        ),
    )


class ClassicLoginForm(forms.Form):
    identifier = forms.CharField(
        label="ایمیل، موبایل یا نام کاربری",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "example@email.com یا 09123456789 یا username",
                "autofocus": True,
            },
        ),
        validators=[
            validators.MinLengthValidator(6),
            validators.MaxLengthValidator(100),
        ],
    )

    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "رمز عبور"},
        ),
        validators=[
            validators.MinLengthValidator(8),
        ],
    )

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get("identifier")
        password = cleaned_data.get("password")

        if identifier and password:
            backend = EmailMobileUsernameBackend()
            user = backend.authenticate(self.request, identifier, password)

            if not user:
                self.add_error("identifier", "اطلاعات وارد شده اشتباه است")
                return cleaned_data

            cleaned_data["user"] = user

            return cleaned_data

    def clean_password(self):
        password = self.cleaned_data.get("password", "")

        if not password:
            raise ValidationError("رمز عبور الزامی است")

        if len(password) < 8:
            raise ValidationError("رمز عبور حداقل ۸ کاراکتر باید باشد")

        return password


class UserOtpForm(forms.Form):
    mobile = build_mobile_field()


class UserOtpVerifyForm(forms.Form):
    code = build_code_field()

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code.isdigit():
            raise forms.ValidationError("کد تأیید باید عددی باشد.")
        return code


class UserOtpCompleteForm(forms.Form):
    first_name = forms.CharField(
        label="نام",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "نام",
                "autocomplete": "given-name",
            }
        ),
    )
    last_name = forms.CharField(
        label="نام خانوادگی",
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "نام خانوادگی",
                "autocomplete": "family-name",
            }
        ),
    )
    password = forms.CharField(
        label="رمز عبور",
        required=True,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "رمز عبور",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean_password(self):
        password = self.cleaned_data["password"]
        try:
            validate_password(password)
        except ValidationError as e:
            raise forms.ValidationError(e.messages)
        return password


class ResetPasswordMobileForm(forms.Form):
    code = build_code_field()
    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "رمز عبور",
                "autocomplete": "new-password",
            }
        ),
    )
    password2 = forms.CharField(
        label="تأیید رمز عبور",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "تأیید رمز عبور",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean_code(self):
        code = self.cleaned_data["code"].strip()
        if not code.isdigit():
            raise forms.ValidationError("کد تأیید باید عددی باشد.")
        return code

    def clean_password(self):
        return validate_password_field(self.cleaned_data["password"])

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") != cleaned.get("password2"):
            raise forms.ValidationError("رمز عبورها یکسان نیستند.")
        return cleaned


class ChangePasswordForm(forms.Form):
    old_password = forms.CharField(
        label="رمز عبور فعلی",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "current-password"}
        ),
    )
    password = forms.CharField(
        label="رمز عبور جدید",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )
    password_confirmation = forms.CharField(
        label="تأیید رمز عبور جدید",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "autocomplete": "new-password"}
        ),
    )

    def clean_password(self):
        return validate_password_field(self.cleaned_data["password"])

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") != cleaned.get("password_confirmation"):
            raise forms.ValidationError("رمز عبورها یکسان نیستند.")
        return cleaned


class UserAccountEditForm(forms.Form):
    first_name = forms.CharField(
        label="نام",
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "نام", "class": "form-control"}),
    )
    last_name = forms.CharField(
        label="نام خانوادگی",
        required=True,
        widget=forms.TextInput(
            attrs={"placeholder": "نام خانوادگی", "class": "form-control"}
        ),
    )
    email = forms.EmailField(
        label="ایمیل",
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    mobile = forms.CharField(
        label="موبایل",
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "inputmode": "numeric"}),
    )
    bio = forms.CharField(
        label="بیوگرافی",
        required=False,
        widget=forms.Textarea(
            attrs={"placeholder": "بیوگرافی", "class": "form-control", "rows": 4}
        ),
    )
    avatar = forms.ImageField(label="آواتار", required=False)
    gender = forms.TypedChoiceField(
        label="جنسیت",
        choices=[("", "— انتخاب کنید —")] + list(GenderChoices.choices),
        coerce=lambda v: int(v) if v else None,
        empty_value=None,
        required=True,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    site = forms.URLField(
        label="وب‌سایت",
        required=False,
        widget=forms.URLInput(
            attrs={"class": "form-control", "placeholder": "https://example.com"}
        ),
    )
    instagram = forms.CharField(
        label="اینستاگرام",
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "username"}
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if not user:
            return

        if user.is_email_verified:
            self.fields["email"].widget.attrs.update(
                {"readonly": True, "class": "form-control bg-light"}
            )
            self.fields["email"].help_text = "ایمیل تأییدشده قابل ویرایش نیست."

            if user.is_mobile_verified:
                self.fields["mobile"].widget.attrs.update(
                    {"readonly": True, "class": "form-control bg-light"}
                )
                self.fields["mobile"].help_text = "موبایل تأییدشده قابل ویرایش نیست."

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email or self.user.is_email_verified:
            return self.user.email if self.user.is_email_verified else None
        return email

    def clean_mobile(self):
        mobile = (self.cleaned_data.get("mobile") or "").strip()
        if not mobile or self.user.is_mobile_verified:
            return self.user.mobile if self.user.is_mobile_verified else None
        return mobile

    def clean_instagram(self):
        return (self.cleaned_data.get("instagram") or "").strip().lstrip("@")


class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = (
            "email",
            "mobile",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "is_superuser",
        )
