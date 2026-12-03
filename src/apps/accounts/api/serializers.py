from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.serializers import ModelSerializer, Serializer
from apps.financial.models import Wallet
from ..models import (
    User,
    UserMeta,
    UserProfile,
    OtpPurpose,
)


class RegisterInitiateSerializer(Serializer):
    mobile = serializers.RegexField(
        regex=r"^09\d{9}$",
        error_messages={"invalid": "شماره موبایل معتبر نیست."},
    )


class RegisterVerifySerializer(Serializer):
    mobile = serializers.RegexField(
        regex=r"^09\d{9}$",
        error_messages={"invalid": "شماره موبایل معتبر نیست."},
    )
    code = serializers.CharField(min_length=6, max_length=6)
    request_id = serializers.UUIDField()


class RegisterCompleteSerializer(Serializer):
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value


class UserLoginSerializer(serializers.Serializer):
    mobile = serializers.RegexField(
        regex=r"^09\d{9}$",
        error_messages={"invalid": "شماره موبایل معتبر نیست."},
    )
    password = serializers.CharField(
        min_length=8,
        max_length=64,
        write_only=True,
    )


class UserBriefSerializer(serializers.Serializer):
    """اطلاعات پایه کاربر برای پاسخ لاگین."""

    id = serializers.IntegerField(read_only=True)
    mobile = serializers.CharField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)
    role = serializers.CharField(read_only=True)


class PasswordResetInitiateSerializer(serializers.Serializer):
    mobile = serializers.RegexField(
        regex=r"^09\d{9}$",
        error_messages={"invalid": "شماره موبایل معتبر نیست."},
    )


class PasswordResetConfirmSerializer(serializers.Serializer):
    code = serializers.CharField(min_length=6, max_length=6)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value


class UserProfileSerializer(ModelSerializer):
    class Meta:
        model = UserProfile
        exclude = ["updated_at", "created_at"]


class UserSerializer(ModelSerializer):
    full_name = serializers.CharField(source="get_full_name")
    role_title = serializers.CharField(source="get_account_role_title")
    profile = UserProfileSerializer("profile")
    # follower_count = serializers.SerializerMethodField()
    # posts = serializers.HyperlinkedRelatedField(
    #     many=True, read_only=True, view_name="post_detail"
    # )

    class Meta:
        model = User
        fields = [
            "id",
            "uuid",
            "username",
            "email",
            "mobile",
            "full_name",
            "created_at",
            "role_title",
            "profile",
            # "wallet_balance",
        ]
        read_only_fields = ["id", "username"]

        # def to_representation(self, instance):
        #     representation = super().to_representation(instance)
        #     representation["wallet_balance"] = instance.wallet.balance
        #     return representation

        # def get_follower_count(self, obj):
        #     return obj.followers.count()


class WalletSerializer(ModelSerializer):
    class Meta:
        model = Wallet
        fields = "__all__"


class UserMetaSerializer(ModelSerializer):
    class Meta:
        model = UserMeta
        fields = "__all__"


class ObtainTokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=128, allow_null=False)
    refresh = serializers.CharField(max_length=128, allow_null=False)
    created = serializers.BooleanField()


class ProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, min_length=3)
    last_name = serializers.CharField(max_length=150, min_length=3)
    bio = serializers.CharField(
        max_length=500,
        min_length=10,
        required=False,
        allow_blank=True,
    )
    avatar = serializers.ImageField(required=False)
    email = serializers.EmailField(required=False, allow_blank=True)
    mobile = serializers.RegexField(r"^09\d{9}$", required=False, allow_blank=True)
    gender = serializers.ChoiceField(choices=[1, 2, 3], required=False, allow_null=True)
    site = serializers.URLField(required=False, allow_blank=True)
    instagram = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate_email(self, value):
        if not value:
            return None
        user = self.context["user"]
        if user.is_email_verified:
            raise serializers.ValidationError("ایمیل تأییدشده قابل تغییر نیست.")
        if User.objects.filter(email=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("این ایمیل قبلاً ثبت شده است.")
        return value.lower().strip()

    def validate_mobile(self, value):
        if not value:
            return None
        user = self.context["user"]
        if user.is_mobile_verified:
            raise serializers.ValidationError("موبایل تأییدشده قابل تغییر نیست.")
        if User.objects.filter(mobile=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("این موبایل قبلاً ثبت شده است.")
        return value.strip()


class VerifyContactSerializer(serializers.Serializer):
    code = serializers.CharField(min_length=6, max_length=6)
    purpose = serializers.ChoiceField(
        choices=[
            OtpPurpose.VERIFY_MOBILE,
            OtpPurpose.VERIFY_EMAIL,
        ]
    )


class SendContactOTPSerializer(serializers.Serializer):
    purpose = serializers.ChoiceField(
        choices=[
            OtpPurpose.VERIFY_MOBILE,
            OtpPurpose.VERIFY_EMAIL,
        ]
    )


class UserChangePasswordSerializer(Serializer):
    old_password = serializers.CharField(
        max_length=255,
        style={"input_type": "password"},
        write_only=True,
    )
    password = serializers.CharField(
        max_length=255,
        style={"input_type": "password"},
        write_only=True,
    )
    password_confirmation = serializers.CharField(
        max_length=255,
        style={"input_type": "password"},
        write_only=True,
    )

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirmation"]:
            raise serializers.ValidationError(
                {"password_confirmation": "رمز عبورها یکسان نیستند."}
            )
        return attrs
