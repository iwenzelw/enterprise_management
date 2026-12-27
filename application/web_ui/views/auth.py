"""Представления для входа, выхода и распределения пользователей по областям."""

from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.views import View

from access.permissions import Permission, has_permission


class CustomLoginView(LoginView):
    """Экран входа в систему. Авторизованных пользователей перенаправляет сразу дальше."""

    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


class LogoutView(View):
    """Завершение сессии пользователя и выход на страницу входа."""

    def get(self, request):
        logout(request)
        return redirect('login')

    def post(self, request):
        logout(request)
        return redirect('login')


class RootRedirectView(LoginRequiredMixin, View):
    """Корневой маршрут (/): направляет пользователя в нужную область после входа.

    Директор, суперпользователь и лица с админ-правами попадают в /manage/,
    остальные сотрудники — в Рабочую область /work/.
    """

    def get(self, request):
        if (
            request.user.can_access_manage
            or has_permission(request.user, Permission.MANAGE_STRUCTURE)
            or has_permission(request.user, Permission.MANAGE_USERS)
        ):
            return redirect('manage_dashboard')
        return redirect('work_dashboard')
