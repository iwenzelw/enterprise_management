"""Сервисный слой табеля Т-13: разбор кодов ячеек, автозаполнение месяца и пересчёт начислений."""

import calendar
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from access.permissions import Permission, has_permission
from employees.models import Employee
from finance.services import clean_text, recalculate_employee_period
from organization.models import ObjectUnit
from .models import CalendarDay, CalendarDayType, Schedule, ShiftType, WorkEntry

# Соответствие буквенных кодов Т-13 типам отметок
CODE_TO_SHIFT: dict[str, str] = {
    'В': ShiftType.DAY_OFF,
    'П': ShiftType.HOLIDAY,
    'Б': ShiftType.SICK_LEAVE,
    'ОТ': ShiftType.VACATION,
    'К': ShiftType.BUSINESS_TRIP,
    'НН': ShiftType.ABSENCE,
    'Н': ShiftType.NIGHT,
    'С': ShiftType.OVERTIME,
    'РВ': ShiftType.HOLIDAY_WORK,
}

SHIFT_TO_CODE: dict[str, str] = {
    ShiftType.DAY_OFF: 'В',
    ShiftType.HOLIDAY: 'П',
    ShiftType.SICK_LEAVE: 'Б',
    ShiftType.VACATION: 'ОТ',
    ShiftType.BUSINESS_TRIP: 'К',
    ShiftType.ABSENCE: 'НН',
}

ZERO_HOUR_SHIFTS = {
    ShiftType.VACATION,
    ShiftType.SICK_LEAVE,
    ShiftType.ABSENCE,
    ShiftType.DAY_OFF,
    ShiftType.HOLIDAY,
}

def parse_tabel_cell(raw_value: str | None) -> tuple[str, Decimal] | None:
    """Разбирает значение ячейки табеля Т-13 в (тип_отметки, часы).

    Примеры:
    - '' -> None (очистка ячейки)
    - '8' или '11.5' -> (ShiftType.DAY, Decimal('8.00'))
    - 'В', 'Б', 'ОТ', 'НН', 'П' -> (соответствующий ShiftType, Decimal('0.00'))
    - 'К' -> (ShiftType.BUSINESS_TRIP, Decimal('8.00'))
    """
    text = (raw_value or '').strip().upper().replace(',', '.')
    if not text:
        return None

    if text in CODE_TO_SHIFT:
        shift = CODE_TO_SHIFT[text]
        hours = Decimal('8.00') if shift == ShiftType.BUSINESS_TRIP else Decimal('0.00')
        return shift, hours

    try:
        hours = Decimal(text)
    except InvalidOperation as exc:
        raise ValidationError(
            f'Неизвестное значение «{raw_value}». Укажите часы (например 8) или код (В, Б, ОТ, К, НН, П).'
        ) from exc

    if not hours.is_finite() or hours < Decimal('0.00') or hours > Decimal('24.00'):
        raise ValidationError('Количество часов должно быть от 0 до 24.')

    if hours == Decimal('0.00'):
        return None

    return ShiftType.DAY, hours.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def format_tabel_cell(entry: WorkEntry | None) -> str:
    """Форматирует запись табеля для отображения в ячейке матрицы 1..31."""
    if not entry:
        return ''
    if entry.shift in SHIFT_TO_CODE:
        return SHIFT_TO_CODE[entry.shift]
    # Убираем лишние нули после запятой (8.00 -> 8, 8.50 -> 8.5)
    normalized = entry.hours.normalize()
    return format(normalized, 'f')

def get_or_create_month_schedule(actor, *, object_unit: ObjectUnit, year: int, month: int) -> Schedule:
    """Находит или создаёт график (табель) для объекта на указанный календарный месяц."""
    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    schedule, _ = Schedule.objects.get_or_create(
        object_unit=object_unit,
        period_start=period_start,
        period_end=period_end,
        defaults={'created_by': actor, 'updated_by': actor},
    )
    return schedule

