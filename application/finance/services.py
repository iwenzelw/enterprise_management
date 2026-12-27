"""Единый расчётный и сервисный слой финансового учёта (Оклад / Сутки / Час)."""

import calendar
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q

from access.permissions import Permission, has_permission
from employees.models import Employee
from scheduling.models import CalendarDay, CalendarDayType, ShiftType, WorkEntry
from .models import Payment, PaymentRate, Payout, PettyCash

MAX_MONEY = Decimal('99999999.99')

# Коэффициенты оплаты для рабочих смен
SHIFT_MULTIPLIERS: dict[str, Decimal] = {
    ShiftType.DAY: Decimal('1.00'),
    ShiftType.NIGHT: Decimal('1.20'),
    ShiftType.OVERTIME: Decimal('1.50'),
    ShiftType.HOLIDAY_WORK: Decimal('2.00'),
    ShiftType.BUSINESS_TRIP: Decimal('1.00'),
    ShiftType.VACATION: Decimal('0.00'),
    ShiftType.SICK_LEAVE: Decimal('0.00'),
    ShiftType.ABSENCE: Decimal('0.00'),
    ShiftType.DAY_OFF: Decimal('0.00'),
    ShiftType.HOLIDAY: Decimal('0.00'),
}

# Отметки, которые засчитываются как отработанный день (явка)
WORK_SHIFTS = {
    ShiftType.DAY,
    ShiftType.NIGHT,
    ShiftType.OVERTIME,
    ShiftType.HOLIDAY_WORK,
    ShiftType.BUSINESS_TRIP,
}

def parse_money(raw_value, *, allow_zero: bool = False, field_label: str = 'Сумма') -> Decimal:
    """Строгий парсинг и валидация денежной суммы (только цифры, без букв и в пределах лимита)."""
    if isinstance(raw_value, Decimal):
        val = raw_value
    else:
        cleaned = str(raw_value or '').strip().replace(' ', '').replace(',', '.')
        if not cleaned:
            raise ValidationError(f'{field_label}: значение не может быть пустым.')
        try:
            val = Decimal(cleaned)
        except InvalidOperation as exc:
            raise ValidationError(f'{field_label}: допускаются только цифры и десятичный разделитель.') from exc

    if not val.is_finite():
        raise ValidationError(f'{field_label}: некорректное число.')
    if allow_zero and val < Decimal('0.00'):
        raise ValidationError(f'{field_label}: значение не может быть отрицательным.')
    if not allow_zero and val <= Decimal('0.00'):
        raise ValidationError(f'{field_label}: сумма должна быть больше нуля.')
    if val > MAX_MONEY:
        raise ValidationError(f'{field_label}: превышено максимально допустимое значение ({MAX_MONEY}).')

    return val.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

def clean_text(raw_value: str | None, max_len: int = 255) -> str:
    """Очищает текстовое поле от пробелов по краям и жёстко ограничивает длину."""
    return (raw_value or '').strip()[:max_len]

def get_month_workdays_norm(year: int, month: int) -> int:
    """Возвращает норму рабочих дней для указанного месяца и года (по календарю или 5-дневке)."""
    _, days_in_month = calendar.monthrange(year, month)
    first_day = date(year, month, 1)
    last_day = date(year, month, days_in_month)

    cal_days = {
        cd.date: cd.day_type
        for cd in CalendarDay.objects.filter(date__gte=first_day, date__lte=last_day)
    }

    workdays = 0
    for day_num in range(1, days_in_month + 1):
        current = date(year, month, day_num)
        if current in cal_days:
            if cal_days[current] in (CalendarDayType.WORKDAY, CalendarDayType.SHORT_DAY):
                workdays += 1
        elif current.weekday() < 5:
            workdays += 1
    return max(workdays, 1)

