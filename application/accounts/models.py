from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    DIRECTOR = 'director', 'Директор'
    ACCOUNTANT = 'accountant', 'Бухгалтер'
    HR = 'hr', 'Кадровик'
    DEPARTMENT_HEAD = 'department_head', 'Руководитель подразделения'
    OBJECT_HEAD = 'object_head', 'Руководитель объекта'
    MASTER = 'master', 'Мастер'
    WORKER = 'worker', 'Работник'


class User(AbstractUser):
    roles = models.JSONField(
        'Роли',
        default=list,
        blank=True,
        help_text='Список кодов ролей пользователя (например, ["department_head", "hr"])',
    )

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    @property
    def active_roles(self) -> list[str]:
        if isinstance(self.roles, list) and self.roles:
            return self.roles
        return [UserRole.WORKER]

    def has_role(self, role: str) -> bool:
        return role in self.active_roles

    def get_roles_display(self) -> str:
        if self.is_superuser and not self.roles:
            return 'Администратор'
        labels = dict(UserRole.choices)
        return ', '.join(labels.get(r, r) for r in self.active_roles)

    @property
    def can_access_manage(self) -> bool:
        return self.is_superuser or self.has_role(UserRole.DIRECTOR)

    def __str__(self):
        full = self.get_full_name()
        roles_str = self.get_roles_display()
        return f'{full} ({roles_str})' if full else f'{self.username} ({roles_str})'