@transaction.atomic
def save_tabel_matrix(
    actor,
    *,
    employees: list[Employee],
    year: int,
    month: int,
    cell_data: dict[tuple[int, int], str],
) -> None:
    """Массово сохраняет изменения сетки табеля Т-13 и пересчитывает ведомости сотрудников «на лету»."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для редактирования табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    # Кэшируем графики по объектам, чтобы не создавать лишних запросов
    schedules_by_obj: dict[int, Schedule] = {}
    affected_employees: set[int] = set()

    for emp in employees:
        if not emp.object_unit_id:
            continue

        if emp.object_unit_id not in schedules_by_obj:
            schedules_by_obj[emp.object_unit_id] = get_or_create_month_schedule(
                actor, object_unit=emp.object_unit, year=year, month=month
            )
        schedule = schedules_by_obj[emp.object_unit_id]

        for day_num in range(1, days_in_month + 1):
            key = (emp.id, day_num)
            if key not in cell_data:
                continue

            parsed = parse_tabel_cell(cell_data[key])
            work_date = date(year, month, day_num)

            if parsed is None:
                deleted_count, _ = WorkEntry.objects.filter(
                    schedule=schedule, employee=emp, date=work_date
                ).delete()
                if deleted_count:
                    affected_employees.add(emp.id)
            else:
                shift, hours = parsed
                entry, created = WorkEntry.objects.update_or_create(
                    schedule=schedule,
                    employee=emp,
                    date=work_date,
                    defaults={
                        'shift': shift,
                        'hours': hours,
                        'updated_by': actor,
                    },
                )
                if created:
                    entry.created_by = actor
                    entry.save(update_fields=['created_by'])
                affected_employees.add(emp.id)

    # Пересчитываем финансовые ведомости всех затронутых сотрудников
    for emp in employees:
        if emp.id in affected_employees:
            recalculate_employee_period(emp, period_start, period_end, actor=actor, auto_only=True)

@transaction.atomic
def fill_month_by_schedule(actor, *, employees: list[Employee], year: int, month: int) -> None:
    """Автоматически заполняет месяц (8 ч. в рабочие дни, В/П в выходные и праздники)."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для заполнения табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    cal_days = {
        cd.date: cd.day_type
        for cd in CalendarDay.objects.filter(date__gte=period_start, date__lte=period_end)
    }

    schedules_by_obj: dict[int, Schedule] = {}
    for emp in employees:
        if not emp.object_unit_id:
            continue
        if emp.object_unit_id not in schedules_by_obj:
            schedules_by_obj[emp.object_unit_id] = get_or_create_month_schedule(
                actor, object_unit=emp.object_unit, year=year, month=month
            )
        schedule = schedules_by_obj[emp.object_unit_id]

        for day_num in range(1, days_in_month + 1):
            work_date = date(year, month, day_num)
            day_type = cal_days.get(work_date)

            if day_type == CalendarDayType.HOLIDAY:
                shift, hours = ShiftType.HOLIDAY, Decimal('0.00')
            elif day_type == CalendarDayType.WEEKEND or (day_type is None and work_date.weekday() >= 5):
                shift, hours = ShiftType.DAY_OFF, Decimal('0.00')
            elif day_type == CalendarDayType.SHORT_DAY:
                shift, hours = ShiftType.DAY, Decimal('7.00')
            else:
                shift, hours = ShiftType.DAY, Decimal('8.00')

            entry, created = WorkEntry.objects.update_or_create(
                schedule=schedule,
                employee=emp,
                date=work_date,
                defaults={'shift': shift, 'hours': hours, 'updated_by': actor},
            )
            if created:
                entry.created_by = actor
                entry.save(update_fields=['created_by'])

        recalculate_employee_period(emp, period_start, period_end, actor=actor, auto_only=True)

