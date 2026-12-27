"""Кадровый раздел Административной области (/manage/employees/).

Единственное место в системе для приёма сотрудников в штат,
кадровых переводов между объектами, смены статуса и увольнения.
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from access.permissions import Permission, has_permission
from access.scoping import scope_employees, scope_objects
from employees.models import Employee, EmployeeStatus

class ManageEmployeesView(LoginRequiredMixin, TemplateView):
    """Экран управления штатом: приём, перевод, смена статуса и увольнение."""

    template_name = 'manage/employees/index.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if not has_permission(request.user, Permission.MANAGE_EMPLOYEES):
            messages.error(request, 'У вас нет прав для управления кадрами.')
            return redirect('work_schedules')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        employees_qs = scope_employees(user).select_related('object_unit__department', 'user')
        objects_qs = scope_objects(user).select_related('department__company').order_by('department__name', 'name')

        object_id = (self.request.GET.get('object_id') or '').strip()
        search = (self.request.GET.get('q') or '').strip()

        if object_id.isdigit():
            employees_qs = employees_qs.filter(object_unit_id=int(object_id))
        if search:
            employees_qs = employees_qs.filter(
                Q(full_name__icontains=search) | Q(tabel_number__icontains=search)
            )

        ctx.update({
            'employees_list': employees_qs.order_by('tabel_number', 'full_name'),
            'objects_list': objects_qs,
            'status_choices': EmployeeStatus.choices,
            'selected_object_id': object_id,
            'search_query': search,
        })
        return ctx

    def post(self, request, *args, **kwargs):
        """Диспетчер кадровых действий: приём, перевод, смена статуса и увольнение."""
        action = request.POST.get('action')
        handler = getattr(self, f'_action_{action}', None)
        if handler:
            handler(request)
        return redirect('manage_employees')

    def _action_create_employee(self, request):
        """Приём нового сотрудника в штат."""
        full_name = (request.POST.get('full_name') or '').strip()[:255]
        position = (request.POST.get('position') or '').strip()[:255]
        tabel_number = (request.POST.get('tabel_number') or '').strip()[:16]
        status = request.POST.get('status', EmployeeStatus.WORKING)
        object_id = request.POST.get('object_unit_id')

        if not full_name:
            messages.error(request, 'Укажите ФИО сотрудника.')
            return

        obj = None
        if object_id and object_id.isdigit():
            obj = scope_objects(request.user).filter(pk=int(object_id)).first()

        emp = Employee.objects.create(
            tabel_number=tabel_number,
            full_name=full_name,
            position=position,
            status=status,
            object_unit=obj,
        )
        messages.success(request, f'Сотрудник «{emp.full_name}» (таб. № {emp.tabel_number}) принят в штат.')

    def _action_update_employee(self, request):
        """Кадровый перевод сотрудника на другой объект и/или смена его статуса."""
        emp = get_object_or_404(scope_employees(request.user), pk=request.POST.get('employee_id'))
        object_id = request.POST.get('object_unit_id')
        status = request.POST.get('status', emp.status)

        if object_id and object_id.isdigit():
            emp.object_unit = scope_objects(request.user).filter(pk=int(object_id)).first()
        else:
            emp.object_unit = None

        if status in dict(EmployeeStatus.choices):
            emp.status = status

        emp.save(update_fields=['object_unit', 'status', 'updated_by', 'updated_at'])
        messages.success(request, f'Данные сотрудника «{emp.full_name}» обновлены.')

    def _action_delete_employee(self, request):
        """Увольнение сотрудника (мягкое удаление в архив)."""
        emp = get_object_or_404(scope_employees(request.user), pk=request.POST.get('employee_id'))
        emp.soft_delete()
        messages.success(request, f'Сотрудник «{emp.full_name}» уволен и перенесён в архив.')
