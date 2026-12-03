import datetime
import uuid
import logging
from django.contrib.auth import login
from django.contrib.auth import logout as django_logout
from django.shortcuts import redirect, render
from django.conf import settings
from django.urls import reverse, reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views import View
from django.contrib import messages
from django.views.generic import FormView
from django.views.generic.edit import BaseFormView
from django.utils.http import url_has_allowed_host_and_scheme
from apps.accounts.forms import (
    ClassicLoginForm,
    UserEmailRegisterForm,
    UserOtpCompleteForm,
    UserOtpForm,
    UserOtpVerifyForm,
    UserLoginForm,
    ResetPasswordMobileForm,
)
from apps.accounts.services.auth_service import AuthService
from apps.accounts.services.social_auth_service import SocialAuthService
from apps.accounts.models import SocialAccount
from utils.helpers import get_client_ip
from ..mixins import AnonymousRequiredMixin

logger = logging.getLogger(__name__)


class UserClassicRegisterView(AnonymousRequiredMixin, FormView):
    template_name = "registration/register.html"
    form_class = UserEmailRegisterForm
    success_url = reverse_lazy("apps.accounts:login_classic")

    def form_valid(self, form):
        first_name = form.cleaned_data.get("first_name")
        last_name = form.cleaned_data.get("last_name")
        email = form.cleaned_data.get("email")
        password = form.cleaned_data.get("password")

        result = AuthService(request=self.request).register(
            first_name,
            last_name,
            email,
            password,
        )

        if result is None:
            messages.error(self.request, "خطای ناشناخته. لطفا دوباره تلاش کنید.")
            return redirect(reverse_lazy("apps.accounts:register_classic"))

        if result.get("success"):
            messages.success(self.request, result["message"])
            return redirect(self.success_url)
        else:
            messages.error(self.request, result["message"])
            return redirect(reverse_lazy("apps.accounts:register_classic"))

    def form_invalid(self, form):

        if form.non_field_errors():
            for error in form.non_field_errors():
                messages.error(self.request, error)

        for field_name, errors in form.errors.items():
            for error in errors:
                field_label = (
                    form.fields[field_name].label
                    if field_name in form.fields
                    else field_name
                )
                messages.error(self.request, f"{field_label}: {error}")

        return super().form_invalid(form)


class EmailVerificationView(View):
    success_url = reverse_lazy("apps.accounts:login_classic")

    def get(self, request, uid, token):
        result = AuthService(self.request).verify_email(uid, token)
        if result:
            messages.success(request, "ایمیل شما تایید شد, لطفا وارد شوید.")
            return redirect(self.success_url)

        messages.error(request, "خطا در تایید ایمیل")
        return redirect(self.success_url)


class UserClassicLoginView(AnonymousRequiredMixin, FormView):
    template_name = "registration/login.html"
    success_url = reverse_lazy("apps.pages:home_view")
    form_class = ClassicLoginForm

    def form_valid(self, form):
        identifier = form.cleaned_data.get("identifier")
        password = form.cleaned_data.get("password")

        service = AuthService(request=self.request)
        result = service.login(identifier, password)

        if result["success"]:
            if not self.request.user.is_authenticated:
                messages.error(self.request, "خطا در ورود")
                return redirect(reverse("apps.accounts:login_classic"))

            messages.success(self.request, "خوش آمدید!")
            return redirect(reverse("apps.pages:home_view"))

        messages.error(self.request, result["error"])
        return redirect(reverse("apps.accounts:login_classic"))

    def form_invalid(self, form):

        if form.non_field_errors():
            for error in form.non_field_errors():
                messages.error(self.request, error)

        for field_name, errors in form.errors.items():
            for error in errors:
                field_label = (
                    form.fields[field_name].label
                    if field_name in form.fields
                    else field_name
                )
                messages.error(self.request, f"{field_label}: {error}")

        return super().form_invalid(form)


class RegisterOTPView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/register_otp.html"
    form_class = UserOtpForm

    def get(self, request):
        return self.render(request, self.form_class())

    def post(self, request):
        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(request, form)

        ok, msg, data = AuthService().initiate_registration(
            mobile=form.cleaned_data["mobile"],
            ip_address=get_client_ip(request),
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form)

        request.session["reg_mobile"] = form.cleaned_data["mobile"]
        request.session["reg_request_id"] = data["request_id"]

        messages.success(request, msg)
        return redirect(
            "apps.accounts:register_otp_verify_view",
            mobile=form.cleaned_data["mobile"],
            reqid=data["request_id"],
        )


