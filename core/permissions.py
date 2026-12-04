from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_admin(user):
    return bool(user and user.is_authenticated and user.is_staff)


def is_manager_or_admin(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.is_manager))


class IsAdmin(BasePermission):
    message = "Ця дія доступна лише адміністратору."

    def has_permission(self, request, view):
        return is_admin(request.user)


class IsAdminOrReadOnly(IsAdmin):

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return super().has_permission(request, view)


class CanEditProducts(BasePermission):
    message = "Недостатньо прав для зміни товарів."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return is_admin(request.user)
        return is_manager_or_admin(request.user)


class IsOwnerOrAdmin(BasePermission):

    message = "Ви не маєте доступу до цього об'єкта."

    def has_object_permission(self, request, view, obj):
        return request.user.is_staff or getattr(obj, "user_id", None) == request.user.id
