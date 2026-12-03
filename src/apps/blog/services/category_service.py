import logging
from django.db.models import Count, Q
from apps.core.services.base_service import BaseService
from apps.blog.models import Category
from apps.core.constants import PublishStatusChoice

logger = logging.getLogger("apps.services.category_service")

class CategoryService(BaseService):
    model = Category

    def with_count(self):
        return (
            self.get_queryset()
            .annotate(
                posts_count=Count(
                    "posts", filter=Q(posts__published_status=PublishStatusChoice.PUBLISHED)
                )
            )
            .filter(posts_count__gt=0)
            .order_by("-created_at")
        )