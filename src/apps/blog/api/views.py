from django.http import Http404
from rest_framework import status, viewsets
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from apps.core.services.comment_service import CommentService
from apps.core.api.serializers import CommentSerializer
from apps.accounts.services.bookmark_services import BookmarkService
from .serializers import (
    CategorySerializer,
    PostDetailSerializer,
    PostListSerializer,
    TagSerializer,
)
from ..services.post_service import PostService
from ..services.category_service import CategoryService
from ..services.tag_service import TagService
from .permissions import IsAdminOrReadOnly


class PostViewSet(
    ListModelMixin,
    RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    lookup_field = "slug"

    def get_serializer_class(self):
        return PostDetailSerializer if self.action == "retrieve" else PostListSerializer

    def get_queryset(self):
        return PostService(
            user=self.request.user,
            request=self.request,
        ).filter(self.request.query_params.dict())

    def get_object(self):
        post = PostService(request=self.request).get_by_slug(
            self.kwargs["slug"],
            count_view=(self.action == "retrieve"),
        )
        if not post:
            raise Http404
        return post

    @action(detail=True, methods=["get"])
    def related(self, request, slug=None):
        qs = PostService().related(self.get_object())
        return Response(PostListSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"])
    def comments(self, request, slug=None):
        qs = CommentService().for_object(self.get_object())
        return Response(CommentSerializer(qs, many=True).data)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def bookmark_status(self, request, slug=None):
        post = self.get_object()
        return Response(
            {
                "is_bookmarked": BookmarkService().is_bookmarked(request.user, post),
            }
        )


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CategorySerializer
    lookup_field = "slug"

    def get_queryset(self):
        return CategoryService().with_count()


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer
    lookup_field = "slug"
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_staff:
            return TagService().get_queryset()
        return TagService().popular(limit=50)