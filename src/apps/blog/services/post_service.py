import logging
from django.db.models import Count, Q
from apps.core.services.base_service import BaseService
from apps.core.services.hit_count_service import HitCountService
from apps.blog.models import Post
from apps.core.constants import PublishStatusChoice


logger = logging.getLogger("apps.services.post_service")


class PostService(BaseService):
    model = Post

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("author", "category")
            .prefetch_related("tags")
        )

    def published(self):
        return (
            self.get_queryset()
            .filter(
                published_status=PublishStatusChoice.PUBLISHED,
            )
            .annotate(
                comments_count=Count("comments", filter=Q(comments__is_approved=True))
            )
            .order_by("-created_at")
        )

    def published_count(self):
        return self.model.objects.filter(
            published_status=PublishStatusChoice.PUBLISHED,
        ).count()

    def list(self, *, category=None, tag=None, author=None, search=None):
        qs = self.published()

        if category:
            qs = qs.filter(category__slug=category)
        if tag:
            qs = qs.filter(tags__slug=tag)

        if author:
            qs = qs.filter(author__username=author)
        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(excerpt__icontains=search)
                | Q(content__icontains=search)
            )

        return qs.distinct()

    def get_by_slug(self, slug, *, hit=True):
        post = self.published().filter(slug=slug).first()
        if post and hit and self.request:
            self._increment_hits(post)

        return post


    def related(self, post, limit=4):
        return (
            self.published().filter(category=post.category).exclude(pk=post.pk)[:limit]
        )

    def popular(self, limit=8):
        return self.published().order_by("-views_count")[:limit]

    def recent(self, limit=8):
        return self.published()[:limit]

    def create(self, *, tags=None, **data):
        post = super().create(**data)
        if tags:
            post.tags.set(tags)
        return post

    def update(self, instance, *, tags=None, **data):
        post = super().update(instance, **data)
        if tags is not None:
            post.tags.set(tags)
        return post

    @staticmethod
    def _increment_hits(post):
        HitCountService.increment(post)