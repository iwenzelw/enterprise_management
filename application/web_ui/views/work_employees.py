"""Управление кадрами в Рабочей области (/work/employees/): просмотр, приём и увольнение сотрудников."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from access.permissions import Permission, has_permission
from access.scoping import scope_employees, scope_objects
from employees.models import Employee

class WorkEmployeesView(LoginRequiredMixin, TemplateView):
    """Экран списка сотрудников с фильтрацией по объекту и формой приёма на работу.

    Доступ к просмотру: все авторизованные пользователи в рамках своей области видимости (scope_employees).
    Доступ к изменению (приём/перевод/увольнение): пользователи с правом MANAGE_EMPLOYEES (Директор, Кадровик).
    """

    template_name = 'work/employees/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        # Получаем сотрудников и объекты строго в рамках области видимости текущего пользователя
        employees_qs = scope_employees(user).select_related('object_unit__department', 'user').order_by('full_name')
        objects_qs = scope_objects(user).select_related('department__company').order_by('department__name', 'name')

        # Фильтр по выбранному объекту из GET-параметра (?object_id=...)
        selected_object_id = self.request.GET.get('object_id', '').strip()
        if selected_object_id.isdigit():
            employees_qs = employees_qs.filter(object_unit_id=int(selected_object_id))

        ctx.update({
            'employees_list': employees_qs,
            'objects_list': objects_qs,
            'selected_object_id': selected_object_id,
            'can_manage_employees': has_permission(user, Permission.MANAGE_EMPLOYEES),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        """Диспетчер кадровых действий (доступен только при наличии права MANAGE_EMPLOYEES)."""
        if not has_permission(request.user, Permission.MANAGE_EMPLOYEES):
            messages.error(request, 'Недостаточно прав для изменения кадровых данных.')
            return redirect('work_employees')

        action = request.POST.get('action')
        handler = getattr(self, f'_action_{action}', None)
        if handler:
            handler(request)
        return redirect('work_employees')

    def _action_create_employee(self, request):
        """Приём нового сотрудника в штат."""
        full_name = request.POST.get('full_name', '').strip()
        position = request.POST.get('position', '').strip()
        object_id = request.POST.get('object_unit_id')

        if not full_name:
            messages.error(request, 'Укажите ФИО сотрудника.')
            return

        Employee.objects.create(
            full_name=full_name,
            position=position,
            object_unit_id=int(object_id) if object_id else None,
            created_by=request.user,
            updated_by=request.user,
        )
        messages.success(request, f'Сотрудник «{full_name}» принят в штат.')

    def _action_change_object(self, request):
        """Перевод сотрудника на другой объект (или снятие привязки к объекту)."""
        emp = get_object_or_404(Employee, pk=request.POST.get('employee_id'), is_deleted=False)
        object_id = request.POST.get('object_unit_id')
        emp.object_unit_id = int(object_id) if object_id else None
        emp.updated_by = request.user
        emp.save(update_fields=['object_unit', 'updated_by', 'updated_at'])
        messages.success(request, f'Объект для «{emp.full_name}» обновлён.')

    def _action_delete_employee(self, request):
        """Мягкое удаление (увольнение) сотрудника из списка."""
        emp = get_object_or_404(Employee, pk=request.POST.get('employee_id'), is_deleted=False)
        emp.is_active = False
        emp.updated_by = request.user
        emp.save(update_fields=['is_active', 'updated_by', 'updated_at'])
        emp.soft_delete()
        messages.success(request, f'Сотрудник «{emp.full_name}» уволен и скрыт из активного штата.')
