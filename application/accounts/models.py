"""Пользователь и роли. Только аутентификация и роль — без структуры и скоупа."""
from django.contrib.auth.models import AbstractUser
from django.db import models

class UserRole(models.TextChoices):
    DIRECTOR = 'director', 'Директор'
    ACCOUNTANT = 'accountant', 'Бухгалтер'
    DEPARTMENT_HEAD = 'department_head', 'Руководитель подразделения'
    OBJECT_HEAD = 'object_head', 'Руководитель объекта'
    MASTER = 'master', 'Мастер'
    WORKER = 'worker', 'Работник'

class User(AbstractUser):
    """Кастомный пользователь. Роль хранит только «тип» роли.

    КОНКРЕТНЫЙ СКОУП (какими подразделениями/объектами управляет)
    хранится в access.Assignment, а не здесь.
    """
    role = models.CharField(
        'роль', max_length=32, choices=UserRole.choices,
        default=UserRole.WORKER, db_index=True,
    )

    class Meta:
        verbose_name = 'пользователь'
        verbose_name_plural = 'пользователи'

    def __str__(self):
        return f'{self.get_full_name() or self.username} ({self.get_role_display()})'
