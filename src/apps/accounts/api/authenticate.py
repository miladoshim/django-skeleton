from rest_framework_simplejwt.authentication import JWTAuthentication


class CookiesAuthenticate(JWTAuthentication):
    def authenticate(self, request):
        access_token = request.COOKIES.get("access_token")
        if not access_token:
            return None

        validated_token = self.get_validated_token(access_token)
        try:
            user = self.get_user(validated_token)
        except Exception as e:
            return print(str(e))

        return (user, validated_token)