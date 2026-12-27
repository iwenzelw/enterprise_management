"""Главная страница (сводка) Административной области (/manage/)."""

from django.views.generic import TemplateView

from accounts.models import User
from core.models import Company
from organization.models import Department, ObjectUnit
from ..mixins import AppPermissionRequiredMixin


class ManageDashboardView(AppPermissionRequiredMixin, TemplateView):
    """Общая сводка по предприятию для директора и администраторов."""

    template_name = 'manage/dashboard.html'
    allow_manage_area = True

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            'companies_count': Company.objects.filter(is_active=True).count(),
            'departments_count': Department._default_manager.filter(
                is_deleted=False, company__is_active=True
            ).count(),
            'objects_count': ObjectUnit.objects.filter(
                is_deleted=False, department__is_deleted=False
            ).count(),
            'users_count': User.objects.filter(is_active=True).count(),
        })
        return ctx
