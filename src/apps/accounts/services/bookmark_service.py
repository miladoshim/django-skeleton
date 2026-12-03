from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from apps.core.services.base_service import BaseService
from ..models import Bookmark


class BookmarkService(BaseService):
    model = Bookmark

    @transaction.atomic
    def toggle(self, user, obj) -> bool:
        ct = ContentType.objects.get_for_model(obj)
        existing = Bookmark.objects.filter(
            user=user,
            content_type=ct,
            object_id=obj.pk,
        )
        if existing.exists():
            existing.delete()
            return False

        Bookmark.objects.create(
            user=user,
            content_type=ct,
            object_id=obj.pk,
        )
        return True

    def is_bookmarked(self, user, obj) -> bool:
        if not user.is_authenticated:
            return False
        ct = ContentType.objects.get_for_model(obj)
        return Bookmark.objects.filter(
            user=user,
            content_type=ct,
            object_id=obj.pk,
        ).exists()

    def for_user(self, user, model=None):
        qs = (
            Bookmark.objects.filter(user=user)
            .select_related("content_type")
            .order_by("-created_at")
        )
        if model is not None:
            ct = ContentType.objects.get_for_model(model)
            qs = qs.filter(content_type=ct)
        return qs