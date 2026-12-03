from django.contrib import admin, messages
from django.db.models import Count
from django.utils import timezone
from django.utils.translation import ngettext
from import_export.admin import ImportExportMixin, ImportExportModelAdmin
from treebeard.admin import TreeAdmin
from treebeard.forms import movenodeform_factory
from apps.blog.models import Category, Post
from apps.core.models import Comment
from apps.core.admin import QRCodeAdminMixin
from apps.core.mixins import BaseAdminMixin
from .resources import CategoryResource


class SuperUserOnlyMixin:
    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_active and request.user.is_superuser


class ParentTypeFilter(admin.SimpleListFilter):
    title = "نوع نظر"
    parameter_name = "type"

    def lookups(self, request, model_admin):
        return (("parent", "نظر اصلی"), ("child", "پاسخ"))

    def queryset(self, request, queryset):
        if self.value() == "parent":
            return queryset.filter(parent__isnull=True)
        if self.value() == "child":
            return queryset.filter(parent__isnull=False)
        return queryset


@admin.register(Comment)
class CommentAdmin(SuperUserOnlyMixin, ImportExportModelAdmin):
    list_display = (
        "id",
        "short_comment",
        "user",
        "content_object",
        "is_parent",
        "is_approved",
        "created_at",
        "approved_at",
    )
    list_select_related = ("user", "content_type")
    list_filter = ("is_approved", ParentTypeFilter, "created_at")
    search_fields = ("comment", "user__username")
    date_hierarchy = "created_at"
    list_display_links = ("id", "short_comment")
    list_per_page = 50
    save_on_top = True

    readonly_fields = (
        "user",
        "comment",
        "parent",
        "content_type",
        "content_object",
        "object_id",
        "created_at",
        "approved_at",
    )
    empty_value_display = "—"
    actions = ("approve_comments", "reject_comments")

    fieldsets = (
        ("اطلاعات", {"fields": ("user", "comment", "parent", "content_object")}),
        ("وضعیت", {"fields": ("is_approved", "approved_at", "created_at")}),
    )

    @admin.display(description="نظر")
    def short_comment(self, obj):
        return obj.comment[:50] + ("…" if len(obj.comment) > 50 else "")

    @admin.action(description="تایید نظرات انتخاب‌شده")
    def approve_comments(self, request, queryset):
        count = queryset.update(is_approved=True, approved_at=timezone.now())
        self.message_user(
            request,
            ngettext("%d نظر تایید شد.", "%d نظر تایید شدند.", count) % count,
            messages.SUCCESS,
        )

    @admin.action(description="رد نظرات انتخاب‌شده")
    def reject_comments(self, request, queryset):
        count = queryset.update(is_approved=False, approved_at=None)
        self.message_user(
            request,
            ngettext("%d نظر رد شد.", "%d نظر رد شدند.", count) % count,
            messages.WARNING,
        )

    def has_add_permission(self, request):
        return False  # کامنت از سمت کاربر ساخته می‌شود

    # ─── Save ───
    def save_model(self, request, obj, form, change):
        if obj.is_approved and not obj.approved_at:
            obj.approved_at = timezone.now()
        elif not obj.is_approved:
            obj.approved_at = None
            super().save_model(request, obj, form, change)


@admin.register(Post)
class PostAdmin(
    SuperUserOnlyMixin,
    QRCodeAdminMixin,
    BaseAdminMixin,
    ImportExportModelAdmin,
):
    list_display = (
        "id",
        "thumbnail_tag",
        "title",
        "category",
        "author",
        "post_type",
        "published_status",
        "tag_list",
        "get_created_at",
    )
    list_select_related = ("category", "author")
    list_filter = (
        "published_status",
        "post_type",
        "category",
        "author",
        "created_at",
    )
    list_editable = ("published_status",)
    date_hierarchy = "created_at"
    search_fields = ("title", "category__name", "author__username")
    list_display_links = ("id", "title")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("author", "category")
    list_per_page = 30
    save_on_top = True
    readonly_fields = ("created_at", "updated_at")

    fieldsets = (
        (
            "اطلاعات اصلی",
            {
                "fields": (
                    ("title", "slug"),
                    "body",
                    "thumbnail",
                    ("category", "post_type"),
                    "attachment_link",
                )
            },
        ),
        ("وضعیت", {"fields": ("published_status",)}),
        ("برچسب‌ها", {"classes": ("wide",), "fields": ("tags",)}),
        (
            "تاریخ‌ها",
            {"classes": ("collapse",), "fields": ("created_at", "updated_at")},
        ),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("tags")

    @admin.display(description="برچسب‌ها")
    def tag_list(self, obj):
        tags = [t.name for t in obj.tags.all()]
        return "، ".join(tags) if tags else "—"

    def save_model(self, request, obj, form, change):
        if not change:
            obj.author = request.user
            super().save_model(request, obj, form, change)


@admin.register(Category)
class CategoryAdmin(SuperUserOnlyMixin, ImportExportMixin, TreeAdmin):
    form = movenodeform_factory(Category)
    prepopulated_fields = {"slug": ("name",)}
    list_display = ("id", "name", "parent", "post_count", "created_at")
    list_display_links = ("id", "name")
    search_fields = ("name",)
    list_per_page = 30
    save_on_top = True
    empty_value_display = "—"
    resource_classes = (CategoryResource,)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_post_count=Count("posts"))

    @admin.display(description="تعداد پست‌ها", ordering="_post_count")
    def post_count(self, obj):
        return obj._post_count