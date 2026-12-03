from django.views import View
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.contrib.auth import logout as django_logout
from django.contrib import messages
from apps.accounts.forms import (
    UserOtpCompleteForm,
    UserOtpForm,
    UserOtpVerifyForm,
    UserLoginForm,
    ResetPasswordMobileForm,
)
from apps.core.mixins import AnonymousRequiredMixin
from apps.core.views import BaseFormView
from ..services.auth_service import AuthService
from utils.helpers import get_client_ip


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