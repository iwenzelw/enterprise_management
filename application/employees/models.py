"""Сотрудник — человек, закреплённый за объектом."""
from django.conf import settings
from django.db import models

from core.models import TimeStampedModel, SoftDeleteModel, AuditMixin

class Employee(TimeStampedModel, SoftDeleteModel, AuditMixin):
    object_unit = models.ForeignKey(
        'organization.ObjectUnit', on_delete=models.PROTECT, related_name='employees',
    )
    full_name = models.CharField('ФИО', max_length=255)
    position = models.CharField('должность', max_length=128, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='employee_profile',
        help_text='Аккаунт для входа, если сотруднику нужен личный кабинет.',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'сотрудник'
        verbose_name_plural = 'сотрудники'

    def __str__(self):
        return self.full_name
