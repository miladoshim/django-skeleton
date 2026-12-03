from typing import Any
from django.db import transaction
from django.db.models import QuerySet


class BaseService:
    model = None
    queryset = None
    requires_model = True

    def __init__(self, user=None, request=None):
        if self.requires_model and self.model is None:
            raise NotImplementedError(
                f"{type(self).__name__} باید `model` تعریف کنه "
                f"یا `requires_model = False` بذاره."
            )
        self.user = user
        self.request = request

    def get_queryset(self) -> QuerySet:
        if self.queryset is None:
            if self.model is None:
                raise NotImplementedError(
                    f"{type(self).__name__} نه `model` داره نه `queryset`."
                )
            return self.model.objects.all()
        return self.queryset

    def list(self, **filters) -> QuerySet:
        qs = self.get_queryset()
        return qs.filter(**filters) if filters else qs

    def get(self, pk: int, **kwargs):
        try:
            return self.get_queryset().get(pk=pk, **kwargs)
        except self.model.DoesNotExist:
            return None

    @transaction.atomic
    def create(self, **data) -> Any:
        return self.model.objects.create(**data)

    @transaction.atomic
    def update(self, instance, **data):
        model_fields = {f.name for f in instance._meta.concrete_fields}
        update_fields = []
        for field, value in data.items():
            setattr(instance, field, value)
            if field in model_fields:
                update_fields.append(field)
        instance.save(update_fields=update_fields or None)
        return instance

    @transaction.atomic
    def delete(self, instance) -> bool:
        instance.delete()
        return True

    def count(self, **filters) -> int:
        return self.get_queryset().filter(**filters).count()