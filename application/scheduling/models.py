"""График работы: Schedule (период для объекта) и WorkEntry (смена/часы сотрудника)."""
from django.db import models

from core.models import TimeStampedModel

class Schedule(TimeStampedModel):
    object_unit = models.ForeignKey(
        'organization.ObjectUnit', on_delete=models.CASCADE, related_name='schedules',
    )
    period_start = models.DateField()
    period_end = models.DateField()

    class Meta:
        verbose_name = 'график'
        verbose_name_plural = 'графики'
        unique_together = ('object_unit', 'period_start', 'period_end')

    def __str__(self):
        return f'{self.object_unit} {self.period_start}–{self.period_end}'

class WorkEntry(TimeStampedModel):
    schedule = models.ForeignKey(
        Schedule, on_delete=models.CASCADE, related_name='entries',
    )
    employee = models.ForeignKey(
        'employees.Employee', on_delete=models.CASCADE, related_name='work_entries',
    )
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    shift = models.CharField('смена', max_length=32, blank=True)

    class Meta:
        verbose_name = 'запись графика'
        verbose_name_plural = 'записи графика'
        unique_together = ('schedule', 'employee', 'date')

    def __str__(self):
        return f'{self.employee} {self.date} ({self.hours}ч)'
