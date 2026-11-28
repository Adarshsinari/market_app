import hashlib
import secrets
import jwt

from datetime import datetime, timedelta, timezone

from django.conf import settings


class JWTService:

    @staticmethod
    def generate_access_token(user):

        now = datetime.now(timezone.utc)

        payload = {
            "type": "access",
            "user_id": user.id,
            "client_id": user.client_id,
            "email": user.email,
            "iat": now,
            "exp": now + timedelta(
                minutes=settings.JWT_ACCESS_TOKEN_LIFETIME
            ),
        }

        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )

    @staticmethod
    def generate_refresh_token():
        """
        Generate a cryptographically secure opaque token.
        """
        return secrets.token_urlsafe(64)

    @staticmethod
    def decode_token(token):

        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )

    @staticmethod
    def get_refresh_token_expiry():

        now = datetime.now(timezone.utc)

        return now + timedelta(
            days=settings.JWT_REFRESH_TOKEN_LIFETIME
        )
    
    @staticmethod
    def hash_refresh_token(token):
        """
        Store only this hash in the database.
        """
        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()