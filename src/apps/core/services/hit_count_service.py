from django.contrib.contenttypes.models import ContentType
from django.db.models import F
from hitcount.models import HitCount


class HitCountService:

    @staticmethod
    def increment(instance) -> int:
        if not instance.pk:
            return 0
        ct = ContentType.objects.get_for_model(instance.__class__)
        return HitCount.objects.filter(
            content_type=ct,
            object_pk=str(instance.pk),
        ).update(hits=F("hits") + 1)
