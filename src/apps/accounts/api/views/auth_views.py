from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from apps.accounts.services.auth_service2 import AuthService
from ..serializers import (
    RegisterInitiateSerializer,
    RegisterVerifySerializer,
    RegisterCompleteSerializer,
    UserLoginSerializer,
    UserBriefSerializer,
    PasswordResetInitiateSerializer,
    PasswordResetConfirmSerializer,
)
from utils.helpers import get_client_ip

######## Start Authentication Api ############


class OTPThrottle(AnonRateThrottle):
    scope = "otp"


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class RegisterInitiateAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    def post(self, request):
        serializer = RegisterInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg, data = AuthService().initiate_registration(
            mobile=serializer.validated_data["mobile"],
            ip_address=get_client_ip(request),
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": msg,
                "data": data,
            }
        )


class RegisterVerifyAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg = AuthService().verify_registration(
            mobile=serializer.validated_data["mobile"],
            request_id=serializer.validated_data["request_id"],
            code=serializer.validated_data["code"],
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": msg,
                "data": {
                    "mobile": serializer.validated_data["mobile"],
                    "request_id": serializer.validated_data["request_id"],
                    "code": serializer.validated_data["code"],
                },
            }
        )


class RegisterCompleteAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [OTPThrottle]

    def post(self, request):
        serializer = RegisterCompleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg = AuthService().complete_registration(
            mobile=serializer.validated_data["mobile"],
            request_id=serializer.validated_data["request_id"],
            code=serializer.validated_data["code"],
            first_name=serializer.validated_data["first_name"],
            last_name=serializer.validated_data["last_name"],
            password=serializer.validated_data["password"],
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": msg,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg, user = AuthService().login(
            request=None,
            mobile=serializer.validated_data["mobile"],
            password=serializer.validated_data["password"],
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "success": True,
                "message": msg,
                "user": UserBriefSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            }
        )


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"success": False, "message": "refresh token لازم است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response(
                {"success": False, "message": "توکن نامعتبر است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response({"success": True, "message": "خارج شدید."})


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserBriefSerializer(request.user).data)


class PasswordResetInitiateAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg, data = AuthService().initiate_password_reset(
            mobile=serializer.validated_data["mobile"]
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": msg,
                "data": data,  # {mobile, request_id}
            }
        )


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request, mobile, reqid):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        ok, msg = AuthService().reset_password(
            mobile=mobile,
            request_id=reqid,
            code=serializer.validated_data["code"],
            new_password=serializer.validated_data["new_password"],
        )

        if not ok:
            return Response(
                {"success": False, "message": msg},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "message": msg,
            }
        )


    ######## End Authentication Api ############