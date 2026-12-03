from django.db.models import Manager, QuerySet
from .constants import PublishStatusChoice


class PublishedManager(Manager):
    def get_queryset(self) -> QuerySet:
        return (
            super()
            .get_queryset()
            .filter(published_status=PublishStatusChoice.PUBLISHED)
        )


class CommentQuerySet(QuerySet):
    def filter_approved(self):
        return self.filter(is_approved=True)

    def filter_not_approved(self):
        return self.filter(is_approved=False)

    def filter_parents(self):
        return self.filter(parent__isnull=True)


CommentManager = Manager.from_queryset(CommentQuerySet)