import logging

from apps.accounts.services.session_service import SessionService
from apps.financial.services.wallet_service import WalletService
from utils.logger import logger
import os
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (
    DetailView,
    FormView,
    TemplateView,
)
from azbankgateways import (
    default_settings as settings,
)
from azbankgateways import (
    models as bank_models,
)
from apps.accounts.services.follow_service import FollowService
from apps.financial.services.payment_service import PaymentService
from apps.financial.models import (
    Payment,
    PaymentFor,
    WalletTransaction,
)
from apps.accounts.forms import (
    ChangePasswordForm,
    UserAccountEditForm,
)
from apps.accounts.models import (
    User,
)

####### Start Dashboard #############

logger = logging.getLogger(__name__)

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return context


class ProfileEditView(LoginRequiredMixin, BaseFormView):
    template_name = "accounts/setting.html"
    success_url = reverse_lazy("apps.accounts:dashboard_setting")
    form_class = UserAccountEditForm

    def get_extra_context(self):
        return {
            "page_title": "ویرایش حساب کاربری",
            "breadcrumb": make_breadcrumb(
                ("حساب کاربری", "apps.accounts:dashboard_index"),
            ),
        }

    def get(self, request):
        form = self.form_class(
            user=request.user, initial=self._initial_data(request.user)
        )
        return self.render(request=request, form=form)

    def post(self, request):
        form = self.form_class(request.POST, request.FILES, user=request.user)
        if not form.is_valid():
            return self.handle_invalid_form(request, form)

        ok, msg = AccountService().update_profile(
            request.user, cleaned_data=form.cleaned_data
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form)

        messages.success(request, msg)
        return self.render(
            request, self.form_class(user=request.user, initial=form.cleaned_data)
        )

    @staticmethod
    def _initial_data(user) -> dict:
        profile = user.profile
        return {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "mobile": user.mobile,
            "bio": profile.bio,
            "gender": profile.gender,
            "site": profile.site,
            "instagram": profile.instagram,
        }
        
class DashboardSettingView(LoginRequiredMixin, View):

    template_name = "accounts/setting.html"
    form_class = UserAccountEditForm
    success_url = reverse_lazy("apps.accounts:dashboard_setting")

    def get(self, request):
        return render(
            request,
            self.template_name,
            {"user": request.user},
        )

    @transaction.atomic
    def post(self, request):
        form = self.form_class(
            data=request.POST,
            files=request.FILES,
            user=request.user,
        )

        if form.is_valid():
            user = request.user
            user.username = form.cleaned_data["username"]
            user.first_name = form.cleaned_data["first_name"]
            user.last_name = form.cleaned_data["last_name"]
            user.email = form.cleaned_data["email"]

            form_mobile = form.cleaned_data["mobile"]
            if user.mobile == form_mobile:
                pass
            elif User.objects.filter(mobile=form_mobile).exists():
                messages.info(request, f"کاربری با شماره {form_mobile} وجود دارد.")
            else:
                user.mobile = form_mobile
                user.meta.mobile_verified_at = None
            user.save()

            user.profile.bio = form.cleaned_data["bio"]
            user.profile.short_bio = form.cleaned_data["short_bio"]
            user.profile.birthday_year = form.cleaned_data["birthday_year"]
            user.profile.birthday_month = form.cleaned_data["birthday_month"]
            user.profile.birthday_day = form.cleaned_data["birthday_day"]

            avatar = form.cleaned_data.get("avatar")
            if avatar:
                self._save_avatar(user, avatar)
                user.profile.avatar = avatar

            user.profile.save()

            messages.success(request, "پروفایل با موفقیت ویرایش شد.")
            return HttpResponseRedirect(self.success_url)

        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f"{field} - {error}")

        return HttpResponseRedirect(self.success_url)

    def _save_avatar(self, user, avatar):

        if user.profile.avatar and user.profile.avatar != avatar:
            self._delete_old_avatar(user.profile.avatar.path)

        user.profile.avatar = avatar
        user.profile.save()

    def _delete_old_avatar(self, path):
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass


class DashboardChangePasswordView(LoginRequiredMixin, FormView):
    template_name = "accounts/change_password.html"
    form_class = ChangePasswordForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["password_form"] = self.get_form()
        return context

    def form_valid(self, form):
        user = self.request.user

        if not user.check_password(form.cleaned_data["old_password"]):
            messages.error(self.request, "رمز عبور فعلی شما درست نیست")
            return self.form_invalid(form)

        user.set_password(form.cleaned_data["password"])
        user.save()

        messages.success(self.request, "رمز عبور شما با موفقیت تغییر کرد")
        return HttpResponseRedirect(
            reverse(
                "apps.accounts:dashboard_setting_password",
            )
        )

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                messages.error(self.request, f"{field} - {error}")
        return super().form_invalid(form)


