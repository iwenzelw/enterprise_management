"""Фундаментальные абстракции. Никаких импортов из других локальных приложений."""
from django.db import models
from django.utils import timezone

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])

class AuditMixin(models.Model):
    """Кто создал / изменил запись. Ссылка на AUTH_USER_MODEL — строкой."""
    created_by = models.ForeignKey(
        'accounts.User', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', editable=False,
    )
    updated_by = models.ForeignKey(
        'accounts.User', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+', editable=False,
    )

    class Meta:
        abstract = True

class Company(TimeStampedModel):
    """Корневой объект: предприятие."""
    name = models.CharField('название', max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'предприятие'
        verbose_name_plural = 'предприятия'

    def __str__(self):
        return self.name
