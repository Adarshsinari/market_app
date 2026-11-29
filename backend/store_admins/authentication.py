from user_authentication.authentication import JWTAuthentication

from .models import StoreAdmin


class StoreAdminJWTAuthentication(JWTAuthentication):

    account_model = StoreAdmin
    id_claim = "store_admin_id"
