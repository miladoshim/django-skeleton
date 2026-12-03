# import json
# import hashlib
# from typing import Any
# from django import template
# from django.conf import settings
# from django.urls import NoReverseMatch, reverse
# from django.utils.safestring import mark_safe
# from jalali_date import datetime2jalali
# from persiantools.jdatetime import JalaliDate

# from apps.core.services.bookmark_service import BookmarkService
# from apps.core.services.like_service import LikeService

# register = template.Library()


# @register.simple_tag(takes_context=True)
# def active(context, pattern_or_urlname, *args):
#     try:
#         pattern = reverse(pattern_or_urlname, args=args)
#     except NoReverseMatch:
#         pattern = pattern_or_urlname
#     path = context["request"].path
#     if path == pattern:
#         return "active"
#     return ""


# @register.filter
# def selected(value, arg):
#     if str(value) == str(arg):
#         return "selected"
#     return ""


# @register.filter("jalali")
# def jalali(value):
#     return datetime2jalali(value).strftime("%y/%m/%d _ %H:%M:%S")


# @register.filter(name="custom_date")
# def custom_date(value, arg="%c"):
#     return JalaliDate(value, locale=("fa")).strftime("%c")


# @register.filter
# def disabled_attributes(user):
#     if user.meta.email_verified_at:
#         return "disabled readonly=readonly"
#     return ""


# # {{ my_date|custom_date:"d F Y" }}


# @register.simple_tag
# def settings_value(name):
#     return mark_safe(getattr(settings, name, ""))


# @register.filter
# def json_dumps(value: Any) -> str:
#     return json.dumps(value, indent=2, sort_keys=True)


# @register.filter
# def md5(value):
#     return hashlib.md5(value.encode("utf-8")).hexdigest()


# @register.filter
# def format_price(value):
#     try:
#         value = int(value)
#         return f"{value:,}".replace(",", "٬")
#     except (ValueError, TypeError):
#         return value


# @register.filter
# def is_liked(obj, user):
#     if not user.is_authenticated:
#         return False
#     return LikeService(user).is_liked(obj)


# @register.filter
# def is_bookmarked(obj, user):
#     if not user.is_authenticated:
#         return False
#     return BookmarkService(user).is_bookmarked(obj)


# @register.simple_tag
# def like_count(obj):
#     return obj.likes_count


# @register.simple_tag
# def bookmark_count(obj):
#     return obj.bookmarks_count


# import hashlib
# import json
# from typing import Any
# from django import template
# from django.conf import settings
# from django.urls import NoReverseMatch, reverse
# from django.utils.safestring import mark_safe
# from jalali_date import datetime2jalali
# from persiantools.jdatetime import JalaliDate

# register = template.Library()


# @register.filter
# def attr(obj, path):
#     """دسترسی به attribute با dotted path."""
#     if obj is None or not path:
#         return None
#     for part in str(path).split("."):
#         try:
#             obj = getattr(obj, part, None)
#         except (AttributeError, TypeError):
#             return None
#         if obj is None:
#             return None
#         if callable(obj):
#             obj = obj()
#             return obj


# @register.simple_tag(takes_context=True)
# def querystring(context, **kwargs):
#     request = context["request"]
#     updated = request.GET.copy()

#     for k, v in kwargs.items():
#         if v is None:
#             updated.pop(k, None)
#         else:
#             updated[k] = v

#             return updated.urlencode()


# @register.simple_tag(takes_context=True)
# def query_replace(context, **kwargs):
#     query = context["request"].GET.copy()
#     for key, value in kwargs.items():
#         if value is None:
#             query.pop(key, None)
#         else:
#             query[key] = value
#             return query.urlencode()


# @register.simple_tag(takes_context=True)
# def active(context, pattern_or_urlname):
#     try:
#         pattern = reverse(pattern_or_urlname)
#     except NoReverseMatch:
#         pattern = pattern_or_urlname
#         path = context["request"].path
#         if path == pattern:
#             return "active"
#         return ""


# @register.simple_tag(takes_context=True)
# def plan_is_preferred(context, is_preferred):
#     if is_preferred is True:
#         return "goold"
#     else:
#         return "gold"


# @register.simple_tag(takes_context=True)
# def plan_btn_is_preferred(context, is_preferred):
#     if is_preferred is True:
#         return "btn-is-preferred"
#     else:
#         return "btn-is-not-preferred"


