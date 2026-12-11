from rest_framework.permissions import BasePermission


class IsAuthenticatedUser(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        user_id = getattr(user, 'user_id', None)
        if user_id:
            return user_id != 'anonymous_user'
        return bool(getattr(user, 'is_authenticated', False))
