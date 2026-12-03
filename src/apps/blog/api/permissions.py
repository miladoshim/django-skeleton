from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdminOrReadOnly(BasePermission):
    """خواندن برای همه، نوشتن فقط برای ادمین."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.is_staff


class IsAuthorOrAdminOrReadOnly(BasePermission):
    """
    - خواندن: همه
    - ساخت: کاربر لاگین‌شده
    - ویرایش/حذف: نویسنده یا ادمین
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.is_staff:
            return True

        author = getattr(obj, "author", None) or getattr(obj, "user", None)
        return author == request.user