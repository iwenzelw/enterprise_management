"""Скоуп ролей: какими подразделениями/объектами управляет пользователь.

Важно: это отдельная таблица, а не поле у User.
Один пользователь может иметь НЕСКОЛЬКО назначений (подразделений и/или объектов).
"""
from django.conf import settings
from django.db import models

from core.models import TimeStampedModel

class Assignment(TimeStampedModel):
    class ScopeType(models.TextChoices):
        DEPARTMENT = 'department', 'Подразделение'
        OBJECT_UNIT = 'object_unit', 'Объект'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='assignments',
    )
    scope_type = models.CharField('тип скоупа', max_length=16, choices=ScopeType.choices)
    scope_id = models.PositiveBigIntegerField('id скоупа')

    class Meta:
        verbose_name = 'назначение скоупа'
        verbose_name_plural = 'назначения скоупа'
        unique_together = ('user', 'scope_type', 'scope_id')
        indexes = [
            models.Index(fields=['user', 'scope_type']),
            models.Index(fields=['scope_type', 'scope_id']),
        ]

    def __str__(self):
        return f'{self.user} → {self.get_scope_type_display()} #{self.scope_id}'

    @classmethod
    def department_ids_for(cls, user):
        return cls.objects.filter(
            user=user, scope_type=cls.ScopeType.DEPARTMENT
        ).values_list('scope_id', flat=True)

    @classmethod
    def object_ids_for(cls, user):
        return cls.objects.filter(
            user=user, scope_type=cls.ScopeType.OBJECT_UNIT
        ).values_list('scope_id', flat=True)
