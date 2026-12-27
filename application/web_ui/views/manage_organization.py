"""Управление структурой предприятия (/manage/organization/): компании, подразделения, объекты."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from access.permissions import Permission
from core.models import Company
from organization.models import Department, ObjectUnit
from ..mixins import AppPermissionRequiredMixin


class ManageOrganizationView(AppPermissionRequiredMixin, TemplateView):
    """Экран создания и удаления предприятий, подразделений и объектов."""

    template_name = 'manage/organization/index.html'
    required_permission = Permission.MANAGE_STRUCTURE

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['companies'] = Company.objects.filter(is_active=True).order_by('name')
        ctx['departments'] = (
            Department._default_manager.filter(is_deleted=False, company__is_active=True)
            .select_related('company')
            .prefetch_related('objects')
            .order_by('company__name', 'name')
        )
        return ctx

    def post(self, request, *args, **kwargs):
        """Диспетчер POST-действий формы."""
        action = request.POST.get('action')
        handler = getattr(self, f'_action_{action}', None)
        if handler:
            handler(request)
        return redirect('manage_organization')

    def _action_create_company(self, request):
        """Создание нового предприятия."""
        name = request.POST.get('name', '').strip()
        inn = request.POST.get('inn', '').strip()
        if name:
            Company.objects.create(name=name, inn=inn)
            messages.success(request, f'Предприятие «{name}» создано.')
        else:
            messages.error(request, 'Укажите название предприятия.')

    def _action_delete_company(self, request):
        """Деактивация предприятия (мягкое скрытие)."""
        company = get_object_or_404(Company, pk=request.POST.get('company_id'))
        company.is_active = False
        company.save(update_fields=['is_active', 'updated_at'])
        messages.success(request, f'Предприятие «{company.name}» удалено.')

    def _action_create_department(self, request):
        """Добавление подразделения (отдела) в предприятие."""
        company_id = request.POST.get('company_id')
        name = request.POST.get('name', '').strip()
        if company_id and name:
            Department._default_manager.create(company_id=company_id, name=name)
            messages.success(request, f'Подразделение «{name}» добавлено.')
        else:
            messages.error(request, 'Выберите предприятие и укажите название подразделения.')

    def _action_delete_department(self, request):
        """Мягкое удаление подразделения."""
        dept = get_object_or_404(Department._default_manager, pk=request.POST.get('department_id'))
        dept.soft_delete()
        messages.success(request, f'Подразделение «{dept.name}» удалено.')

    def _action_create_object(self, request):
        """Добавление объекта в подразделение."""
        department_id = request.POST.get('department_id')
        name = request.POST.get('name', '').strip()
        address = request.POST.get('address', '').strip()
        if department_id and name:
            ObjectUnit.objects.create(department_id=department_id, name=name, address=address)
            messages.success(request, f'Объект «{name}» добавлен.')
        else:
            messages.error(request, 'Выберите подразделение и укажите название объекта.')

    def _action_delete_object(self, request):
        """Мягкое удаление объекта."""
        obj = get_object_or_404(ObjectUnit, pk=request.POST.get('object_id'))
        obj.soft_delete()
        messages.success(request, f'Объект «{obj.name}» удалён.')
