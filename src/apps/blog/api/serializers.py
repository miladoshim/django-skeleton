from rest_framework import serializers
from taggit.models import Tag
from ..models import Category, Post


class CategorySerializer(serializers.ModelSerializer):
    posts_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "posts_count")


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ("id", "name", "slug")


class PostListSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField()
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    url = serializers.CharField(source="get_absolute_url", read_only=True)

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "category",
            "title",
            "slug",
            "short_description",
            "body",
            "tags",
            "updated_at",
            "created_at",
            'url',
        )


class PostDetailSerializer(PostListSerializer):
    body = serializers.CharField()
    comments_count = serializers.SerializerMethodField()

    class Meta(PostListSerializer.Meta):
        fields = PostListSerializer.Meta.fields + ("body", "comments_count")

    def get_comments_count(self, obj) -> int:
        return obj.comments.filter(is_approved=True).count()