class RegisterOTPVerifyView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/register_otp_verify.html"
    form_class = UserOtpVerifyForm

    def dispatch(self, request, *args, **kwargs):
        if (
            "reg_mobile" not in request.session
            or "reg_request_id" not in request.session
        ):
            messages.error(request, "لطفاً از مرحله اول شروع کنید.")
            return redirect("apps.accounts:register_view")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, mobile, reqid):
        return self.render(request, self.form_class(), mobile=mobile, request_id=reqid)

    def post(self, request, mobile, reqid):
        if request.session.get("reg_mobile") != mobile:
            messages.error(request, "اطلاعات نامعتبر است.")
            return redirect("apps.accounts:register_view")

        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(
                request,
                form,
                mobile=mobile,
                request_id=reqid,
            )

        request_id = request.session.get("reg_request_id")
        if not request_id:
            messages.error(request, "لطفاً از مرحله اول شروع کنید.")
            return redirect("apps.accounts:register_view")

        ok, msg = AuthService().verify_registration(
            mobile=mobile,
            code=form.cleaned_data["code"],
            request_id=request_id,
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form, mobile=mobile, request_id=reqid)

        request.session["reg_code"] = form.cleaned_data["code"]
        messages.success(request, msg)
        return redirect(
            "apps.accounts:register_otp_complete_view",
            mobile=mobile,
            reqid=reqid,
        )


class RegisterOTPCompleteView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/register_otp_complete.html"
    form_class = UserOtpCompleteForm

    def dispatch(self, request, *args, **kwargs):
        required = ("reg_mobile", "reg_request_id", "reg_code")
        if not all(k in request.session for k in required):
            messages.error(request, "لطفاً از مرحله اول شروع کنید.")
            return redirect("apps.accounts:register_view")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, mobile, reqid):
        form = self.form_class(initial={"code": request.session["reg_code"]})
        return self.render(request, form, mobile=mobile, request_id=reqid)

    def post(self, request, mobile, reqid):
        if request.session.get("reg_mobile") != mobile:
            messages.error(request, "اطلاعات نامعتبر است.")
            return redirect("apps.accounts:register_view")

        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(
                request,
                form,
                mobile=mobile,
                request_id=reqid,
            )

        code = request.session.get("reg_code")
        if not code:
            messages.error(request, "کد تأیید یافت نشد. لطفاً از مرحله اول شروع کنید.")
            return redirect("apps.accounts:register_view")

        ok, msg, _ = AuthService().complete_registration(
            mobile=mobile,
            request_id=request.session["reg_request_id"],
            code=code,
            first_name=form.cleaned_data["first_name"],
            last_name=form.cleaned_data["last_name"],
            password=form.cleaned_data["password"],
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form, mobile=mobile, request_id=reqid)

        for key in ("reg_mobile", "reg_request_id", "reg_code"):
            request.session.pop(key, None)

            messages.success(request, msg)
            return redirect("apps.accounts:login_view")


class LoginView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/login.html"
    form_class = UserLoginForm
    default_success_url = reverse_lazy("apps.accounts:dashboard_index")

    def get(self, request):
        return self.render(request, self.form_class())

    def post(self, request):
        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(request, form)

        ok, msg, _ = AuthService().login(
            request=request,
            mobile=form.cleaned_data["mobile"],
            password=form.cleaned_data["password"],
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form)

        request.session.set_expiry(60 * 60 * 24 * 30)
        messages.success(request, msg)
        return redirect(self._safe_next(request) or self.default_success_url)

    def _safe_next(self, request):
        next_url = request.POST.get("next") or request.GET.get("next")
        if next_url and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return next_url
        return None


class LogoutView(View):
    def post(self, request):
        if request.user.is_authenticated:
            AuthService().logout(request, request.user)
            django_logout(request)
            messages.success(request, "با موفقیت خارج شدید.")
            return redirect("apps.accounts:login_view")


class ForgotPasswordMobileView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/forgot_mobile.html"
    form_class = UserOtpForm

    def get(self, request):
        return self.render(request, self.form_class())

    def post(self, request):
        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(request, form)

        ok, msg, data = AuthService().initiate_password_reset(
            mobile=form.cleaned_data["mobile"],
            ip_address=get_client_ip(request),
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form)

        request.session["reset_mobile"] = form.cleaned_data["mobile"]
        request.session["reset_request_id"] = data["request_id"]

        messages.success(request, msg)
        return redirect(
            "apps.accounts:forgot_password_reset_view",
            mobile=form.cleaned_data["mobile"],
            reqid=data["request_id"],
        )


