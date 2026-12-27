"""Управление пользователями, множественными ролями и привязками к объектам (/manage/users/)."""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from accounts.models import User, UserRole
from access.models import Assignment
from access.permissions import Permission
from employees.models import Employee
from organization.models import Department, ObjectUnit
from ..mixins import AppPermissionRequiredMixin


class ManageUsersView(AppPermissionRequiredMixin, TemplateView):
    """Экран создания пользователей, настройки их ролей-галочек и области видимости."""

    template_name = 'manage/users/index.html'
    required_permission = Permission.MANAGE_USERS

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            'users_list': User.objects.all()
            .prefetch_related('assignments__department', 'assignments__object_unit')
            .order_by('username'),
            'role_choices': UserRole.choices,
            'departments': Department._default_manager.filter(
                is_deleted=False, company__is_active=True
            )
            .select_related('company')
            .order_by('company__name', 'name'),
            'objects': ObjectUnit.objects.filter(
                is_deleted=False, department__is_deleted=False
            )
            .select_related('department__company')
            .order_by('department__name', 'name'),
            'free_employees': Employee.objects.filter(is_deleted=False, user__isnull=True).order_by(
                'full_name'
            ),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        """Диспетчер POST-действий формы."""
        action = request.POST.get('action')
        handler = getattr(self, f'_action_{action}', None)
        if handler:
            handler(request)
        return redirect('manage_users')

    def _action_create_user(self, request):
        """Создание нового пользователя с набором ролей и опциональной привязкой к сотруднику."""
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        roles = request.POST.getlist('roles')
        employee_id = request.POST.get('employee_id')

        if not username or not password:
            messages.error(request, 'Укажите логин и пароль.')
            return
        if User.objects.filter(username=username).exists():
            messages.error(request, f'Пользователь с логином «{username}» уже существует.')
            return

        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            roles=roles or [UserRole.WORKER],
        )
        if employee_id:
            emp = Employee.objects.filter(pk=employee_id, is_deleted=False).first()
            if emp:
                emp.user = user
                emp.save(update_fields=['user', 'updated_at'])
        messages.success(request, f'Пользователь «{username}» создан.')

    def _action_update_roles(self, request):
        """Обновление набора ролей существующего пользователя."""
        target_user = get_object_or_404(User, pk=request.POST.get('user_id'))
        roles = request.POST.getlist('roles')
        target_user.roles = roles or [UserRole.WORKER]
        target_user.save(update_fields=['roles'])
        messages.success(request, f'Роли для «{target_user.username}» обновлены.')

    def _action_add_assignment(self, request):
        """Назначение пользователю подразделения целиком или отдельного объекта."""
        target_user = get_object_or_404(User, pk=request.POST.get('user_id'))
        scope_val = request.POST.get('scope_target', '')
        if scope_val.startswith('dept:'):
            dept_id = int(scope_val.split(':', 1)[1])
            Assignment.objects.get_or_create(user=target_user, department_id=dept_id, object_unit=None)
            messages.success(request, 'Подразделение назначено.')
        elif scope_val.startswith('obj:'):
            obj_id = int(scope_val.split(':', 1)[1])
            Assignment.objects.get_or_create(user=target_user, object_unit_id=obj_id, department=None)
            messages.success(request, 'Объект назначен.')
        else:
            messages.error(request, 'Выберите подразделение или объект из списка.')

    def _action_remove_assignment(self, request):
        """Отзыв привязки подразделения или объекта у пользователя."""
        assignment = get_object_or_404(Assignment, pk=request.POST.get('assignment_id'))
        assignment.delete()
        messages.success(request, 'Назначение удалено.')
