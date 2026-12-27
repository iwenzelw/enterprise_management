"""Модели финансового учёта: 3 типа ставок, ведомости с переносом долга, выплаты и подотчёт."""

from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import AuditMixin, TimeStampedModel

class PaymentRate(TimeStampedModel, AuditMixin):
    """Тарифная ставка (на объект или индивидуально на сотрудника)."""

    class ScopeType(models.TextChoices):
        OBJECT_UNIT = 'object_unit', 'Объект'
        EMPLOYEE = 'employee', 'Сотрудник'

    class RateType(models.TextChoices):
        HOURLY = 'hourly', 'Почасовая (руб./час)'
        DAILY = 'daily', 'Посуточная (руб./смену)'
        SALARY = 'salary', 'Оклад (руб./месяц)'

    scope_type = models.CharField('Тип привязки', max_length=16, choices=ScopeType.choices)
    scope_id = models.PositiveBigIntegerField('ID объекта или сотрудника')
    rate_type = models.CharField(
        'Вид тарифа',
        max_length=16,
        choices=RateType.choices,
        default=RateType.HOURLY,
    )
    rate = models.DecimalField('Сумма тарифа', max_digits=12, decimal_places=2)
    valid_from = models.DateField('Действует с', null=True, blank=True)
    valid_to = models.DateField('Действует по', null=True, blank=True)

    class Meta:
        verbose_name = 'Ставка'
        verbose_name_plural = 'Ставки'

    def __str__(self):
        return f'{self.get_scope_type_display()} #{self.scope_id}: {self.rate} ({self.get_rate_type_display()})'

class Payment(TimeStampedModel, AuditMixin):
    """Расчётная ведомость сотрудника за период с учётом долга с прошлых месяцев, премий и удержаний."""

    employee = models.ForeignKey(
        'employees.Employee',
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name='Сотрудник',
    )
    rate = models.ForeignKey(
        PaymentRate,
        on_delete=models.PROTECT,
        related_name='payments',
        verbose_name='Применённая ставка',
    )
    period_start = models.DateField('Начало периода')
    period_end = models.DateField('Конец периода')

    carry_over = models.DecimalField(
        'Долг / переплата с прошлых периодов',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    base_amount = models.DecimalField(
        'Начислено по табелю',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    bonus = models.DecimalField(
        'Премия / доплата',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    deduction = models.DecimalField(
        'Удержания / штрафы',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    amount = models.DecimalField(
        'Итого начислено за период',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    comment = models.CharField('Примечание к расчёту', max_length=255, blank=True, default='')

    class Meta:
        verbose_name = 'Начисление (ведомость)'
        verbose_name_plural = 'Начисления (ведомости)'
        unique_together = ('employee', 'period_start', 'period_end')

    @property
    def total_payable(self) -> Decimal:
        """Всего к выплате с учётом переходящего долга с прошлого месяца."""
        return self.carry_over + self.amount

    @property
    def paid_amount(self) -> Decimal:
        """Сумма всех проведённых выплат (авансов и зарплаты) по этой ведомости."""
        return sum((p.amount for p in self.payouts.all()), Decimal('0.00'))

    @property
    def balance_due(self) -> Decimal:
        """Остаток долга к выдаче на конец периода (перейдёт в следующий месяц, если не 0)."""
        return self.total_payable - self.paid_amount

    def __str__(self):
        return f'{self.employee} ({self.period_start} — {self.period_end}): {self.total_payable} руб.'

class Payout(TimeStampedModel, AuditMixin):
    """Фактическая выплата по ведомости с точной датой (аванс, зарплата, межрасчёт)."""

    class PayoutType(models.TextChoices):
        ADVANCE = 'advance', 'Аванс'
        SALARY = 'salary', 'Зарплата (остаток)'
        BONUS = 'bonus', 'Премия / межрасчёт'

    payment = models.ForeignKey(
        Payment,
        on_delete=models.PROTECT,
        related_name='payouts',
        verbose_name='Ведомость начисления',
    )
    payout_type = models.CharField(
        'Вид выплаты',
        max_length=16,
        choices=PayoutType.choices,
        default=PayoutType.SALARY,
    )
    amount = models.DecimalField('Сумма выплаты', max_digits=12, decimal_places=2, default=Decimal('0.00'))
    date = models.DateField('Дата выплаты')
    accountant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='payouts',
        verbose_name='Кто выплатил',
    )
    comment = models.CharField('Комментарий', max_length=255, blank=True, default='')

    class Meta:
        verbose_name = 'Выплата'
        verbose_name_plural = 'Выплаты'
        ordering = ['date', 'id']

    def __str__(self):
        return f'{self.get_payout_type_display()} {self.amount} руб. от {self.date}'

class PettyCash(TimeStampedModel, AuditMixin):
    """Подотчётные средства: дата выдачи, сумма, дата отчёта, израсходованная сумма и остаток."""

    employee = models.ForeignKey(
        'employees.Employee',
        on_delete=models.PROTECT,
        related_name='petty_cash',
        verbose_name='Сотрудник',
    )
    amount = models.DecimalField('Выдано (руб.)', max_digits=12, decimal_places=2)
    issued_at = models.DateField('Дата выдачи', null=True, blank=True)
    spent_amount = models.DecimalField(
        'Отчитался по чекам (руб.)',
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
    )
    reported_at = models.DateField('Дата сдачи отчёта', null=True, blank=True)
    is_closed = models.BooleanField('Отчёт принят / закрыт', default=False)
    report = models.TextField('Содержание отчёта', blank=True, default='')
    accountant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='petty_cash',
        verbose_name='Выдал бухгалтер',
    )

    class Meta:
        verbose_name = 'Подотчёт'
        verbose_name_plural = 'Подотчёт'

    @property
    def unspent_balance(self) -> Decimal:
        """Остаток подотчётных средств (положительный — должен вернуть, отрицательный — перерасход)."""
        return self.amount - self.spent_amount

    def __str__(self):
        return f'Подотчёт {self.employee}: {self.amount} руб. от {self.issued_at}'