# @register.filter("jalali")
# def jalali(value):
#     return datetime2jalali(value).strftime("%y/%m/%d _ %H:%M:%S")


# @register.filter(name="custom_date")
# def custom_date(value, arg="%c"):
#     return JalaliDate(value, locale=("fa")).strftime("%c")


# @register.simple_tag(takes_context=True)
# def query_set(context, key, value):
#     query = context["request"].GET.copy()
#     current = query.get(key, "")

#     items = [x for x in current.split(",") if x]
#     value = str(value)

#     if value in items:
#         items.remove(value)
#     else:
#         items.append(value)

#         if items:
#             query[key] = ",".join(items)
#         else:
#             query.pop(key, None)

#             return query.urlencode()


# @register.simple_tag(takes_context=True)
# def query_has(context, key, value):
#     current = context["request"].GET.get(key, "")
#     return str(value) in [x for x in current.split(",") if x]


# @register.simple_tag(takes_context=True)
# def is_filtered(context, key, value):
#     current = context["request"].GET.get(key, "")
#     return str(value) in [x for x in current.split(",") if x]


# @register.simple_tag
# def settings_value(name):
#     return mark_safe(getattr(settings, name, ""))


# @register.simple_tag
# def chip_label(key, value):
#     labels = {
#         "q": f"جستجو: {value}",
#         "in_stock": "فقط موجود",
#         "has_discount": "فقط تخفیف‌دار",
#         "min_price": f"از {value}",
#         "max_price": f"تا {value}",
#         "ordering": "",
#     }
#     return labels.get(key, "")


# @register.simple_tag
# def find_by_slug(items, slug, attr="title"):
#     for item in items:
#         if getattr(item, "slug", None) == slug:
#             return getattr(item, attr, slug)
#     return slug


# @register.filter
# def plan_css_class(value):
#     plan_class_map = {
#         "A": "goold",
#         "B": "gold",
#     }
#     user_plan = str(value).upper()
#     return plan_class_map.get(user_plan)


# @register.filter
# def json_dumps(value: Any) -> str:
#     return json.dumps(value, indent=2, sort_keys=True)


# @register.filter
# def md5(value):
#     return hashlib.md5(value.encode("utf-8")).hexdigest()


# @register.filter
# def multiply(value, arg):
#     try:
#         return float(value) * float(arg)
#     except (ValueError, TypeError):
#         return 0.0


# @register.filter
# def format_price(value):
#     try:
#         value = int(value)
#         return f"{value:,}".replace(",", "٬")
#     except (ValueError, TypeError):
#         return value


#     # @register.simple_tag(takes_context=True)
#     # def is_bookmarked_tag(context, obj):
#     #     request = context.get("request")
#     #     if not request or not request.user.is_authenticated:
#     #         return False
#     #     return is_bookmarked(request.user, obj)


#     # @register.simple_tag(takes_context=True)
#     # def webp(context, img_url):
#     #     static_path = settings.STATIC_URL + img_url

#     #     try:
#     #         request = context["request"]

#     #         if "image/webp" in request.META.get("HTTP_ACCEPT", ""):
#     #             webp_static_path = settings.STATIC_URL + img_url.rsplit(".", 1)[0] + ".webp"

#     #             web_file_path = os.path.join(
#     #                 settings.APPS_DIR, "static", img_url.rsplit(".", 1)[0] + ".webp"
#     #             )
#     #             if os.path.exists(web_file_path):
#     #                 return web_file_path
#     #             else:
#     #                 convert_to_webp(os.path.join(settings.APPS_DIR, "static", img_url))
#     #                 return webp_static_path
#     #     except KeyError:
#     #         return static_path


#     # @register.inclusion_tag('comment/comment/comments.html')
#     # def render_comments(request, obj, settings_slug):
#     #     context = {
#     #         'object': obj,
#     #         'request': request,
#     #         'settings': CommentSettings.objects.get(slug=settings_slug),
#     #         'object_info': {
#     #             'app_name': type(obj)._meta.app_label,
#     #             'model_name': type(obj).__name__,
#     #             'content_type': ContentType.objects.get_for_model(obj),
#     #             'object_id': obj.id
#     #         }
#     #     }
#     #     return context