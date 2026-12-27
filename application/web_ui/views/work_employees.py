"""Справочник сотрудников в Рабочей области (/work/employees/) — только просмотр и фильтрация.

Приём в штат, кадровые переводы и увольнение выполняются исключительно
в Административной области (/manage/employees/).
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.views.generic import TemplateView

from access.scoping import scope_employees, scope_objects

class WorkEmployeesView(LoginRequiredMixin, TemplateView):
    """Оперативный справочник сотрудников с фильтром по объекту и поиском по ФИО / таб. №."""

    template_name = 'work/employees/index.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user

        # Строго в рамках назначенных пользователю подразделений и объектов
        employees_qs = scope_employees(user).select_related('object_unit__department', 'user')
        objects_qs = scope_objects(user).select_related('department').order_by('department__name', 'name')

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
            'selected_object_id': object_id,
            'search_query': search,
        })
        return ctx
