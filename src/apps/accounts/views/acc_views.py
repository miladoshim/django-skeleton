import logging
from django.apps import apps
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Prefetch, Count
from django.db import transaction
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.prefetch import GenericPrefetch
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView, View
from azbankgateways import default_settings as settings
from azbankgateways import models as bank_models
from iranian_cities.models import Province
from apps.coaching.models import Coaching
from apps.core.models import Comment
from apps.core.views import BaseFormView
from apps.financial.models import Payment, IrBank, UserBank, Payout
from apps.financial.forms import UserBankForm
from apps.financial.services.coach_income_service import CoachIncomeService
from apps.financial.services.payout_service import PayoutService
from apps.financial.services.wallet_service import WalletService
from apps.financial.services.gift_code_service import GiftCodeService
from apps.library.models import Book
from apps.academy.models import Course
from apps.academy.services.enrollment_service import EnrollmentService
from apps.blog.models import Post
from apps.shop.models import Address, Order, OrderItem
from apps.accounts.services.bookmark_services import BookmarkService
from apps.core.utils.breadcrumb import make_breadcrumb
from ..forms import ChangePasswordForm, UserAccountEditForm
from ..models import User, Bookmark
from ..services.account_service import AccountService

####### Start Dashboard #############

logger = logging.getLogger(__name__)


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


class VerifyContactView(LoginRequiredMixin, View):

    def post(self, request):
        purpose = request.POST.get("purpose")
        code = (request.POST.get("code") or "").strip()
        request_id = (request.POST.get("request_id") or "").strip()

        try:
            purpose = int(purpose)
        except (TypeError, ValueError):
            return self._fail(request, "نوع تأیید نامعتبر است.")

        ok, msg = AccountService().verify_contact_otp(
            request.user,
            code=code,
            purpose=purpose,
            request_id=request_id,
        )

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            (messages.success if ok else messages.error)(request, msg)
            return JsonResponse({"ok": ok, "message": msg})

        (messages.success if ok else messages.error)(request, msg)
        return redirect("apps.accounts:dashboard_setting")

    @staticmethod
    def _is_ajax(request):
        return request.headers.get("X-Requested-With") == "XMLHttpRequest"

    def _fail(self, request, msg):
        if self._is_ajax(request):
            return JsonResponse({"ok": False, "message": msg})
        messages.error(request, msg)
        return redirect("apps.accounts:dashboard_setting")


class SendContactOTPView(LoginRequiredMixin, View):

    def post(self, request):
        try:
            purpose = int(request.POST.get("purpose", 0))
        except (TypeError, ValueError):
            return JsonResponse({"ok": False, "message": "نوع نامعتبر."})

        ok, msg, data = AccountService().send_contact_otp(
            request.user,
            purpose=purpose,
        )

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            if not ok:
                messages.error(request, msg)
                return JsonResponse(
                    {
                        "ok": ok,
                        "message": msg,
                        "request_id": data.get("request_id") if data else None,
                    }
                )

            (messages.success if ok else messages.error)(request, msg)
            return redirect("apps.accounts:dashboard_setting")


