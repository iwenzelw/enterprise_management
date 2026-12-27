"""Сервисный слой графиков работ и табеля с автоматическим пересчётом начислений."""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from access.permissions import Permission, has_permission
from employees.models import Employee
from finance.services import clean_text, recalculate_employee_period
from organization.models import ObjectUnit
from .models import Schedule, ShiftType, WorkEntry

# Нерабочие отметки, для которых часы всегда равны 0
ZERO_HOUR_SHIFTS = {
    ShiftType.VACATION,
    ShiftType.SICK_LEAVE,
    ShiftType.ABSENCE,
    ShiftType.DAY_OFF,
    ShiftType.HOLIDAY,
}

def parse_hours(raw_hours, shift: str) -> Decimal:
    """Валидация часов смены (только числа, без букв; для нерабочих отметок возвращает 0.00)."""
    if shift in ZERO_HOUR_SHIFTS:
        return Decimal('0.00')

    cleaned = str(raw_hours or '').strip().replace(' ', '').replace(',', '.')
    if not cleaned:
        raise ValidationError('Укажите количество отработанных часов.')
    try:
        hours = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValidationError('Часы: допускаются только цифры.') from exc

    if not hours.is_finite() or hours <= Decimal('0.00') or hours > Decimal('24.00'):
        raise ValidationError('Количество часов за смену должно быть от 0.5 до 24.')

    return hours.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

@transaction.atomic
def create_schedule(actor, *, object_unit: ObjectUnit, period_start: date, period_end: date) -> tuple[Schedule, bool]:
    """Создаёт график работ по объекту на период."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для создания графика работ.')
    if period_start > period_end:
        raise ValidationError('Дата начала периода не может быть позже даты окончания.')

    return Schedule.objects.get_or_create(
        object_unit=object_unit,
        period_start=period_start,
        period_end=period_end,
        defaults={'created_by': actor, 'updated_by': actor},
    )

@transaction.atomic
def save_work_entry(
    actor,
    *,
    schedule: Schedule,
    employee: Employee,
    work_date: date,
    shift: str = ShiftType.DAY,
    raw_hours='8',
    note: str = '',
) -> tuple[WorkEntry, bool]:
    """Сохраняет отметку в табеле (смену, больничный, отпуск, праздник) и пересчитывает ведомость «на лету»."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для редактирования табеля.')

    if employee.object_unit_id != schedule.object_unit_id:
        raise ValidationError('Сотрудник не закреплён за объектом этого графика.')

    if work_date < schedule.period_start or work_date > schedule.period_end:
        raise ValidationError('Дата отметки выходит за пределы периода графика.')

    hours = parse_hours(raw_hours, shift)
    clean_note = clean_text(note, 255)

    entry, created = WorkEntry.objects.update_or_create(
        schedule=schedule,
        employee=employee,
        date=work_date,
        defaults={
            'hours': hours,
            'shift': shift,
            'note': clean_note,
            'updated_by': actor,
        },
    )
    if created:
        entry.created_by = actor
        entry.save(update_fields=['created_by'])

    # Автоматический пересчёт финансовой ведомости сотрудника за период графика
    recalculate_employee_period(
        employee,
        schedule.period_start,
        schedule.period_end,
        actor=actor,
        auto_only=True,
    )
    return entry, created

@transaction.atomic
def delete_work_entry(actor, *, entry: WorkEntry) -> None:
    """Удаляет запись из табеля и сразу пересчитывает ведомость сотрудника за период."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для удаления записей из табеля.')

    employee = entry.employee
    period_start = entry.schedule.period_start
    period_end = entry.schedule.period_end
    entry.delete()

    recalculate_employee_period(
        employee,
        period_start,
        period_end,
        actor=actor,
        auto_only=True,
    )
