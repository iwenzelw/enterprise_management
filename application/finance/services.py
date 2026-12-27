"""Сервисы финансов. Права проверяются здесь."""
from access.permissions import Permission, has_permission
from finance.models import Payment, Payout, PettyCash

def accrue_payment(*, employee, rate, period_start, period_end, amount, actor):
    """Начислить оплату. Делает директор (permission SET_RATES)."""
    if not has_permission(actor, Permission.SET_RATES):
        raise PermissionError('Нет права set_rates')
    return Payment.objects.create(
        employee=employee, rate=rate, period_start=period_start,
        period_end=period_end, amount=amount,
    )

def make_payout(*, payment, accountant, date, comment=''):
    """Выплатить оплату. Делает бухгалтер (permission PAYOUT)."""
    if not has_permission(accountant, Permission.PAYOUT):
        raise PermissionError('Нет права payout')
    return Payout.objects.create(
        payment=payment, accountant=accountant, date=date, comment=comment,
    )

def issue_petty_cash(*, employee, amount, accountant, report='', issued_at=None):
    """Выдать подотчёт. Делает бухгалтер (permission PETTY_CASH)."""
    if not has_permission(accountant, Permission.PETTY_CASH):
        raise PermissionError('Нет права petty_cash')
    return PettyCash.objects.create(
        employee=employee, amount=amount, accountant=accountant,
        report=report, issued_at=issued_at,
    )
