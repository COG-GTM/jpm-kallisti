from kallisticore.authentication import KallistiUser
from rest_framework.permissions import BasePermission

ANONYMOUS_USER_ID = 'anonymous_user'


class AuthenticatedUserPermission(BasePermission):
    """Allow access only to requests carrying an authenticated Kallisti user.

    ``kallisticore.authentication.DefaultAuthentication`` yields a
    ``KallistiUser('anonymous_user')`` when no JWT verification is configured;
    such requests are rejected here so the chaos API always fails closed.
    """
    message = 'Authentication is required to access the Kallisti API.'

    def has_permission(self, request, view):
        user = request.user
        if not isinstance(user, KallistiUser):
            return False
        return bool(user.user_id) and user.user_id != ANONYMOUS_USER_ID
