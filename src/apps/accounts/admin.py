from django.contrib import admin
from django.contrib.auth import get_user_model
from import_export.admin import ImportExportModelAdmin
from .models import (
    OtpRequest,
    SocialAccount,
    UserMeta,
    UserProfile,
)

User = get_user_model()


@admin.action(description="Mark selected users as verified")
def mark_verified(modeladmin, request, queryset):
    queryset.update(is_verified=True)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "avatar", "gender", "created_at"]
    list_display_links = ["id", "user"]
    search_fields = (
        "user__mobile",
        "user__last_name",
    )
    autocomplete_fields = ("user",)
    can_delete = False
    fk_name = "user"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=...):
        return False

    def has_delete_permission(self, request, obj=...):
        return False


@admin.register(UserMeta)
class UserMetaAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "updated_at", "created_at"]
    list_display_links = ["id", "user"]
    search_fields = ("user__mobile",)
    list_filter = ("is_banned",)
    autocomplete_fields = ("user",)
    can_delete = False
    fk_name = "user"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=...):
        return False

    def has_delete_permission(self, request, obj=...):
        return False


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    model = User
    list_display = [
        "id",
        "username",
        "first_name",
        "last_name",
        "mobile",
        "email",
        "is_active",
        "is_staff",
        "is_superuser",
        "created_at",
    ]
    list_display_links = ["id", "username", "mobile"]
    list_filter = ["is_staff", "is_active", "is_superuser",]
    search_fields = ["mobile", "email", "first_name", "last_name", 'username']
    ordering = ["-created_at"]
    list_editable = ("is_staff",)
    list_per_page = 30
    list_select_related = ("meta", "profile")
    readonly_fields = ("username", "uuid", "created_at", "updated_at")
    empty_value_display = "---"
    fieldsets = (
        (
            "اطلاعات پایه",
            {
                "fields": (
                    ("first_name", "last_name"),
                    ("mobile", "email"),
                ),
            },
        ),
        (
            "سطح دسترسی",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    ( "coach_percent", 'is_coach'),
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            "اطلاعات سیستمی",
            {
                "classes": ("collapse",),
                "fields": ("username", "uuid", "created_at", "updated_at"),
            },
        ),
    )

    add_fieldsets = (
        (
            "اطلاعات پایه",
            {
                "classes": ("wide",),
                "fields": (
                    ("first_name", "last_name"),
                    ("mobile", "email"),
                    ("password1", "password2"),
                    ( "coach_percent", 'is_coach'),
                ),
            },
        ),
    )

    

    @admin.display(description="نام کامل")
    def get_full_name(self, obj) -> str:
        return obj.get_full_name() or "—"

    @admin.display(description="عنوان")
    def combined_title(self, obj) -> str:
        return f"{obj.username} — {obj.get_full_name()}"

    def has_delete_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        return obj is None or obj.id == request.user.id

    def has_change_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        return obj is None or obj.id == request.user.id

    def has_add_permission(self, request):
        return request.user.is_superuser

    def get_readonly_fields(self, request, obj=None):
        if not request.user.is_superuser:
            return ("is_superuser", "is_staff", "is_active", "coach_percent")
        return super().get_readonly_fields(request, obj)


@admin.register(OtpRequest)
class OtpRequestAdmin(admin.ModelAdmin):
    list_display = [
        "request_id",
        "channel",
        "receiver",
        "code",
        "created_at",
        "expired_at",
    ]
    search_fields = ["receiver"]
    ordering = ["-expired_at"]
    readonly_fields = ["request_id", "code", "created_at", "expired_at"]
    empty_value_display = "---"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):

    list_display = [
        "user",
        "provider",
        "provider_username",
        "provider_email",
        "created_at",
    ]
    list_filter = ["provider", "created_at"]
    search_fields = [
        "user__email",
        "user__username",
        "provider_username",
        "provider_email",
    ]
    readonly_fields = ["created_at", "updated_at"]

    fieldsets = (
        ("کاربر", {"fields": ("user", "provider")}),
        (
            "اطلاعات سرویس",
            {
                "fields": (
                    "provider_id",
                    "provider_username",
                    "provider_email",
                    "provider_avatar_url",
                )
            },
        ),
        ("توکن‌ها", {"fields": ("access_token", "refresh_token", "token_expires_at")}),
        ("اطلاعات اضافی", {"fields": ("extra_data",)}),
        ("زمان‌بندی", {"fields": ("created_at", "updated_at")}),
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=...):
        return False

    def has_delete_permission(self, request, obj=...):
        return False
