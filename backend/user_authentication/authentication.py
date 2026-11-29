import jwt
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from users.models import User

from .tokens import JWTService


class JWTAuthentication(BaseAuthentication):
    """
    Authenticates customers. Subclasses set the class attributes to serve
    another account type.
    """

    account_model = User
    id_claim = "user_id"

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

        account_id = payload.get(self.id_claim)

        if payload.get("type") != "access" or not account_id:
            raise AuthenticationFailed(
                "Invalid token payload."
            )

        account = self.account_model.objects.filter(
            id=account_id,
            client=request.client,
            status=self.account_model.Status.ACTIVE,
        ).first()

        if not account:
            raise AuthenticationFailed(
                "User not found."
            )

        return (account, token)