from django.shortcuts import redirect
from django.contrib.auth.mixins import AccessMixin


class AnonymousRequiredMixin(AccessMixin):
    redirect_url = "apps.pages:home_view"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(self.redirect_url)
        return super().dispatch(request, *args, **kwargs)

    