import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from users.models import User

from .tokens import JWTService


class JWTAuthentication(BaseAuthentication):

    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):

        auth_header = request.headers.get("Authorization")

        if not auth_header:
            return None

        try:
            token_type, token = auth_header.split(" ", 1)
        except ValueError:
            raise AuthenticationFailed(
                "Invalid authorization header."
            )

        if token_type.lower() != "bearer":
            raise AuthenticationFailed(
                "Invalid token type."
            )

        try:
            payload = JWTService.decode_token(token)
        except jwt.InvalidTokenError:
            raise AuthenticationFailed(
                "Invalid or expired token."
            )

        user_id = payload.get("user_id")

        if payload.get("type") != "access" or not user_id:
            raise AuthenticationFailed(
                "Invalid token payload."
            )

        user = User.objects.filter(
            id=user_id,
            client=request.client,
            status=User.Status.ACTIVE,
        ).first()

        if not user:
            raise AuthenticationFailed(
                "User not found."
            )

        return (user, token)