from rest_framework.permissions import BasePermission


class HasOAuthScope(BasePermission):
    """
    Allows access only when the OAuth2 access token
    contains the required scope.
    """
    required_scope = None

    def has_permission(self, request, view):
        token = getattr(request, 'auth', None)

        if token is None or not self.required_scope:
            return False

        return token.allow_scopes([self.required_scope])


class CanReadInventory(HasOAuthScope):
    required_scope = 'inventory:read'


class CanCreatePurchase(HasOAuthScope):
    required_scope = 'purchase:create'


class CanPostChat(HasOAuthScope):
    required_scope = 'chat:post'


class CanExpirePurchase(HasOAuthScope):
    required_scope = 'purchase:expire'


class CanDispatchOutbox(HasOAuthScope):
    required_scope = 'outbox:dispatch'