class PasswordChangeView(LoginRequiredMixin, BaseFormView):
    template_name = "accounts/change_password.html"
    success_url = reverse_lazy("apps.accounts:login_view")
    form_class = ChangePasswordForm

    def get_extra_context(self):
        return {
            "page_title": "تغییر رمز عبور",
            "breadcrumb": make_breadcrumb(
                ("حساب کاربری", "apps.accounts:dashboard_index"),
            ),
        }

    def get(self, request, *args, **kwargs):
        return self.render(request, self.form_class())

    def post(self, request):
        form = self.form_class(request.POST)

        if not form.is_valid():
            return self.handle_invalid_form(request, form)

        ok, msg = AccountService().change_password(
            user=request.user,
            old_password=form.cleaned_data["old_password"],
            new_password=form.cleaned_data["password"],
            confirmation=form.cleaned_data["password_confirmation"],
            request=request,
        )

        if not ok:
            messages.error(request, msg)
            return self.render(request, form)

        messages.success(request, msg)
        return redirect(self.success_url)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"
    login_url = reverse_lazy("apps.accounts:login_view")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # آمار
        context["enrollment_count"] = user.enrollments.count()
        context["coaching_count"] = user.coachings.count()
        context["order_count"] = user.orders.count()

        # دوره فعال (برای ویجت ادامه یادگیری)
        context["active_enrollment"] = (
            user.enrollments.select_related("course", "course__coach")
            .order_by("-created_at")
            .first()
        )

        # آخرین سفارش‌ها
        context["recent_orders"] = user.orders.select_related("shipping").order_by(
            "-created_at"
        )[:3]

        # آخرین کوچینگ‌ها
        context["recent_coachings"] = user.coachings.select_related("plan").order_by(
            "-created_at"
        )[:3]

        context["page_title"] = "حساب کاربری"
        return context


class BookmarkView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/wishlist.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        bookmarks = (
            Bookmark.objects.filter(user=self.request.user)
            .prefetch_related(
                GenericPrefetch(
                    "content_object",
                    [
                        Course.objects.select_related("coach", "category"),
                        Post.objects.select_related("author", "category"),
                        Book.objects.select_related("author", "category"),
                    ],
                )
            )
            .order_by("-created_at")
        )

        ct_course = ContentType.objects.get_for_model(Course).id
        ct_post = ContentType.objects.get_for_model(Post).id
        ct_book = ContentType.objects.get_for_model(Book).id

        courses, posts, books = [], [], []
        for bm in bookmarks:
            obj = bm.content_object
            if obj is None:
                continue
            if bm.content_type_id == ct_course:
                courses.append(obj)
            elif bm.content_type_id == ct_post:
                posts.append(obj)
            elif bm.content_type_id == ct_book:
                books.append(obj)

                context.update(courses=courses, posts=posts, books=books)
                return context


            BOOKMARKABLE = {
                "course": ("academy", "Course"),
                "episode": ("academy", "Episode"),
                "post": ("blog", "Post"),
                "product": ("shop", "Product"),
                "book": ("library", "Book"),
            }


class BookmarkToggleView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        obj = self._resolve(request)
        if not obj:
            return JsonResponse({"ok": False, "message": "محتوا یافت نشد."}, status=404)

        bookmarked = BookmarkService().toggle(request.user, obj)
        return JsonResponse(
            {
                "ok": True,
                "bookmarked": bookmarked,
                "message": (
                    "به علاقه‌مندی‌ها اضافه شد."
                    if bookmarked
                    else "از علاقه‌مندی‌ها حذف شد."
                ),
            }
        )

    @staticmethod
    def _resolve(request):
        key = request.POST.get("content_type")
        oid = request.POST.get("object_id")
        if not (key and oid and key in BOOKMARKABLE):
            return None

        app_label, model_name = BOOKMARKABLE[key]
        model = apps.get_model(app_label, model_name)

        for field in ("slug", "uuid", "pk"):
            obj = model.objects.filter(**{field: oid}).first()
            if obj:
                return obj
        return None


