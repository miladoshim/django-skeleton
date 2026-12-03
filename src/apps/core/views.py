from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.views.generic import TemplateView
from django.contrib.contenttypes.models import ContentType
from apps.blog.models import Post
from .forms import CommentReplyCreateForm


def error404_handler(request, *args, **kwargs):
    return render(request, "errors/404.html", {})


def error500_handler(request, *args, **kwargs):
    return render(request, "errors/500.html", {})


# @login_required
# def bookmarks_toggle(request, content_type_id, object_id):
#     content_type = get_object_or_404(ContentType, id=content_type_id)
#     model_class = content_type.model_class()
#     obj = get_object_or_404(model_class, id=object_id)

#     is_bookmarked = BookmarkService.toggle(request.user, obj)

#     if is_bookmarked:
#         messages.success(request, "به بوکمارک‌های شما اضافه شد ✅")
#     else:
#         messages.info(request, "از بوکمارک‌های شما حذف شد")

#     return HttpResponseRedirect(request.META.get("HTTP_REFERER", "home"))


# @login_required
# def bookmarks_remove(request, bookmark_id):
#     """حذف بوکمارک از صفحه لیست"""
#     bookmark = get_object_or_404(Bookmark, id=bookmark_id, user=request.user)
#     bookmark.delete()
#     messages.success(request, "از بوکمارک‌ها حذف شد")
#     return redirect("bookmark:list")


# def newsletter_subscribe(request):
#     if request.method == "POST":
#         form = NewsletterSubscriberForm(request.POST)
#         if form.is_valid():
#             subscriber = form.save()
#             context = {"subscriber": subscriber}
#             # send thanks email with gift to subscriber

#             return render(request, "index.html", context)
#     else:
#         form = NewsletterSubscriberForm()
#     return render(request, "index.html", {"form": form})


# # @require_POST
# def comment_reply(request, *args, **kwargs):
#     object_id = kwargs.get("object_id")
#     object_type = kwargs.get("object_type")
#     object_ = None

#     if object_type == "a":
#         object_ = get_object_or_404(Post, id=object_id)
#     else:
#         return HttpResponse("model not found")

#     if request.method == "POST":
#         form = CommentReplyCreateForm(request.POST)
#         if form.is_valid():
#             reply = form.data.get("reply")
#             pid = form.data.get("pid")
#             parent = get_object_or_404(Comment, id=pid)
#             Comment.objects.create(
#                 user=request.user,
#                 comment=reply,
#                 parent=parent,
#                 content_object=object_,
#             )
#             messages.success(
#                 request, "پاسخ شما ثبت شد بعد از تایید مدیریت نمایش داده می شود."
#             )
#             return HttpResponseRedirect(object_.get_absolute_url())
#         else:
#             print(form.errors.as_data())
#             messages.error(request, "خطا در ثبت دیدگاه")
#             return HttpResponseRedirect(object_.get_absolute_url())


class RobotsTxtView(TemplateView):
    template_name = "robots.txt"
from django.contrib import messages
from django.views import View
from django.apps import apps
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.generic import TemplateView
from .forms import CommentCreateForm
from .services.comment_service import CommentService


class BaseFormView(View):
    template_name: str = ""
    form_class = None
    extra_context: dict | None = None    
    
    def get_extra_context(self):
        return self.extra_context or {}

    def render(self, request, form, **extra):
        context = {'form':form, **self.get_extra_context(), **extra}
        return render(request, self.template_name, context)

    def form_errors_to_messages(self, request, form):
        for field, errors in form.errors.items():
            label = "" if field == "__all__" else (form.fields[field].label or field)
            for error in errors:
                messages.error(request, f"{label}: {error}" if label else error)

    def handle_invalid_form(self, request, form, **extra):
        self.form_errors_to_messages(request, form)
        return self.render(request, form, **extra)


COMMENTABLE = {
    "course": ("academy", "Course"),
    "episode": ("academy", "Episode"),
    "post": ("blog", "Post"),
    "book": ("library", "Book"),
}


class CommentCreateView(LoginRequiredMixin, View):
    """ثبت کامنت برای هر مدل commentable."""

    login_url = "apps.accounts:login_view"

    def post(self, request, *args, **kwargs):
        obj = self._resolve(request)
        if obj is None:
            return self._fail(request, "محتوا یافت نشد.")

        form = CommentCreateForm(request.POST)
        if not form.is_valid():
            return self._fail(request, "متن دیدگاه معتبر نیست.")

        service = CommentService(user=request.user)

        if service.has_spam_commented(user=request.user, obj=obj):
            return self._fail(request, "لطفاً کمی صبر کنید و دوباره تلاش کنید.")

        parent = self._get_parent(service, request.POST.get("parent_id"))
        if request.POST.get("parent_id") and parent is None:
            return self._fail(request, "پاسخ مورد نظر یافت نشد.")

        service.create(
            content_object=obj,
            user=request.user,
            comment=form.cleaned_data["comment"],
            parent=parent,
        )
        return self._ok(request, obj)

    @staticmethod
    def _resolve(request):
        key = request.POST.get("content_type")
        oid = request.POST.get("object_id")
        if not (key and oid and key in COMMENTABLE):
            return None

        app_label, model_name = COMMENTABLE[key]
        model = apps.get_model(app_label, model_name)

        for field in ("slug", "uuid", "pk"):
            obj = model.objects.filter(**{field: oid}).first()
            if obj:
                return obj
            return None

    @staticmethod
    def _get_parent(service, parent_id):
        if not parent_id:
            return None
        return service.model.objects.filter(id=parent_id, is_approved=True).first()

    @staticmethod
    def _ok(request, obj):
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"ok": True})
        messages.success(
            request, "دیدگاه ثبت شد بعد از تایید مدیریت نمایش داده می شود."
        )
        return redirect(obj.get_absolute_url())

    @staticmethod
    def _fail(request, message):
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"ok": False, "message": message}, status=400)
        messages.error(request, message)
        return redirect(request.META.get("HTTP_REFERER", "/"))


def error404_handler(request, *args, **kwargs):
    return render(request, "errors/404.html", {})


def error500_handler(request, *args, **kwargs):
    return render(request, "errors/500.html", {})


class RobotsTxtView(TemplateView):
    template_name = "robots.txt"