def get_effective_rate(employee: Employee, on_date: date | None = None) -> PaymentRate | None:
    """Находит действующий тариф: приоритет у личной ставки сотрудника, затем ставка его объекта."""
    target_date = on_date or date.today()
    date_filter = Q(valid_from__isnull=True) | Q(valid_from__lte=target_date)
    date_filter &= Q(valid_to__isnull=True) | Q(valid_to__gte=target_date)

    emp_rate = (
        PaymentRate.objects.filter(
            date_filter,
            scope_type=PaymentRate.ScopeType.EMPLOYEE,
            scope_id=employee.id,
        )
        .order_by('-valid_from', '-id')
        .first()
    )
    if emp_rate:
        return emp_rate

    if employee.object_unit_id:
        return (
            PaymentRate.objects.filter(
                date_filter,
                scope_type=PaymentRate.ScopeType.OBJECT_UNIT,
                scope_id=employee.object_unit_id,
            )
            .order_by('-valid_from', '-id')
            .first()
        )
    return None

def calculate_entries_summary(
    entries,
    rate_obj: PaymentRate | None,
    workdays_norm: int = 22,
) -> dict[str, Decimal | int]:
    """Считает отработанные дни, часы и сумму начисления с учётом вида тарифа (Оклад/Сутки/Час)."""
    work_days = 0
    total_hours = Decimal('0.00')
    total_amount = Decimal('0.00')

    for entry in entries:
        if entry.shift in WORK_SHIFTS:
            work_days += 1
            total_hours += entry.hours

        if not rate_obj:
            continue

        multiplier = SHIFT_MULTIPLIERS.get(entry.shift, Decimal('0.00'))
        if multiplier <= Decimal('0.00'):
            continue

        if rate_obj.rate_type == PaymentRate.RateType.HOURLY:
            total_amount += entry.hours * rate_obj.rate * multiplier
        elif rate_obj.rate_type == PaymentRate.RateType.DAILY:
            total_amount += rate_obj.rate * multiplier
        elif rate_obj.rate_type == PaymentRate.RateType.SALARY:
            day_cost = rate_obj.rate / Decimal(workdays_norm)
            total_amount += day_cost * multiplier

    return {
        'work_days': work_days,
        'total_hours': total_hours.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
        'amount': total_amount.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP),
    }

def calculate_previous_debt(employee: Employee, before_date: date) -> Decimal:
    """Возвращает переходящий долг (или переплату) с предыдущего закрытого периода."""
    last_payment = (
        Payment.objects.filter(employee=employee, period_end__lt=before_date)
        .prefetch_related('payouts')
        .order_by('-period_end', '-id')
        .first()
    )
    if not last_payment:
        return Decimal('0.00')
    return last_payment.balance_due.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

@transaction.atomic
def set_rate(
    actor,
    *,
    scope_type: str,
    scope_id: int,
    rate,
    rate_type: str = PaymentRate.RateType.HOURLY,
    valid_from=None,
    valid_to=None,
) -> PaymentRate:
    """Назначает новую ставку (Почасовая / Посуточная / Оклад) на объект или сотрудника."""
    if not has_permission(actor, Permission.SET_RATES):
        raise PermissionDenied('Недостаточно прав для назначения ставок.')

    rate_val = parse_money(rate, allow_zero=False, field_label='Сумма тарифа')
    if valid_from and valid_to and valid_from > valid_to:
        raise ValidationError('Дата начала действия ставки не может быть позже даты окончания.')

    return PaymentRate.objects.create(
        scope_type=scope_type,
        scope_id=scope_id,
        rate_type=rate_type,
        rate=rate_val,
        valid_from=valid_from,
        valid_to=valid_to,
        created_by=actor,
        updated_by=actor,
    )

