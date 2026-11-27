"""
Кастомные разрешения (permissions) для системы RegionShop.

Контролируют доступ к API на основе ролей пользователей:
- IsClient — доступ только для клиентов;
- IsManager — доступ только для менеджеров (с проверкой разрешений);
- IsAdmin — доступ только для администраторов (superuser).
"""

from rest_framework.permissions import BasePermission


class IsClient(BasePermission):
    """
    Разрешение для клиентов.

    Доступ имеют только пользователи с ролью «Клиент».
    """

    message = 'Доступ разрешён только для клиентов.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_client
        )


class IsManager(BasePermission):
    """
    Разрешение для менеджеров.

    Доступ имеют только пользователи с ролью «Менеджер» и флагом is_active.
    """

    message = 'Доступ разрешён только для менеджеров.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_manager
            and request.user.is_active
        )


class IsAdmin(BasePermission):
    """
    Разрешение для администраторов.

    Доступ имеют только superuser (пользователи с ролью «Администратор»).
    """

    message = 'Доступ разрешён только для администраторов.'

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.is_admin
            and request.user.is_active
        )


class IsManagerWithPermission(BasePermission):
    """
    Разрешение для менеджеров с проверкой конкретного разрешения.

    Используется с kwarg, например:
        permission_classes=[IsManagerWithPermission]
        permission_required = 'can_manage_orders'
    """

    message = 'У менеджера недостаточно разрешений.'

    def __init__(self, permission_required):
        self.permission_required = permission_required

    def has_permission(self, request, view):
        if not (
            request.user
            and request.user.is_authenticated
            and request.user.is_manager
            and request.user.is_active
        ):
            return False

        manager_profile = getattr(request.user, 'manager_profile', None)
        if manager_profile is None:
            return False

        return getattr(manager_profile, self.permission_required, False)