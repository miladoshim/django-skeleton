from django.urls import path, include
from rest_framework import routers
from ..views.accounts_views import (
    WalletChargeAPIView,
    WalletChargeCallbackAPIView,
    WalletGiftChargeAPIView,
    UserAddressViewSet,
    UserEnrollmentAPIView,
    ProfileUpdateAPIView,
    VerifyContactAPIView,
    SendContactOTPAPIView,
)

router = routers.DefaultRouter()

router.register(r"accounts/addresses/", UserAddressViewSet, basename="addresses")

urlpatterns = [
    path("", include(router.urls)),
    path("accounts/profile/update/", ProfileUpdateAPIView.as_view()),
    path(
        "accounts/verify-contact/",
        VerifyContactAPIView.as_view(),
    ),
    path(
        "accounts/send-otp/",
        SendContactOTPAPIView.as_view(),
    ),
    path("accounts/enrollments/", UserEnrollmentAPIView.as_view()),
    path("accounts/wallet/charge/gift/", WalletGiftChargeAPIView.as_view()),
    path("accounts/wallet/charge/", WalletChargeAPIView.as_view()),
    path("accounts/wallet/charge/callback/", WalletChargeCallbackAPIView.as_view()),
]