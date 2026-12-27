"""Единый реестр иконок должностей, ролей и кадровых статусов сотрудников.

Вся логика выбора иконки для сотрудника сосредоточена здесь — в одном месте,
чтобы не дублировать проверки по шаблонам и представлениям.
"""

from accounts.models import UserRole
from employees.models import Employee

# Приоритет отображения иконок по ролям пользователя (сверху вниз — от старшей роли к младшей)
ROLE_ICON_RULES: list[tuple[str, str, str, str]] = [
    # (код_роли, имя_иконки_в__ui_icon.html, css_класс_цвета, всплывающая_подсказка)
    (UserRole.DIRECTOR, 'crown', 'role-icon-director', 'Директор'),
    (UserRole.DEPARTMENT_HEAD, 'crown', 'role-icon-head', 'Руководитель подразделения'),
    (UserRole.OBJECT_HEAD, 'crown', 'role-icon-head', 'Руководитель объекта'),
    (UserRole.MASTER, 'hardhat', 'role-icon-foreman', 'Мастер / Бригадир'),
    (UserRole.ACCOUNTANT, 'wallet', 'role-icon-staff', 'Бухгалтер'),
    (UserRole.HR, 'users', 'role-icon-staff', 'Кадровик'),
]

def resolve_employee_icon(employee: Employee) -> dict[str, str] | None:
    """Возвращает параметры иконки (name, css_class, title) для сотрудника по его ролям."""
    user = getattr(employee, 'user', None)
    if not user:
        return None

    if user.is_superuser:
        return {
            'name': 'crown',
            'css_class': 'role-icon-director',
            'title': 'Администратор / Директор',
        }

    active_roles = set(user.active_roles)
    for role_code, icon_name, css_class, label in ROLE_ICON_RULES:
        if role_code in active_roles:
            return {
                'name': icon_name,
                'css_class': css_class,
                'title': label,
            }
    return None
