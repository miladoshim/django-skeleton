from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from ..views.auth_views import (
    RegisterInitiateAPIView,
    RegisterVerifyAPIView,
    RegisterCompleteAPIView,
    LoginAPIView,
    LogoutAPIView,
    MeAPIView,
    PasswordResetInitiateAPIView,
    PasswordResetConfirmAPIView,
)

urlpatterns = [
    path(
        "register/initiate/",
        RegisterInitiateAPIView.as_view(),
        name="register_initiate",
    ),
    path(
        "register/verify/",
        RegisterVerifyAPIView.as_view(),
        name="register_verify",
    ),
    path(
        "register/complete/",
        RegisterCompleteAPIView.as_view(),
        name="register_complete",
    ),
    path("auth/login/", LoginAPIView.as_view(), name="login"),
    path("auth/logout/", LogoutAPIView.as_view(), name="logout"),
    path("auth/me/", MeAPIView.as_view(), name="me"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path(
        "auth/password/forgot/",
        PasswordResetInitiateAPIView.as_view(),
        name="password_reset_initiate",
    ),
    path(
        "auth/password/forgot/<str:mobile>/<uuid:reqid>/reset/",
        PasswordResetConfirmAPIView.as_view(),
        name="password_reset_confirm",
    ),
]