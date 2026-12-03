from django.urls import include, path
from rest_framework import routers
from apps.core.api.views import TagViewSet

router = routers.DefaultRouter()
router.register(r"tags", TagViewSet, basename="tag")
# router.register("provinces", ProvinceViewSet, basename="provinces")

urlpatterns = [
    path("", include(router.urls)),
   
#    path("comments/", CommentCreateAPIView.as_view(), name="comment_create"),
#     path("bookmarks/toggle/", BookmarkToggleAPIView.as_view(), name="bookmark_toggle"),
#     path(
#         "province/cities/",
#         CitiesByProvinceAPIView.as_view(),
#         name="get_cities_of_province",
#     ),
]
