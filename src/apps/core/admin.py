
from django.db import models
from django.contrib import admin
from image_uploader_widget.widgets import ImageUploaderWidget


class BaseAdminMixin(admin.ModelAdmin):
    date_hierarchy = "created_at"
    empty_value_display = "---"
    search_fields = ["title"]
    list_display_links = ["id", "title"]
    list_filter = ["created_at", "is_deleted"]
    formfield_overrides = {
        models.ImageField: {"widget": ImageUploaderWidget},
    }

    def save_model(self, request, obj, form, change):
        if hasattr("obj", "author"):
            obj.author = request.user
            return super().save_model(request, obj, form, change)

