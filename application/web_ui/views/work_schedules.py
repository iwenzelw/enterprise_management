"""Представления графиков работ и табеля в Рабочей области (/work/schedules/)."""

from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView

from access.permissions import Permission, has_permission
from access.scoping import scope_employees, scope_objects, scope_schedules
from scheduling.models import Schedule, ShiftType, WorkEntry
from scheduling.services import create_schedule, delete_work_entry, save_work_entry

class WorkSchedulesListView(LoginRequiredMixin, TemplateView):
    """Список графиков работ (/work/schedules/) и форма создания нового графика на период."""

    template_name = 'work/schedules/list.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        today = date.today()
        ctx.update({
            'schedules_list': scope_schedules(user)
            .select_related('object_unit__department', 'created_by')
            .order_by('-period_start', 'object_unit__name'),
            'objects_list': scope_objects(user)
            .select_related('department__company')
            .order_by('department__name', 'name'),
            'can_schedule': has_permission(user, Permission.SCHEDULE),
            'default_start': today.replace(day=1).isoformat(),
            'default_end': today.isoformat(),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')
        if action == 'create_schedule':
            self._action_create_schedule(request)
        elif action == 'delete_schedule':
            self._action_delete_schedule(request)
        return redirect('work_schedules')

    def _action_create_schedule(self, request):
        object_id = request.POST.get('object_unit_id')
        start_raw = request.POST.get('period_start', '').strip()
        end_raw = request.POST.get('period_end', '').strip()

        if not (object_id and start_raw and end_raw):
            messages.error(request, 'Выберите объект и укажите даты периода.')
            return

        obj = scope_objects(request.user).filter(pk=int(object_id)).first()
        if not obj:
            messages.error(request, 'Выбранный объект недоступен.')
            return

        try:
            _, created = create_schedule(
                request.user,
                object_unit=obj,
                period_start=date.fromisoformat(start_raw),
                period_end=date.fromisoformat(end_raw),
            )
            if created:
                messages.success(request, f'График для объекта «{obj.name}» создан.')
            else:
                messages.info(request, 'График на этот период для выбранного объекта уже существует.')
        except (ValidationError, PermissionDenied, ValueError) as exc:
            messages.error(request, str(exc))

    def _action_delete_schedule(self, request):
        if not has_permission(request.user, Permission.SCHEDULE):
            messages.error(request, 'Недостаточно прав для удаления графика.')
            return
        schedule = get_object_or_404(scope_schedules(request.user), pk=request.POST.get('schedule_id'))
        schedule.delete()
        messages.success(request, 'График работ удалён.')

class WorkScheduleDetailView(LoginRequiredMixin, TemplateView):
    """Детальная страница графика / табеля (/work/schedules/<pk>/)."""

    template_name = 'work/schedules/detail.html'

    def get_schedule(self):
        return get_object_or_404(
            scope_schedules(self.request.user).select_related('object_unit__department'),
            pk=self.kwargs['pk'],
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        schedule = self.get_schedule()
        entries = (
            WorkEntry.objects.filter(schedule=schedule)
            .select_related('employee')
            .order_by('date', 'employee__full_name')
        )
        ctx.update({
            'schedule': schedule,
            'entries': entries,
            'object_employees': scope_employees(user)
            .filter(object_unit=schedule.object_unit)
            .order_by('full_name'),
            'shift_choices': ShiftType.choices,
            'total_hours': sum((e.hours for e in entries), Decimal('0.00')),
            'can_schedule': has_permission(user, Permission.SCHEDULE),
            'default_date': schedule.period_start.isoformat(),
        })
        return ctx

    def post(self, request, *args, **kwargs):
        schedule = self.get_schedule()
        action = request.POST.get('action')
        if action == 'add_entry':
            self._action_add_entry(request, schedule)
        elif action == 'delete_entry':
            self._action_delete_entry(request, schedule)
        return redirect('work_schedule_detail', pk=schedule.pk)

    def _action_add_entry(self, request, schedule):
        employee_id = request.POST.get('employee_id')
        date_raw = request.POST.get('date', '').strip()
        if not (employee_id and date_raw):
            messages.error(request, 'Выберите сотрудника и дату.')
            return

        emp = scope_employees(request.user).filter(
            pk=int(employee_id), object_unit=schedule.object_unit
        ).first()
        if not emp:
            messages.error(request, 'Сотрудник не закреплён за этим объектом.')
            return

        try:
            entry, created = save_work_entry(
                request.user,
                schedule=schedule,
                employee=emp,
                work_date=date.fromisoformat(date_raw),
                shift=request.POST.get('shift', ShiftType.DAY),
                raw_hours=request.POST.get('hours', '0'),
                note=request.POST.get('note', ''),
            )
            verb = 'добавлена' if created else 'обновлена'
            messages.success(
                request,
                f'Отметка {verb}: {emp.full_name} ({entry.date} — {entry.get_shift_display()}, {entry.hours} ч.).',
            )
        except (ValidationError, PermissionDenied, ValueError) as exc:
            messages.error(request, str(exc))

    def _action_delete_entry(self, request, schedule):
        entry = get_object_or_404(WorkEntry, schedule=schedule, pk=request.POST.get('entry_id'))
        try:
            delete_work_entry(request.user, entry=entry)
            messages.success(request, 'Запись из табеля удалена, ведомость пересчитана.')
        except PermissionDenied as exc:
            messages.error(request, str(exc))
