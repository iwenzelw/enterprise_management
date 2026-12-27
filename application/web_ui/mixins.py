"""Миксины для проверки авторизации и прав доступа в веб-интерфейсе."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect

from access.permissions import Permission, has_permission


class AppPermissionRequiredMixin(LoginRequiredMixin):
    """Базовый миксин для закрытых страниц веб-интерфейса.

    Проверяет:
    1. Авторизован ли пользователь (иначе отправляет на страницу входа).
    2. Если allow_manage_area=True — есть ли право входа в Административную область.
    3. Если задан required_permission — есть ли у пользователя конкретное право (с учётом всех его ролей).
    """

    required_permission: Permission | None = None
    allow_manage_area: bool = False

    def dispatch(self, request, *args, **kwargs):
        # 1. Проверка входа в систему
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        # 2. Проверка допуска в Административную область (/manage/)
        if self.allow_manage_area:
            has_access = (
                request.user.can_access_manage
                or has_permission(request.user, Permission.MANAGE_STRUCTURE)
                or has_permission(request.user, Permission.MANAGE_USERS)
            )
            if not has_access:
                messages.error(request, 'У вас нет доступа к административной области.')
                return redirect('work_dashboard')

        # 3. Проверка конкретного атомарного права (например, MANAGE_STRUCTURE или MANAGE_USERS)
        if self.required_permission and not has_permission(request.user, self.required_permission):
            messages.error(request, 'Недостаточно прав для выполнения этого действия.')
            return redirect('work_dashboard')

        return super().dispatch(request, *args, **kwargs)
