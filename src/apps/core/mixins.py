from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.utils import timezone

from apps.core.models import Bookmark, Comment, Like
from .managers import SoftDeleteManager

User = settings.AUTH_USER_MODEL


class LikeableMixin(models.Model):
    likes = GenericRelation(Like)

    class Meta:
        abstract = True

    @property
    def likes_count(self):
        return self.likes.count()

    def is_liked_by(self, user):
        if not user.is_authenticated:
            return False
        return self.likes.filter(user=user).exists()


class BookmarkableMixin(models.Model):
    bookmarks = GenericRelation(Bookmark)

    class Meta:
        abstract = True

    @property
    def bookmarks_count(self):
        return self.bookmarks.count()

    def is_bookmarked_by(self, user):
        if not user.is_authenticated:
            return False
        return self.bookmarks.filter(user=user).exists()


class CommentableMixin(models.Model):
    comments = GenericRelation(Comment)

    class Meta:
        abstract = True
from django.contrib import admin
from django.urls import reverse
from django.contrib.auth.mixins import AccessMixin, UserPassesTestMixin
from django.shortcuts import redirect
from django.contrib.auth.decorators import user_passes_test
from jalali_date import datetime2jalali


class BaseAdminMixin:
    empty_value_display = "---"
    date_hierarchy = "created_at"

    @admin.display(description="تاریخ ایجاد", ordering="created_at")
    def get_created_at(self, obj):
        return datetime2jalali(obj.created_at).strftime("%Y/%m/%d _ %H:%M:%S")

    @admin.display(description="تاریخ بروزرسانی", ordering="updated_at")
    def get_updated_at(self, obj):
        return datetime2jalali(obj.updated_at).strftime("%Y/%m/%d _ %H:%M:%S")


class AnonymousRequiredMixin(AccessMixin):
    redirect_url = "apps.pages:home_view"
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)


def group_required(*group_names):
    def in_groups(u):
        if u.is_authenticated:
            if bool(u.groups.filter(name__in=group_names)) or u.is_superuser:
                return True
            return False

        return user_passes_test(in_groups)


class GroupRequiredMixin(AccessMixin):
    group_required = []  # List of groups allowed to access the view

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        user_groups = request.user.groups.values_list("name", flat=True)
        if not any(group in user_groups for group in self.group_required):
            return self.handle_no_permission()

        return super().dispatch(request, *args, **kwargs)