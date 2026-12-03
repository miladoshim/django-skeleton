import logging
from django.apps import apps
from django.db.models import Q
from rest_framework import status
from rest_framework.response import Response
from rest_framework.permissions import (
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
    AllowAny,
)
from rest_framework.views import APIView
from rest_framework.mixins import ListModelMixin
from rest_framework.viewsets import ReadOnlyModelViewSet, GenericViewSet
from iranian_cities.models import Province, City
from taggit.models import Tag
from taggit.serializers import TaggitSerializer
from apps.core.api.serializers import ProvinceSerializer
from apps.pages.models import CocoonedTeam, CustomerComment
from apps.api.renderers import CommonRenderer
from apps.pages.models import ContactSubject, Faq, FaqGroup
from apps.pages.serializers import (
    ContactSubjectSerializer,
    FaqGroupSerializer,
    FaqSerializer,
)
from apps.pages.serializers import (
    CocoonedTeamSerializer,
    CustomerCommentSerializer,
)
from .serializers import (
    BookmarkToggleSerializer,
    CommentCreateSerializer,
    CommentSerializer,
    TestimonialSerializer,
)
from ...accounts.services.bookmark_services import BookmarkService
from ..services.testimonial_service import TestimonialService
from ..models import Testimonial

logger = logging.getLogger(__name__)

BOOKMARKABLE = {
    "course": ("academy", "Course"),
    "episode": ("academy", "Episode"),
    "post": ("blog", "Post"),
    "product": ("shop", "Product"),
    "book": ("library", "Book"),
}


class BookmarkToggleAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = BookmarkToggleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        obj = self._resolve(
            serializer.validated_data["content_type"],
            serializer.validated_data["object_id"],
        )
        if not obj:
            return Response(
                {"detail": "محتوا یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        bookmarked = BookmarkService().toggle(request.user, obj)
        return Response(
            {
                "bookmarked": bookmarked,
                "message": "اضافه شد." if bookmarked else "حذف شد.",
            }
        )

    @staticmethod
    def _resolve(key, oid):
        app_label, model_name = BOOKMARKABLE[key]
        model = apps.get_model(app_label, model_name)
        for field in ("slug", "uuid", "pk"):
            obj = model.objects.filter(**{field: oid}).first()
            if obj:
                return obj
        return None


class TagViewSet(ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TaggitSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class ProvinceViewSet(ReadOnlyModelViewSet):
    """
    Return a list of all provinces
    """

    queryset = Province.objects.all()
    serializer_class = ProvinceSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

class ContactSubjectViewSet(ReadOnlyModelViewSet):
    """
    Return a list of all contact us subjects
    """

    queryset = ContactSubject.objects.all()
    serializer_class = ContactSubjectSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CitiesByProvinceAPIView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        province_id = request.data.get("province_id")
        if not province_id:
            return Response(
                {"error": "province_id required", "data": []},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            pid = int(province_id)
        except (TypeError, ValueError):
            return Response(
                {"error": "province_id معتبر نیست", "data": []},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cities = list(
            City.objects.filter(Q(province_id=pid) | Q(county__province_id=pid))
            .values("id", "name")
            .distinct()
            .order_by("name")
        )

        return Response(cities)


class FaqGroupViewSet(ReadOnlyModelViewSet):
    """
    Return a list of all faqs groups
    """

    queryset = FaqGroup.objects.all()
    serializer_class = FaqGroupSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    renderer_classes = [CommonRenderer]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class FaqViewSet(ReadOnlyModelViewSet):
    """
    Return a list of all faqs
    """

    queryset = Faq.objects.all()
    serializer_class = FaqSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    renderer_classes = [CommonRenderer]

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class CommentCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = CommentCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        comment = serializer.save()

        return Response(
            CommentSerializer(comment).data,
            status=status.HTTP_201_CREATED,
        )

