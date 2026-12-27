"""Контроллер табеля учёта рабочего времени (форма Т-13) в Рабочей области (/work/schedules/).

В этом файле НЕТ финансовых формул и правил разбора кодов — вся логика вынесена
в scheduling/services.py и finance/services.py.
"""

import calendar
from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Q
from django.shortcuts import redirect
from django.views.generic import TemplateView

from access.permissions import Permission, has_permission
from access.scoping import scope_departments, scope_employees, scope_objects
from core.models import Company
from finance.services import (
    calculate_entries_summary,
    get_effective_rate,
    get_month_workdays_norm,
)
from scheduling.models import CalendarDay, CalendarDayType, WorkEntry
from scheduling.services import (
    clear_month_tabel,
    fill_month_by_schedule,
    format_tabel_cell,
    save_tabel_matrix,
)

MONTH_NAMES = [
    (1, 'Январь'), (2, 'Февраль'), (3, 'Март'), (4, 'Апрель'),
    (5, 'Май'), (6, 'Июнь'), (7, 'Июль'), (8, 'Август'),
    (9, 'Сентябрь'), (10, 'Октябрь'), (11, 'Ноябрь'), (12, 'Декабрь'),
]

class TabelT13View(LoginRequiredMixin, TemplateView):
    """Единый экран табеля Т-13: фильтры, матрица 1..31 и живой расчёт начислений."""

    template_name = 'work/schedules/tabel_t13.html'

    def _get_period(self) -> tuple[int, int]:
        """Определяет выбранный год и месяц из GET/POST-параметров (по умолчанию — текущие)."""
        today = date.today()
        try:
            year = int(self.request.GET.get('year') or self.request.POST.get('year') or today.year)
        except ValueError:
            year = today.year
        try:
            month = int(self.request.GET.get('month') or self.request.POST.get('month') or today.month)
            if not 1 <= month <= 12:
                month = today.month
        except ValueError:
            month = today.month
        return year, month

    def _get_filtered_employees(self):
        """Возвращает отфильтрованный список сотрудников строго в области видимости пользователя."""
        user = self.request.user
        qs = scope_employees(user).select_related('object_unit__department', 'user').order_by('tabel_number', 'full_name')

        dept_id = (self.request.GET.get('department_id') or self.request.POST.get('department_id') or '').strip()
        obj_id = (self.request.GET.get('object_id') or self.request.POST.get('object_id') or '').strip()
        search = (self.request.GET.get('q') or '').strip()

        if dept_id.isdigit():
            qs = qs.filter(object_unit__department_id=int(dept_id))
        if obj_id.isdigit():
            qs = qs.filter(object_unit_id=int(obj_id))
        if search:
            qs = qs.filter(Q(full_name__icontains=search) | Q(tabel_number__icontains=search))

        return list(qs), dept_id, obj_id, search

    def get_context_data(self, **kwargs):
        """Готовит матрицу сотрудников x числа месяца 1..31 и итоговые начисления по каждому сотруднику."""
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        year, month = self._get_period()
        _, days_in_month = calendar.monthrange(year, month)
        period_start = date(year, month, 1)
        period_end = date(year, month, days_in_month)

        employees, dept_id, obj_id, search = self._get_filtered_employees()
        departments = scope_departments(user).select_related('company').order_by('name')
        objects = scope_objects(user).select_related('department').order_by('department__name', 'name')
        if dept_id.isdigit():
            objects = objects.filter(department_id=int(dept_id))

        # Заголовки чисел месяца с отметкой выходных и праздников из производственного календаря
        cal_days = {
            cd.date: cd
            for cd in CalendarDay.objects.filter(date__gte=period_start, date__lte=period_end)
        }
        days_header = []
        for d in range(1, days_in_month + 1):
            cur = date(year, month, d)
            cd = cal_days.get(cur)
            is_holiday = bool(cd and cd.day_type == CalendarDayType.HOLIDAY)
            is_weekend = bool(cd and cd.day_type == CalendarDayType.WEEKEND) or (cd is None and cur.weekday() >= 5)
            days_header.append({
                'num': d,
                'is_holiday': is_holiday,
                'is_weekend': is_weekend,
                'title': cd.title if cd else '',
            })

        # Загружаем все отметки табеля за месяц одним запросом к БД
        emp_ids = [e.id for e in employees]
        entries_qs = WorkEntry.objects.filter(
            employee_id__in=emp_ids,
            date__gte=period_start,
            date__lte=period_end,
        )
        entries_map: dict[tuple[int, int], WorkEntry] = {
            (e.employee_id, e.date.day): e for e in entries_qs
        }

        workdays_norm = get_month_workdays_norm(year, month)
        rows = []
        for idx, emp in enumerate(employees, start=1):
            emp_entries = []
            cells = []
            for d_info in days_header:
                entry = entries_map.get((emp.id, d_info['num']))
                if entry:
                    emp_entries.append(entry)
                cells.append({
                    'day': d_info['num'],
                    'value': format_tabel_cell(entry),
                    'is_weekend': d_info['is_weekend'] or d_info['is_holiday'],
                })

            rate_obj = get_effective_rate(emp, period_end)
            summary = calculate_entries_summary(emp_entries, rate_obj, workdays_norm)
            rows.append({
                'index': idx,
                'employee': emp,
                'cells': cells,
                'work_days': summary['work_days'],
                'total_hours': summary['total_hours'],
                'accrued_amount': summary['amount'],
                'has_rate': rate_obj is not None,
                'rate_type': rate_obj.rate_type if rate_obj else '',
                'rate_value': str(rate_obj.rate) if rate_obj else '0',
            })

        selected_dept = departments.filter(pk=int(dept_id)).first() if dept_id.isdigit() else None
        selected_obj = objects.filter(pk=int(obj_id)).first() if obj_id.isdigit() else None

        ctx.update({
            'company': Company.objects.filter(is_active=True).first(),
            'year': year,
            'month': month,
            'month_name': dict(MONTH_NAMES).get(month, ''),
            'months_list': MONTH_NAMES,
            'years_list': [year - 1, year, year + 1],
            'workdays_norm': workdays_norm,
            'days_header': days_header,
            'rows': rows,
            'departments_list': departments,
            'objects_list': objects,
            'selected_dept_id': dept_id,
            'selected_obj_id': obj_id,
            'selected_dept': selected_dept,
            'selected_obj': selected_obj,
            'search_query': search,
            'can_schedule': has_permission(user, Permission.SCHEDULE),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        """Обрабатывает сохранение матрицы ячеек, автозаполнение по графику или очистку месяца."""
        year, month = self._get_period()
        employees, dept_id, obj_id, _ = self._get_filtered_employees()
        action = request.POST.get('action')

        try:
            if action == 'save_tabel':
                cnt = save_tabel_matrix(
                    request.user, employees=employees, year=year, month=month, post_data=request.POST
                )
                messages.success(request, f'Табель сохранён (обновлено ячеек: {cnt}).')
            elif action == 'fill_schedule':
                fill_month_by_schedule(request.user, employees=employees, year=year, month=month)
                messages.success(request, 'Табель заполнен по графику (8 ч. в рабочие дни, В в выходные).')
            elif action == 'clear_tabel':
                clear_month_tabel(request.user, employees=employees, year=year, month=month)
                messages.success(request, 'Табель за выбранный период очищен.')
        except (ValidationError, PermissionDenied) as exc:
            messages.error(request, str(exc))

        query = f'?year={year}&month={month}'
        if dept_id:
            query += f'&department_id={dept_id}'
        if obj_id:
            query += f'&object_id={obj_id}'
        return redirect(f'{request.path}{query}')