@transaction.atomic
def clear_month_tabel(actor, *, employees: list[Employee], year: int, month: int) -> None:
    """Очищает все отметки табеля за выбранный месяц для переданного списка сотрудников."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для очистки табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    emp_ids = [e.id for e in employees]
    WorkEntry.objects.filter(
        employee_id__in=emp_ids,
        date__gte=period_start,
        date__lte=period_end,
    ).delete()

    for emp in employees:
        recalculate_employee_period(emp, period_start, period_end, actor=actor, auto_only=True)

def get_or_create_month_schedule(actor, *, object_unit: ObjectUnit, year: int, month: int) -> Schedule:
    """Находит или создаёт график на полный календарный месяц (с 1-го по последнее число)."""
    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    schedule, _ = Schedule.objects.get_or_create(
        object_unit=object_unit,
        period_start=period_start,
        period_end=period_end,
        defaults={'created_by': actor, 'updated_by': actor},
    )
    return schedule

@transaction.atomic
def save_tabel_matrix(
    actor,
    *,
    employees: list[Employee],
    year: int,
    month: int,
    post_data,
) -> int:
    """Сохраняет всю матрицу ячеек табеля Т-13 за месяц и пересчитывает ведомости «на лету»."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для сохранения табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)
    updated_count = 0

    for emp in employees:
        if not emp.object_unit:
            continue

        schedule = get_or_create_month_schedule(
            actor, object_unit=emp.object_unit, year=year, month=month
        )
        changed = False

        for day_num in range(1, days_in_month + 1):
            field_name = f'cell_{emp.id}_{day_num}'
            if field_name not in post_data:
                continue

            parsed = parse_tabel_cell(post_data.get(field_name))
            work_date = date(year, month, day_num)
            existing = WorkEntry.objects.filter(
                schedule=schedule, employee=emp, date=work_date
            ).first()

            if parsed is None:
                if existing:
                    existing.delete()
                    changed = True
                    updated_count += 1
            else:
                shift, hours = parsed
                if existing:
                    if existing.shift != shift or existing.hours != hours:
                        existing.shift = shift
                        existing.hours = hours
                        existing.updated_by = actor
                        existing.save(update_fields=['shift', 'hours', 'updated_by', 'updated_at'])
                        changed = True
                        updated_count += 1
                else:
                    WorkEntry.objects.create(
                        schedule=schedule,
                        employee=emp,
                        date=work_date,
                        shift=shift,
                        hours=hours,
                        created_by=actor,
                        updated_by=actor,
                    )
                    changed = True
                    updated_count += 1

        if changed:
            recalculate_employee_period(
                emp, period_start, period_end, actor=actor, auto_only=True
            )

    return updated_count

@transaction.atomic
def fill_month_by_schedule(actor, *, employees: list[Employee], year: int, month: int) -> None:
    """Заполняет месяц по стандартному графику: 8 ч. в рабочие дни, В/П в выходные и праздники."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для заполнения табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    cal_days = {
        cd.date: cd.day_type
        for cd in CalendarDay.objects.filter(date__gte=period_start, date__lte=period_end)
    }

    for emp in employees:
        if not emp.object_unit:
            continue

        schedule = get_or_create_month_schedule(
            actor, object_unit=emp.object_unit, year=year, month=month
        )

        for day_num in range(1, days_in_month + 1):
            work_date = date(year, month, day_num)
            day_type = cal_days.get(work_date)

            if day_type == CalendarDayType.HOLIDAY:
                shift, hours = ShiftType.HOLIDAY, Decimal('0.00')
            elif day_type == CalendarDayType.WEEKEND or (day_type is None and work_date.weekday() >= 5):
                shift, hours = ShiftType.DAY_OFF, Decimal('0.00')
            elif day_type == CalendarDayType.SHORT_DAY:
                shift, hours = ShiftType.DAY, Decimal('7.00')
            else:
                shift, hours = ShiftType.DAY, Decimal('8.00')

            WorkEntry.objects.update_or_create(
                schedule=schedule,
                employee=emp,
                date=work_date,
                defaults={
                    'shift': shift,
                    'hours': hours,
                    'created_by': actor,
                    'updated_by': actor,
                },
            )

        recalculate_employee_period(
            emp, period_start, period_end, actor=actor, auto_only=True
        )

@transaction.atomic
def clear_month_tabel(actor, *, employees: list[Employee], year: int, month: int) -> None:
    """Очищает все отметки за выбранный месяц для переданного списка сотрудников."""
    if not has_permission(actor, Permission.SCHEDULE):
        raise PermissionDenied('Недостаточно прав для очистки табеля.')

    _, days_in_month = calendar.monthrange(year, month)
    period_start = date(year, month, 1)
    period_end = date(year, month, days_in_month)

    for emp in employees:
        WorkEntry.objects.filter(
            employee=emp, date__gte=period_start, date__lte=period_end
        ).delete()
        recalculate_employee_period(
            emp, period_start, period_end, actor=actor, auto_only=True
        )
