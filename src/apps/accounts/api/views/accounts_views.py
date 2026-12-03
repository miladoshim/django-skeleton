from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import (
    RetrieveAPIView
)
from rest_framework.permissions import (
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.accounts.models import User
from apps.accounts.api.serializers import (
    UserSerializer,
)
from apps.accounts.services.follow_service import FollowService
from apps.accounts.services.session_service import SessionService
from apps.api.renderers import CommonRenderer


class UserProfileAPIView(RetrieveAPIView):
    permission_classes = (IsAuthenticatedOrReadOnly,)
    serializer_class = UserSerializer
    renderer_classes = (CommonRenderer,)

    def get_object(self):
        return get_object_or_404(User, username=self.request.POST.get("username"))



# @extend_schema(exclude=True)
# class ProfileUpdateAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def patch(self, request):
#         serializer = ProfileUpdateSerializer(
#             data=request.data,
#             context={"user": request.user},
#         )
#         serializer.is_valid(raise_exception=True)
#         d = serializer.validated_data

#         result = AccountService().update_profile(
#             request.user,
#             first_name=d["first_name"],
#             last_name=d["last_name"],
#             bio=d.get("bio", ""),
#             avatar=d.get("avatar"),
#             email=d.get("email"),
#             mobile=d.get("mobile"),
#             gender=d.get("gender"),
#             site=d.get("site", ""),
#             instagram=d.get("instagram", ""),
#         )
#         if not result["ok"]:
#             return Response({"detail": result["message"]}, status=400)

#         # ─── راهنمایی برای تأیید ───
#         needs_verification = []
#         if not request.user.is_mobile_verified and request.user.mobile:
#             needs_verification.append("verify_mobile")
#         if not request.user.is_email_verified and request.user.email:
#             needs_verification.append("verify_email")

#         return Response(
#             {
#                 "success": True,
#                 "message": "پروفایل به‌روزرسانی شد.",
#                 "needs_verification": needs_verification,
#             }
#         )


# @extend_schema(exclude=True)
# class SendContactOTPAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         serializer = SendContactOTPSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         ok, msg = AccountService().send_contact_otp(
#             request.user,
#             purpose=serializer.validated_data["purpose"],
#         )
#         if not ok:
#             return Response(
#                 {"success": False, "detail": msg},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         return Response({"success": True, "message": msg})


# @extend_schema(exclude=True)
# class VerifyContactAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         serializer = VerifyContactSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         d = serializer.validated_data

#         ok, msg = AccountService().verify_contact_otp(
#             request.user,
#             code=d["code"],
#             purpose=d["purpose"],
#         )
#         if not ok:
#             return Response(
#                 {"success": False, "detail": msg},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )
#         return Response({"success": True, "message": msg})


# @extend_schema(exclude=True)
# class PasswordChangeAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def post(self, request):
#         serializer = UserChangePasswordSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)

#         success, message = AccountService().change_password(
#             user=request.user,
#             old_password=serializer.validated_data["old_password"],
#             password=serializer.validated_data["password"],
#             password_confirmation=serializer.validated_data["password_confirmation"],
#             request=request,
#         )

#         if not success:
#             return Response(
#                 {"success": False, "message": message},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         return Response({"success": True, "message": message})




class ToggleFollowAPIView(APIView):
    permission_classes = [IsAuthenticated]
    renderer_classes = (CommonRenderer,)

    def post(self, request, user_id):
        result = FollowService(request.user).toggle_follow(user_id)

        return Response(result)


class FollowStatsAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]
    renderer_classes = (CommonRenderer,)

    def get(self, request, user_id):
        service = FollowService(request.user)
        result = service.get_stats(user_id)

        return Response(result)


class FollowStatusAPIView(APIView):
    renderer_classes = (CommonRenderer,)
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id):
        service = FollowService(request.user)
        result = service.get_follow_status(user_id)

        return Response(result)


class FollowersListAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]
    renderer_classes = (CommonRenderer,)

    def get(self, request, user_id):
        service = FollowService(request.user)
        page = int(request.query_params.get("page", 1))
        limit = int(request.query_params.get("limit", 20))
        result = service.get_followers(user_id, page, limit)

        return Response(result)


class FollowingListAPIView(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request, user_id):
        service = FollowService(request.user)
        page = int(request.query_params.get("page", 1))
        limit = int(request.query_params.get("limit", 20))
        result = service.get_following(user_id, page, limit)

        return Response(result)


class FollowSuggestionsAPIView(APIView):
    permission_classes = [IsAuthenticated]
    renderer_classes = (CommonRenderer,)

    def get(self, request):
        service = FollowService(request.user)
        limit = int(request.query_params.get("limit", 10))
        result = service.get_suggestions(limit)

        return Response(result)



# @extend_schema(exclude=True)
# class WalletChargeAPIView(APIView):
#     permission_classes = [IsAuthenticated]
#     MIN_AMOUNT = 100_000

#     def post(self, request):
#         try:
#             amount = int(request.data.get("amount", 0))
#         except (TypeError, ValueError):
#             return Response(
#                 {"detail": "مبلغ نامعتبر است."},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         if amount < self.MIN_AMOUNT:
#             return Response(
#                 {"detail": "مبلغ کمتر از صد هزار تومان است."},
#                 status=status.HTTP_400_BAD_REQUEST,
#             )

#         response = WalletService().initiate_charge(request, request.user, amount)
#         return Response({"redirect": response.url})


# @extend_schema(exclude=True)
# class WalletChargeCallbackAPIView(APIView):
#     permission_classes = [IsAuthenticated]

#     def get(self, request):

#         tc = request.query_params.get(settings.TRACKING_CODE_QUERY_PARAM)
#         if not tc:
#             return Response({"detail": "کد نامعتبر"}, status=404)

#         bank_record = bank_models.Bank.objects.filter(tracking_code=tc).first()
#         if not bank_record:
#             return Response({"detail": "تراکنش یافت نشد"}, status=404)

#         success, message = WalletService().process_callback(request.user, bank_record)
#         return Response({"success": success, "message": message, "tc": tc})



class UserPostsAPIView(APIView):
    renderer_classes = (CommonRenderer,)
    permission_classes = (IsAuthenticatedOrReadOnly,)


class SessionsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        service = SessionService(request.user)
        return Response(
            {
                "sessions": service.format(service.get_sessions()),
                "current_key": request.session.session_key,
            }
        )

    def delete(self, request, session_id=None):
        service = SessionService(request.user)

        if session_id:
            result = service.terminate(session_id)
        else:
            result = service.terminate_all(request.session.session_key)

        return Response(result, status=200 if result["success"] else 400)
