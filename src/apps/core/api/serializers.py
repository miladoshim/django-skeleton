from django.apps import apps
from django.contrib.contenttypes.models import ContentType
from iranian_cities.models import Province, City
from rest_framework.exceptions import Throttled
from rest_framework import serializers
from ..services.comment_service import CommentService
from ..models import Comment, Testimonial


class ProvinceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Province
        fields = ("id", "name", "code")

class CitySerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = ("id", "name", "province")


class BookmarkToggleSerializer(serializers.Serializer):
    content_type = serializers.ChoiceField(
        choices=[
            "course",
            "episode",
            "post",
            "product",
            "book",
        ]
    )
    object_id = serializers.CharField()


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    replies = serializers.SerializerMethodField()

class Meta:
    model = Comment
    fields = (
        "id",
        "user",
        "comment",
        "parent",
        "replies",
        "is_approved",
        "created_at",
    )
    read_only_fields = ("user", "is_approved", "created_at")

    def get_replies(self, obj):
        if obj.parent_id is None:
            children = obj.children.filter(is_approved=True)
            return CommentSerializer(children, many=True).data
        return []


COMMENTABLE = {
    "course": ("academy", "Course"),
    "episode": ("academy", "Episode"),
    "post": ("blog", "Post"),
    "product": ("shop", "Product"),
    "book": ("library", "Book"),
}


class CommentCreateSerializer(serializers.Serializer):
    content_type = serializers.ChoiceField(choices=list(COMMENTABLE.keys()))
    object_id = serializers.CharField()
    comment = serializers.CharField(min_length=3, max_length=1024)
    parent_id = serializers.IntegerField(required=False, allow_null=True)

    def validate(self, attrs):
        obj = self._resolve(attrs["content_type"], attrs["object_id"])
        if obj is None:
            raise serializers.ValidationError({"object_id": "محتوا یافت نشد."})

        attrs["content_object"] = obj

        user = self.context["request"].user
        if CommentService().has_spam_commented(user, obj):
            raise Throttled(detail="لطفاً کمی صبر کنید و دوباره تلاش کنید.")

        attrs["parent"] = self._get_parent(attrs.get("parent_id"), obj)

        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        return CommentService(user=user).create(
            content_object=validated_data["content_object"],
            user=user,
            comment=validated_data["comment"],
            parent=validated_data["parent"],
        )

    @staticmethod
    def _resolve(key, oid):
        app_label, model_name = COMMENTABLE[key]
        try:
            model = apps.get_model(app_label, model_name)
        except LookupError:
            return None

        for field in ("slug", "uuid", "pk"):
            obj = model.objects.filter(**{field: oid}).first()
            if obj:
                return obj
        return None

    @staticmethod
    def _get_parent(parent_id, obj):
        if not parent_id:
            return None

        ct = ContentType.objects.get_for_model(obj)
        return Comment.objects.filter(
            id=parent_id,
            content_type=ct,
            object_id=obj.pk,
            is_approved=True,
            parent__isnull=True,
        ).first()

