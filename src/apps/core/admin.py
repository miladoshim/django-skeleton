import zipfile
from io import BytesIO
from django import forms
from urllib.parse import quote
from django.db import models
from django.contrib import admin, messages
from django.http import HttpResponse
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.admin import GenericStackedInline
from django.http import JsonResponse
from django.utils.html import format_html
from django.urls import path, reverse
from django.views.decorators.http import require_GET
from image_uploader_widget.widgets import ImageUploaderWidget
from import_export.admin import ImportExportModelAdmin
from .models import Banner, TopBarTimerMessage, Testimonial, QRCode, QRCodeable
from .forms import TestimonialAdminForm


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

