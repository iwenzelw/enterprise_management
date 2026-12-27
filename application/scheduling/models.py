"""Модели графиков работ, табеля смен и производственного календаря (праздники и выходные)."""

from decimal import Decimal
from django.db import models
from core.models import AuditMixin, TimeStampedModel
from employees.models import Employee
from organization.models import ObjectUnit

class ShiftType(models.TextChoices):
    """Типы отметок в табеле рабочего времени."""

    DAY = 'day', 'Дневная смена'
    NIGHT = 'night', 'Ночная смена'
    OVERTIME = 'overtime', 'Сверхурочная'
    HOLIDAY_WORK = 'holiday_work', 'Работа в праздник / выходной'
    BUSINESS_TRIP = 'business_trip', 'Командировка'
    VACATION = 'vacation', 'Отпуск'
    SICK_LEAVE = 'sick_leave', 'Больничный'
    ABSENCE = 'absence', 'Неявка / Прогул'
    DAY_OFF = 'day_off', 'Выходной'
    HOLIDAY = 'holiday', 'Праздничный день'

class CalendarDayType(models.TextChoices):
    """Типы дней в производственном календаре."""

    WORKDAY = 'workday', 'Рабочий день'
    WEEKEND = 'weekend', 'Выходной день'
    HOLIDAY = 'holiday', 'Государственный праздник'
    SHORT_DAY = 'short_day', 'Сокращённый предпраздничный день'

class CalendarDay(TimeStampedModel):
    """Производственный календарь для подсветки выходных и праздников в табеле."""

    date = models.DateField('Дата', unique=True, db_index=True)
    day_type = models.CharField(
        'Тип дня',
        max_length=16,
        choices=CalendarDayType.choices,
        default=CalendarDayType.WORKDAY,
    )
    title = models.CharField('Название праздника / примечание', max_length=255, blank=True, default='')

    class Meta:
        verbose_name = 'День производственного календаря'
        verbose_name_plural = 'Производственный календарь'
        ordering = ['date']

    def __str__(self):
        label = self.get_day_type_display()
        return f'{self.date} — {self.title} ({label})' if self.title else f'{self.date} ({label})'

class Schedule(TimeStampedModel, AuditMixin):
    """График работ (табель) по объекту на заданный период."""

    object_unit = models.ForeignKey(
        ObjectUnit,
        on_delete=models.CASCADE,
        related_name='schedules',
        verbose_name='Объект',
    )
    period_start = models.DateField('Начало периода')
    period_end = models.DateField('Конец периода')

    class Meta:
        verbose_name = 'График работ'
        verbose_name_plural = 'Графики работ'
        unique_together = ('object_unit', 'period_start', 'period_end')

    def __str__(self):
        return f'{self.object_unit} ({self.period_start} — {self.period_end})'

class WorkEntry(TimeStampedModel, AuditMixin):
    """Запись в табеле за конкретный день сотрудника (смена, праздник, отпуск, больничный, неявка)."""

    schedule = models.ForeignKey(
        Schedule,
        on_delete=models.CASCADE,
        related_name='entries',
        verbose_name='График',
    )
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='work_entries',
        verbose_name='Сотрудник',
    )
    date = models.DateField('Дата')
    hours = models.DecimalField('Часы', max_digits=5, decimal_places=2, default=Decimal('0.00'))
    shift = models.CharField(
        'Отметка / Смена',
        max_length=20,
        choices=ShiftType.choices,
        default=ShiftType.DAY,
    )
    note = models.CharField('Примечание', max_length=255, blank=True, default='')

    class Meta:
        verbose_name = 'Запись табеля'
        verbose_name_plural = 'Записи табеля'
        unique_together = ('schedule', 'employee', 'date')

    def __str__(self):
        return f'{self.employee} — {self.date}: {self.get_shift_display()} ({self.hours} ч.)'
