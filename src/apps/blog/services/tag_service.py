from apps.core.services.base_service import BaseService
from django.db.models import Count
from taggit.models import Tag
from taggit.utils import parse_tags


class TagService(BaseService):
    model = Tag

    def with_count(self, limit=None):
        qs = (
            self.get_queryset()
            .annotate(posts_count=Count("taggit_taggeditem_items"))
            .filter(posts_count__gt=0)
            .order_by("-posts_count")
        )
        return qs[:limit] if limit else qs

    def popular(self, limit=8):
        return self.with_count(limit=limit)

    def get_or_create(self, name):
        tags = parse_tags(name)
        return [Tag.objects.get_or_create(name=t)[0] for t in tags]