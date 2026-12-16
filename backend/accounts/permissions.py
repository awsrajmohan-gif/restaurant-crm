from rest_framework.permissions import BasePermission


class IsManager(BasePermission):
    """
    Allows access only to authenticated users with MANAGER role.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        try:
            return request.user.staff_profile.role == 'MANAGER'
        except Exception:
            return False


class IsManagerOrStaff(BasePermission):
    """
    Allows access to authenticated users with a staff profile.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        return hasattr(request.user, 'staff_profile')