@transaction.atomic
def recalculate_employee_period(
    employee: Employee,
    period_start: date,
    period_end: date,
    *,
    actor=None,
    bonus=None,
    deduction=None,
    comment: str | None = None,
    auto_only: bool = False,
) -> Payment | None:
    """Рассчитывает или пересчитывает «на лету» расчётную ведомость сотрудника за период."""
    if period_start > period_end:
        raise ValidationError('Дата начала периода не может быть позже даты окончания.')

    existing = Payment.objects.filter(
        employee=employee,
        period_start=period_start,
        period_end=period_end,
    ).first()

    rate_obj = get_effective_rate(employee, period_end)
    if not rate_obj:
        if auto_only:
            return None
        raise ValidationError(f'Для сотрудника «{employee.full_name}» и его объекта не задана ставка.')

    entries = list(
        WorkEntry.objects.filter(
            employee=employee,
            date__gte=period_start,
            date__lte=period_end,
        )
    )
    workdays_norm = get_month_workdays_norm(period_start.year, period_start.month)
    summary = calculate_entries_summary(entries, rate_obj, workdays_norm)
    base_sum = summary['amount']

    if not existing and auto_only and base_sum == Decimal('0.00'):
        return None

    bonus_val = (
        parse_money(bonus, allow_zero=True, field_label='Премия')
        if bonus is not None
        else (existing.bonus if existing else Decimal('0.00'))
    )
    deduction_val = (
        parse_money(deduction, allow_zero=True, field_label='Удержание')
        if deduction is not None
        else (existing.deduction if existing else Decimal('0.00'))
    )
    carry_over = calculate_previous_debt(employee, period_start)
    total_accrued = (base_sum + bonus_val - deduction_val).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    clean_comment = clean_text(comment, 255) if comment is not None else (existing.comment if existing else '')

    if existing:
        existing.rate = rate_obj
        existing.carry_over = carry_over
        existing.base_amount = base_sum
        existing.bonus = bonus_val
        existing.deduction = deduction_val
        existing.amount = total_accrued
        existing.comment = clean_comment
        if actor:
            existing.updated_by = actor
        existing.save()
        return existing

    return Payment.objects.create(
        employee=employee,
        rate=rate_obj,
        period_start=period_start,
        period_end=period_end,
        carry_over=carry_over,
        base_amount=base_sum,
        bonus=bonus_val,
        deduction=deduction_val,
        amount=total_accrued,
        comment=clean_comment,
        created_by=actor,
        updated_by=actor,
    )

@transaction.atomic
def make_payout(
    actor,
    *,
    payment: Payment,
    amount,
    payout_date: date,
    payout_type: str = Payout.PayoutType.SALARY,
    comment: str = '',
) -> Payout:
    """Проводит выплату (аванс, зарплату или межрасчёт) по ведомости с точной датой."""
    if not has_permission(actor, Permission.PAYOUT):
        raise PermissionDenied('Недостаточно прав для проведения выплат.')

    amount_val = parse_money(amount, allow_zero=False, field_label='Сумма выплаты')
    return Payout.objects.create(
        payment=payment,
        payout_type=payout_type,
        amount=amount_val,
        date=payout_date,
        accountant=actor,
        comment=clean_text(comment, 255),
        created_by=actor,
        updated_by=actor,
    )

@transaction.atomic
def issue_petty_cash(actor, *, employee: Employee, amount, issued_at: date, report: str = '') -> PettyCash:
    """Выдача подотчётных средств сотруднику с фиксацией даты выдачи."""
    if not has_permission(actor, Permission.PETTY_CASH):
        raise PermissionDenied('Недостаточно прав для выдачи подотчётных средств.')

    amount_val = parse_money(amount, allow_zero=False, field_label='Сумма подотчёта')
    return PettyCash.objects.create(
        employee=employee,
        amount=amount_val,
        issued_at=issued_at,
        report=clean_text(report, 2000),
        accountant=actor,
        created_by=actor,
        updated_by=actor,
    )

@transaction.atomic
def close_petty_cash_report(
    actor,
    *,
    petty_cash: PettyCash,
    spent_amount,
    reported_at: date,
    report: str = '',
) -> PettyCash:
    """Приём отчёта по подотчёту с датой отчёта и суммой по чекам."""
    if not has_permission(actor, Permission.PETTY_CASH):
        raise PermissionDenied('Недостаточно прав для закрытия подотчёта.')

    spent_val = parse_money(spent_amount, allow_zero=True, field_label='Сумма по отчёту')
    petty_cash.spent_amount = spent_val
    petty_cash.reported_at = reported_at
    petty_cash.is_closed = True
    if report:
        petty_cash.report = clean_text(report, 2000)
    petty_cash.updated_by = actor
    petty_cash.save()
    return petty_cash
