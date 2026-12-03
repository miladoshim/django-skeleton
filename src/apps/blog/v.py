from django.http import Http404
from django.views import View
from django.shortcuts import render
from django_filters.views import FilterView
from apps.core.services.comment_service import CommentService
from apps.core.utils.breadcrumb import make_breadcrumb
from apps.accounts.services.bookmark_services import BookmarkService
from .services.post_service import PostService
from .services.category_service import CategoryService
from .filters import PostFilter


class PostListView(FilterView):
    template_name = "blog/post_list.html"
    context_object_name = "posts"
    paginate_by = 24
    filterset_class = PostFilter

    def get_queryset(self):
        return PostService(user=self.request.user, request=self.request).published()

    def get_context_data(self, **kwargs):
        post_service = PostService()
        return {
            **super().get_context_data(**kwargs),
            "post_count": post_service.published_count(),
            "categories": CategoryService().with_count(),
        }


class PostDetailView(View):
    template_name = "blog/post_detail.html"

    def get(self, request, slug, *args, **kwargs):
        post = PostService(request=request).get_by_slug(slug, hit=True)
        if not post:
            raise Http404

        return render(
            request,
            self.template_name,
            {
                "post": post,
                "comments": CommentService().for_object(post),
                "related": PostService().related(post),
                "comment_content_type": "post",
                "comment_object": post,
                "is_bookmarked": BookmarkService().is_bookmarked(request.user, post),
                "breadcrumb_items": make_breadcrumb(
                    ("وبلاگ", "apps.blog:post_list"),
                ),
            },
        )