class ForgotPasswordMobileResetView(AnonymousRequiredMixin, BaseFormView):
    template_name = "registration/forgot_mobile_reset.html"
    form_class = ResetPasswordMobileForm

    def dispatch(self, request, *args, **kwargs):
        if (
            "reset_mobile" not in request.session
            or "reset_request_id" not in request.session
        ):
            messages.error(request, "لطفاً از مرحله اول شروع کنید.")
            return redirect("apps.accounts:forgot_password_view")
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return self.render(
            request, self.form_class(), mobile=request.session["reset_mobile"]
        )

    def post(self, request):
        form = self.form_class(request.POST)
        if not form.is_valid():
            return self.handle_invalid_form(
                request, form, mobile=request.session["reset_mobile"]
            )

        ok, msg, _ = AuthService().reset_password(
            mobile=request.session["reset_mobile"],
            request_id=request.session["reset_request_id"],
            code=form.cleaned_data["code"],
            new_password=form.cleaned_data["password"],
        )
        if not ok:
            messages.error(request, msg)
            return self.render(request, form, mobile=request.session["reset_mobile"])

        for key in ("reset_mobile", "reset_request_id"):
            request.session.pop(key, None)

        messages.success(request, msg)
        return redirect("apps.accounts:login_view")


def get_authorize_url(provider):
    urls = {
        "github": f"https://github.com/login/oauth/authorize?client_id={settings.GITHUB_CLIENT_ID}&redirect_uri={settings.GITHUB_REDIRECT_URI}&scope=user:email",
        "google": f"https://accounts.google.com/o/oauth2/v2/auth?client_id={settings.GOOGLE_CLIENT_ID}&redirect_uri={settings.GOOGLE_REDIRECT_URI}&response_type=code&scope=openid email profile",
        "gitlab": f"https://gitlab.com/oauth/authorize?client_id={settings.GITLAB_CLIENT_ID}&redirect_uri={settings.GITLAB_REDIRECT_URI}&scope=read_user",
    }

    return urls.get(provider)


class SocialLoginView(View):

    def get(self, request, provider):
        try:
            state = str(uuid.uuid4())
            request.session["oauth_state"] = state
            request.session["oauth_provider"] = provider

            service = SocialAuthService(provider)
            url = service.get_authorize_url(state)

            return redirect(url)

        except ValueError as e:
            logger.error(f"Login error: {str(e)}")
            messages.error(request, f"خطا: {str(e)}")
            return redirect("apps.accounts:login_classic")


class SocialCallbackView(View):

    def get(self, request, provider):
        code = request.GET.get("code")
        state = request.GET.get("state")
        error = request.GET.get("error")

        if error:
            messages.error(request, f"ورود با {provider} لغو شد")
            return redirect("apps.accounts:login_classic")

        saved_state = request.session.get("oauth_state")
        saved_provider = request.session.get("oauth_provider")

        if provider != saved_provider or state != saved_state:
            messages.error(request, "خطای امنیتی: درخواست نامعتبر")
            return redirect("apps.accounts:login_classic")

        if not code:
            messages.error(request, "کد اعتبارسنجی دریافت نشد")
            return redirect("apps.accounts:login_classic")

        try:
            service = SocialAuthService(provider, code=code)
            user, info = service.login()

            if not user.is_active:
                user.is_active = True
                user.save()
            if not user.meta.email_verified_at:
                user.meta.email_verified_at = datetime.datetime.now()
                user.meta.save()

            login(request, user, backend="django.contrib.auth.backends.ModelBackend")

            request.session.save()

            request.session.pop("oauth_state", None)
            request.session.pop("oauth_provider", None)

            messages.success(request, f"با موفقیت لاگین کردید!")

            next_url = request.GET.get("next")
            if next_url:
                return redirect(next_url)

            return redirect("apps.pages:home_view")

        except ValueError as e:
            logger.error(f"Callback error: {str(e)}")
            messages.error(request, f"خطا در ورود: {str(e)}")
            return redirect("apps.accounts:login_classic")
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            messages.error(request, "خطای غیرمنتظره در ورود")
            return redirect("apps.accounts:login_classic")


class SocialAccountsListView(LoginRequiredMixin, View):

    template_name = "accounts/social_accounts.html"
    login_url = "apps.accounts:login_classic"

    def get(self, request):
        accounts = SocialAccount.objects.filter(user=request.user)

        context = {
            "accounts": accounts,
            "providers": ["github", "google", "gitlab"],
        }

        return render(request, self.template_name, context)


class SocialDisconnectView(LoginRequiredMixin, View):

    login_url = "apps.accounts:login_classic"

    def post(self, request, provider):
        try:
            service = SocialAuthService(provider)
            service.disconnect(request.user)

            messages.success(request, f"حساب {provider} با موفقیت قطع شد")
            return redirect("apps.accounts:social_accounts")

        except Exception as e:
            messages.error(request, f"خطا در قطع اتصال: {str(e)}")
            return redirect("apps.accounts:social_accounts")
