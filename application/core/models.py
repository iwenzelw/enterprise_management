"""Фундаментальные абстракции: метки времени, мягкое удаление, автоматический аудит и компания."""

from django.db import models
from django.utils import timezone
from .audit import get_current_user

class TimeStampedModel(models.Model):
    """Базовый миксин даты создания и последнего обновления записи."""

    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        abstract = True

class SoftDeleteModel(models.Model):
    """Базовый миксин мягкого удаления (без физического удаления строки из БД)."""

    is_deleted = models.BooleanField('Удалено', default=False, db_index=True)
    deleted_at = models.DateTimeField('Дата удаления', null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        """Помечает запись удалённой и фиксирует автора удаления, если модель использует AuditMixin."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        fields = ['is_deleted', 'deleted_at']
        if hasattr(self, 'updated_by'):
            user = get_current_user()
            if user is not None:
                self.updated_by = user
                fields.append('updated_by')
        self.save(update_fields=fields)

class AuditMixin(models.Model):
    """Автоматически записывает created_by и updated_by при каждом сохранении модели."""

    created_by = models.ForeignKey(
        'accounts.User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
        editable=False,
        verbose_name='Кто создал',
    )
    updated_by = models.ForeignKey(
        'accounts.User',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='+',
        editable=False,
        verbose_name='Кто изменил',
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        user = get_current_user()
        if user is not None:
            if not self.pk and not self.created_by_id:
                self.created_by = user
            self.updated_by = user
            update_fields = kwargs.get('update_fields')
            if update_fields is not None:
                fields = set(update_fields)
                fields.add('updated_by')
                if not self.pk:
                    fields.add('created_by')
                kwargs['update_fields'] = list(fields)
        super().save(*args, **kwargs)

class Company(TimeStampedModel):
    """Корневой объект: предприятие."""

    name = models.CharField('Название', max_length=255)
    inn = models.CharField('ИНН', max_length=32, blank=True, default='')
    is_active = models.BooleanField('Активно', default=True)

    class Meta:
        verbose_name = 'Предприятие'
        verbose_name_plural = 'Предприятия'

    def __str__(self):
        return self.name