class UserProfileView(DetailView):
    model = User
    template_name = "accounts/profile.html"
    context_object_name = "profile"

    def get_object(self, queryset=None):
        return get_object_or_404(
            User.objects.select_related("meta"),
            username=self.kwargs.get("username"),
            is_active=True,
        )

    def get_context_data(self, **kwargs):
        profile = self.object
        return {
            **super().get_context_data(**kwargs),
            "is_own_profile": self.request.user == profile,
        }


class UserProfilePostsView(View):
    template_name = "accounts/profile/posts.html"

    def get(self, request, username):
        user = get_object_or_404(User, username=username, is_active=True)

        return render(
            request, self.template_name, {"posts": user.posts, "profile": user}
        )


class UserProfileFollowersView(View):
    template_name = "accounts/profile/followers.html"

    def get(self, request, username):
        user = get_object_or_404(User, username=username)
        service = FollowService(request.user)
        result = service.get_followers(user.id)

        return render(
            request,
            self.template_name,
            {"followers": result, "profile": user},
        )


class UserProfileFollowingView(View):
    template_name = "accounts/profile/following.html"

    def get(self, request, username):
        user = get_object_or_404(User, username=username)
        service = FollowService(request.user)
        result = service.get_following(user.id)

        return render(
            request,
            self.template_name,
            {"following": result, "profile": user},
        )


class ToggleFollowView(LoginRequiredMixin, View):
    def post(self, request, uuid):
        result = FollowService(request.user).toggle_follow(uuid)

        if result["success"]:
            messages.success(request, result["message"])
        else:
            messages.error(request, result["message"])

        return redirect(request.META.get("HTTP_REFERER", "/"))


class WalletChargeView(LoginRequiredMixin, View):
    login_url = "apps.accounts:login_classic"

    def post(self, request):
        amount = int(request.POST.get("amount"))
        service = WalletService(request.user)
        result = service.validate_for_charge(amount)

        if result["success"]:
            callback_url = "apps.accounts:dashboard_financial_wallet_charge_callback"

            return PaymentService(
                request=request,
                amount=amount,
                payment_for=PaymentFor.WALLET_CHARGE,
                callback_url=callback_url,
            ).go_to_gateway()
        else:
            messages.error(request, result["message"])
            return redirect("apps.accounts:dashboard_financial")


class WalletChargeCallbackView(LoginRequiredMixin, View):
    login_url = "apps.accounts:login_classic"
    template_name = "financial/payment_result.html"

    def get(self, request):
        tracking_code = request.GET.get(settings.TRACKING_CODE_QUERY_PARAM)

        service = WalletService(request.user)
        result = service.process_callback(tracking_code)

        if result["success"]:
            return render(
                request,
                "financial/payment_result.html",
                {
                    "success": result["success"],
                    "message": result["message"],
                    "tc": result.get("tracking_code", tracking_code),
                    "btn_url": "apps.accounts:dashboard_financial",
                    "btn_title": "رفتن به کیف پول",
                },
            )
        else:
            return render(
                request,
                "financial/payment_result.html",
                {
                    "success": False,
                    "message": result["message"],
                    "tc": result.get("tracking_code", tracking_code),
                    "btn_url": "apps.accounts:dashboard_financial",
                    "btn_title": "رفتن به کیف پول",
                },
            )


class DashboardActiveSessionsView(LoginRequiredMixin, View):
    template_name = "accounts/sessions.html"

    def get(self, request):
        service = SessionService(request.user)
        sessions = service.get_sessions()
        formatted = service.format(sessions)

        return render(request, self.template_name, {"sessions": formatted})


class DashboardTerminateSessionView(LoginRequiredMixin, View):
    def post(self, request, session_id):
        result = SessionService(request.user).terminate(session_id)

        if result["success"]:
            messages.success(request, result["message"])
        else:
            messages.error(request, result["message"])
        return redirect("apps.accounts:dashboard_sessions")


class TerminateAllSessionsView(LoginRequiredMixin, View):
    def post(self, request):
        result = SessionService(request.user).terminate_all(request.session.session_key)
        messages.success(request, result["message"])
        return redirect("apps.accounts:sessions")


# class CommentListView(LoginRequiredMixin, ListView):
#     context_object_name = "comments"
#     paginate_by = 24
#     template_name = "accounts/comments.html"

#     def get_queryset(self):
#         return Comment.objects.filter(user=self.request.user)
