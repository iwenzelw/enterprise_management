"""Модель сотрудника предприятия с табельным номером, статусом и привязкой к объекту."""

from django.conf import settings
from django.db import models
from core.models import AuditMixin, SoftDeleteModel, TimeStampedModel
from organization.models import ObjectUnit

class EmployeeStatus(models.TextChoices):
    """Текущий кадровый статус сотрудника."""

    WORKING = 'working', 'Работает'
    VACATION = 'vacation', 'Отпуск'
    SICK_LEAVE = 'sick_leave', 'Больничный'
    WAITING = 'waiting', 'Ожидание объекта'

class Employee(TimeStampedModel, SoftDeleteModel, AuditMixin):
    """Карточка физического сотрудника в штате предприятия."""

    tabel_number = models.CharField(
        'Табельный номер',
        max_length=16,
        blank=True,
        default='',
        db_index=True,
    )
    full_name = models.CharField('ФИО', max_length=255)
    position = models.CharField('Должность', max_length=255, blank=True, default='')
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=EmployeeStatus.choices,
        default=EmployeeStatus.WORKING,
    )
    object_unit = models.ForeignKey(
        ObjectUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees',
        verbose_name='Объект',
    )
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employee_profile',
        verbose_name='Учётная запись',
    )
    is_active = models.BooleanField('Активен', default=True)

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['tabel_number', 'full_name']

    def save(self, *args, **kwargs):
        """Автоматически присваивает 4-значный табельный номер при создании, если он не задан."""
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.tabel_number:
            self.tabel_number = f'{self.pk:04d}'
            super().save(update_fields=['tabel_number'])

    def __str__(self):
        prefix = f'[{self.tabel_number}] ' if self.tabel_number else ''
        return f'{prefix}{self.full_name}'
