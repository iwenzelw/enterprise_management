"""Финансы: ставки, начисления, выплаты, подотчёт."""
from django.conf import settings
from django.db import models

from core.models import TimeStampedModel

class PaymentRate(TimeStampedModel):
    """Ставка. Может быть привязана к объекту/сотруднику (задаёт директор)."""
    class ScopeType(models.TextChoices):
        OBJECT_UNIT = 'object_unit', 'Объект'
        EMPLOYEE = 'employee', 'Сотрудник'

    scope_type = models.CharField(max_length=16, choices=ScopeType.choices)
    scope_id = models.PositiveBigIntegerField()
    rate = models.DecimalField('ставка', max_digits=12, decimal_places=2)
    valid_from = models.DateField(null=True, blank=True)
    valid_to = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'ставка'
        verbose_name_plural = 'ставки'

class Payment(TimeStampedModel):
    """Начисление оплаты сотруднику (создаёт директор)."""
    employee = models.ForeignKey(
        'employees.Employee', on_delete=models.PROTECT, related_name='payments',
    )
    rate = models.ForeignKey(
        PaymentRate, on_delete=models.PROTECT, related_name='payments',
    )
    period_start = models.DateField()
    period_end = models.DateField()
    amount = models.DecimalField('сумма', max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'начисление'
        verbose_name_plural = 'начисления'

class Payout(TimeStampedModel):
    """Фактическая выплата (проводит бухгалтер)."""
    payment = models.ForeignKey(
        Payment, on_delete=models.PROTECT, related_name='payouts',
    )
    date = models.DateField()
    accountant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='payouts',
    )
    comment = models.CharField(max_length=255, blank=True)

    class Meta:
        verbose_name = 'выплата'
        verbose_name_plural = 'выплаты'

class PettyCash(TimeStampedModel):
    """Подотчётные/отчётные деньги (выдаёт бухгалтер)."""
    employee = models.ForeignKey(
        'employees.Employee', on_delete=models.PROTECT, related_name='petty_cash',
    )
    amount = models.DecimalField('сумма', max_digits=12, decimal_places=2)
    report = models.TextField('отчёт', blank=True)
    accountant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='petty_cash',
    )
    issued_at = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = 'подотчёт'
        verbose_name_plural = 'подотчёт'
