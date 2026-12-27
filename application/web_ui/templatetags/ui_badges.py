"""Шаблонные теги для отрисовки иконок ролей и статусов сотрудников."""

from django import template
from web_ui.icons import resolve_employee_icon

register = template.Library()

@register.inclusion_tag('includes/_employee_role_icon.html')
def employee_role_icon(employee):
    """Отрисовывает иконку статуса/роли рядом с ФИО сотрудника (берёт правила из web_ui/icons.py)."""
    return {'icon': resolve_employee_icon(employee)}
