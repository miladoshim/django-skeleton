from datetime import timedelta
from django.core.cache import cache
from django.contrib.contenttypes.models import ContentType
from django.db.models import Prefetch
from django.utils import timezone
from apps.core.services.base_service import BaseService
from ..models import Comment


class CommentService(BaseService):
    model = Comment

    def get_queryset(self):
        return super().get_queryset().filter_approved().select_related("user")

    def for_object(self, obj):
        return (
            self.get_queryset()
            .filter(
                content_type=ContentType.objects.get_for_model(obj),
                object_id=obj.pk,
            )
            .filter_parents()
            .order_by("-created_at")
            .prefetch_related(
                Prefetch(
                    "children",
                    queryset=Comment.objects.filter_approved()
                    .select_related("user")
                    .order_by("-created_at"),
                )
            )
        )

    def count_for_object(self, obj):
        return (
            self.model.objects.filter_approved()
            .filter(
                content_type=ContentType.objects.get_for_model(obj),
                object_id=obj.pk,
            )
            .count()
        )

    def pending(self):
        return (
            self.model.objects.filter_not_approved()
            .filter_parents()
            .select_related("user")
            .order_by("-created_at")
        )

    def create(self, *, content_object, user, comment, parent=None):
        return super().create(
            content_object=content_object,
            user=user,
            comment=comment,
            parent=parent,
        )

    def reply(self, *, parent, user, comment):
        return self.create(
            content_object=parent.content_object,
            user=user,
            comment=comment,
            parent=parent,
        )

    def approve(self, comment):
        comment.is_approved = True
        comment.approved_at = timezone.now()
        comment.save(update_fields=["is_approved", "approved_at"])
        return comment

    def has_spam_commented(self, *, user, obj, within_minutes=2):
        since = timezone.now() - timedelta(minutes=within_minutes)
        return self.model.objects.filter(
            user=user,
            content_type=ContentType.objects.get_for_model(obj),
            object_id=obj.pk,
            created_at__gte=since,
        ).exists()

    def rate_limit_ok(self, user, obj, max_per_hour=10):
        key = f"comment:rate:{user.id}"
        count = cache.get(key, 0)
        if count >= max_per_hour:
            return False
        cache.set(key, count + 1, 3600)
        return True
