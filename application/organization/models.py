"""Структура предприятия: подразделения и объекты (отделы)."""
from django.db import models

from core.models import TimeStampedModel, SoftDeleteModel, AuditMixin

class Department(TimeStampedModel, SoftDeleteModel, AuditMixin):
    """Подразделение (цех)."""
    company = models.ForeignKey(
        'core.Company', on_delete=models.CASCADE, related_name='departments',
    )
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'подразделение'
        verbose_name_plural = 'подразделения'
        unique_together = ('company', 'name')

    def __str__(self):
        return f'{self.company.name} / {self.name}'

class ObjectUnit(TimeStampedModel, SoftDeleteModel, AuditMixin):
    """Объект / отдел внутри подразделения."""
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name='objects',
    )
    name = models.CharField('название', max_length=255)

    class Meta:
        verbose_name = 'объект'
        verbose_name_plural = 'объекты'
        unique_together = ('department', 'name')

    def __str__(self):
        return f'{self.department.name} / {self.name}'
