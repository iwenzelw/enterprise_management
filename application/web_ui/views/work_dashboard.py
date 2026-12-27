"""Главная страница (сводка) Рабочей области (/work/)."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

from access.scoping import scope_departments, scope_employees, scope_objects, scope_schedules


class WorkDashboardView(LoginRequiredMixin, TemplateView):
    """Показывает сводные показатели в рамках назначенных пользователю объектов."""

    template_name = 'work/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            'departments_count': scope_departments(self.request.user).count(),
            'objects_count': scope_objects(self.request.user).count(),
            'employees_count': scope_employees(self.request.user).count(),
            'schedules_count': scope_schedules(self.request.user).count(),
        })
        return ctx
