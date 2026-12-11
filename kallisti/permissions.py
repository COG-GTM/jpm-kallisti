from kallisticore.authentication import KallistiUser
from rest_framework.permissions import BasePermission


class IsAuthenticatedUser(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if isinstance(user, KallistiUser):
            return bool(user.user_id) and user.user_id != 'anonymous_user'
        return bool(getattr(user, 'is_authenticated', False))