class DashboardOrderView(LoginRequiredMixin, ListView):
    template_name = "accounts/orders.html"
    context_object_name = "orders"
    paginate_by = 12

    def get_queryset(self):
        return (
            Order.objects
            .filter(user=self.request.user)
            .prefetch_related("items__product")   # ← این خط کافی است
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "سفارش‌های من"
        context["breadcrumb"] = make_breadcrumb(
            ("حساب کاربری", "apps.accounts:dashboard_index"),
        )
        return context


class DashboardCoachingView(LoginRequiredMixin, ListView):
    template_name = "accounts/coaching.html"
    context_object_name = "coaching"
    paginate_by = 20

    def get_queryset(self):
        return (
            Coaching.objects.filter(user=self.request.user)
            .select_related("plan")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "مشاوره های من"
        context["breadcrumb"] = make_breadcrumb(
            ("حساب کاربری", "apps.accounts:dashboard_index"),
        )
        return context


class CommentListView(LoginRequiredMixin, ListView):
    context_object_name = "comments"
    paginate_by = 24
    template_name = "accounts/comments.html"

    def get_queryset(self):
        return (
            Comment.objects.filter(user=self.request.user)
            .select_related("content_type")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "نظرات من"
        context["breadcrumb"] = make_breadcrumb(
            ("حساب کاربری", "apps.accounts:dashboard_index"),
        )
        return context


class EnrollmentListView(LoginRequiredMixin, ListView):
    template_name = "accounts/enrollments.html"
    context_object_name = "enrollments"
    paginate_by = 12

    def get_queryset(self):
        return EnrollmentService().for_user(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = "دوره های من"
        context["breadcrumb"] = make_breadcrumb(
            ("حساب کاربری", "apps.accounts:dashboard_index"),
        )
        return context


from django.db.models import Sum
from apps.financial.models import PaymentFor


class FinancialListView(LoginRequiredMixin, ListView):
    template_name = "accounts/financial.html"
    context_object_name = "payments"
    paginate_by = 20

    def get_queryset(self):
        return (
            Payment.objects.filter(user=self.request.user)
            .select_related("result")
            .order_by("-created_at")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user_payments = Payment.objects.filter(user=self.request.user)

        total_spent = (
            user_payments.filter(
                payment_for__in=[
                    PaymentFor.COURSE,
                    PaymentFor.SHOP,
                    PaymentFor.COACHING,
                ]
            ).aggregate(total=Sum("final_amount"))["total"]
            or 0
        )

        total_charged = (
            user_payments.filter(payment_for=PaymentFor.WALLET_CHARGE).aggregate(
                total=Sum("final_amount")
            )["total"]
            or 0
        )

        ctx.update(
            {
                "wallet": self.request.user.wallet,
                "total_spent": total_spent,
                "total_charged": total_charged,
                "total_transactions": user_payments.count(),
                "page_title": "امور مالی و کیف پول",
                "breadcrumb": make_breadcrumb(
                    ("حساب کاربری", "apps.accounts:dashboard_index"),
                ),
            }
        )
        return ctx


class WalletGiftChargeView(LoginRequiredMixin, View):
    success_url = reverse_lazy("apps.accounts:dashboard_financial")

    def post(self, request, *args, **kwargs):
        success, message = GiftCodeService().redeem(
            user=request.user,
            code=request.POST.get("code"),
        )

        if success:
            messages.success(request, message)
        else:
            messages.error(request, message)

            return redirect(self.success_url)


class WalletChargeView(LoginRequiredMixin, View):
    MIN_AMOUNT = 100_000
    failure_url = "apps.accounts:dashboard_financial"

    def post(self, request, *args, **kwargs):
        try:
            amount = int(request.POST.get("amount", 0))
        except (TypeError, ValueError):
            return self._fail(request, "مبلغ وارد شده معتبر نیست.")

        if amount < self.MIN_AMOUNT:
            return self._fail(request, "مبلغ کمتر از ۱۰۰,۰۰۰ تومان است.")

        return WalletService().initiate_charge(request, request.user, amount)

    def _fail(self, request, message):
        messages.error(request, message)
        return redirect(self.failure_url)


class WalletChargeCallbackView(LoginRequiredMixin, View):
    template_name = "financial/payment_result.html"
    redirect_delay = 5
    btn_url = "apps.accounts:dashboard_financial"
    btn_title = "رفتن به کیف پول"

    def get(self, request, *args, **kwargs):
        tc = request.GET.get(settings.TRACKING_CODE_QUERY_PARAM)
        if not tc:
            raise Http404

        if not Payment.objects.filter(tracking_code=tc, user=request.user).exists():
            raise Http404

        bank_record = bank_models.Bank.objects.filter(tracking_code=tc).first()
        if not bank_record:
            raise Http404

        success, message = WalletService().process_callback(request.user, bank_record)
        return self._render(request, success, message, tc)

    def _render(self, request, success, message, tc):
        return render(
            request,
            self.template_name,
            {
                "success": success,
                "message": message,
                "tc": tc,
                "btn_url": self.btn_url,
                "btn_title": self.btn_title,
                "redirect_url": reverse(self.btn_url),
                "redirect_delay": self.redirect_delay,
            },
        )


class FinancialIncomeListView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/incomes.html"

    def get_context_data(self, **kwargs):
        user = self.request.user
        income_service = CoachIncomeService()
        payout_service = PayoutService()

        context = super().get_context_data(**kwargs)
        context.update({
            "incomes": income_service.list(coach=user).select_related("course").order_by("-created_at"),
            "banks": UserBank.objects.filter(user=user).select_related("bank"),
            "available_for_payout": income_service.available_balance(user),
            "total_income": payout_service.paid_total(user),
            "total_income_month": payout_service.paid_this_month(user),
            "pending_payouts": payout_service.pending_total(user),
            "page_title": "درآمدهای من",
        })
        return context


class PayoutRequestCreateView(LoginRequiredMixin, View):
    success_url = reverse_lazy("apps.accounts:dashboard_financial_payouts")
    failure_url = reverse_lazy("apps.accounts:dashboard_financial_incomes")
    MIN_AMOUNT = 1_000_000

    def post(self, request, *args, **kwargs):
        income_service = CoachIncomeService()
        balance = income_service.available_balance(request.user)

        if balance < self.MIN_AMOUNT:
            return self._fail(request, "مبلغ قابل برداشت کمتر از یک میلیون تومان می‌باشد.")

        bank = UserBank.objects.filter(id=request.POST.get("bank_id"), user=request.user).first()
        if not bank:
            return self._fail(request, "حساب بانکی معتبری انتخاب نشده است.")

        try:
            PayoutService().create_request(
                user=request.user,
                bank=bank,
                income_ids=income_service.available_ids(request.user),
            )
        except ValueError as e:
            return self._fail(request, str(e))
        except Exception:
            return self._fail(request, "خطا در ثبت درخواست تسویه.")

        messages.success(request, "درخواست تسویه حساب با موفقیت ثبت شد.")
        return redirect(self.success_url)

    def _fail(self, request, message):
        messages.error(request, message)
        return redirect(self.failure_url)


class FinancialPayoutListView(LoginRequiredMixin, ListView):
    template_name = "accounts/payouts.html"
    context_object_name = "payouts"
    paginate_by = 15

    def get_queryset(self):
        return Payout.objects.filter(user=self.request.user).select_related("bank").order_by("-created_at")

    def get_context_data(self, **kwargs):
        user = self.request.user
        payout_service = PayoutService()

        context = super().get_context_data(**kwargs)
        context.update({
            "paid_amount": payout_service.paid_total(user),
            "pending_amount": payout_service.pending_total(user),
            "page_title": "درخواست‌های تسویه",
        })
        return context


class AddressListView(LoginRequiredMixin, ListView):
    template_name = "accounts/addresses.html"
    context_object_name = "addresses"
    paginate_by = 12

    def get_queryset(self):
        return self.request.user.addresses.select_related("province", "city").order_by(
            "-is_default", "-created_at"
        )

    def get_context_data(self, **kwargs):
        return {
            **super().get_context_data(**kwargs),
            "provinces": Province.objects.order_by("name"),
            "page_title": "آدرس های من",
            "breadcrumb": make_breadcrumb(
                ("حساب کاربری", "apps.accounts:dashboard_index"),
            ),
        }


class AddressSaveView(LoginRequiredMixin, View):

    @transaction.atomic
    def post(self, request):
        address_id = request.POST.get("address_id")

        data = {
            "title": request.POST.get("title", "").strip(),
            "province_id": request.POST.get("province"),
            "city_id": request.POST.get("city"),
            "address": request.POST.get("address", "").strip(),
            "zip_code": request.POST.get("zip_code", "").strip(),
            "is_default": bool(request.POST.get("is_default")),
        }

        if not all(
            [
                data["title"],
                data["province_id"],
                data["city_id"],
                data["address"],
                data["zip_code"],
            ]
        ):
            messages.error(request, "لطفاً تمام فیلدهای الزامی را پر کنید.")
            return redirect("apps.accounts:dashboard_addresses")

        if address_id:
            address = get_object_or_404(Address, id=address_id, user=request.user)
            for field, value in data.items():
                setattr(address, field, value)
                address.save()
                messages.success(request, "آدرس با موفقیت ویرایش شد.")
            else:
                Address.objects.create(user=request.user, **data)
                messages.success(request, "آدرس جدید با موفقیت ثبت شد.")

                return redirect("apps.accounts:dashboard_addresses")


class AddressDeleteView(LoginRequiredMixin, View):
    def post(self, request):
        address_id = request.POST.get("address_id")
        deleted, _ = Address.objects.filter(
            id=address_id,
            user=request.user,
        ).delete()

        if deleted:
            messages.success(request, "آدرس حذف شد.")
        else:
            messages.warning(request, "آدرس یافت نشد.")

            return redirect("apps.accounts:dashboard_addresses")


class BankListView(LoginRequiredMixin, ListView):
    template_name = "accounts/banks.html"
    context_object_name = "banks"
    paginate_by = 12

    def get_queryset(self):
        return self.request.user.banks.select_related("bank").order_by("-created_at")

    def get_context_data(self, **kwargs):
        return {
            **super().get_context_data(**kwargs),
            "irbanks": IrBank.objects.order_by("title"),
            "page_title": "حساب های بانکی",
            "breadcrumb": make_breadcrumb(
                ("حساب کاربری", "apps.accounts:dashboard_index"),
            ),
        }


class BankSaveView(LoginRequiredMixin, View):
    def post(self, request):
        bank_id = request.POST.get("bank_id")

        if bank_id:
            instance = get_object_or_404(
                UserBank,
                id=bank_id,
                user=request.user,
            )
            form = UserBankForm(request.POST, instance=instance)
        else:
            form = UserBankForm(request.POST)

            if not form.is_valid():
                for field, errors in form.errors.items():
                    for err in errors:
                        messages.error(request, f"{field}: {err}")
                        return redirect("apps.accounts:dashboard_banks")

                    bank = form.save(commit=False)
                    bank.user = request.user

                    duplicates = UserBank.objects.filter(
                        user=request.user,
                    ).filter(Q(shaba_number=bank.shaba_number) | Q(cart_number=bank.cart_number))
                    if bank_id:
                        duplicates = duplicates.exclude(pk=bank_id)

                        if duplicates.exists():
                            messages.error(request, "این شبا یا شماره کارت قبلاً ثبت شده است.")
                            return redirect("apps.accounts:dashboard_banks")

                        bank.save()

                        if bank_id:
                            messages.success(request, "حساب بانکی ویرایش شد.")
                        else:
                            messages.success(request, "حساب بانکی جدید ثبت شد.")

                            return redirect("apps.accounts:dashboard_banks")


class BankDeleteView(LoginRequiredMixin, View):
    def post(self, request):
        bank_id = request.POST.get("bank_id")
        deleted, _ = UserBank.objects.filter(
            id=bank_id,
            user=request.user,
        ).delete()

        if deleted:
            messages.success(request, "حساب بانکی حذف شد.")
        else:
            messages.warning(request, "حساب بانکی یافت نشد.")

            return redirect("apps.accounts:dashboard_banks")


        ####### End Dashboard #############