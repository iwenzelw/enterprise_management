"""Атомарные permissions и RBAC-проверка.

Правило: нигде в проекте не пишем `if user.role == 'director'`.
Используем `has_permission(user, Permission.X)` или DRF-классы ниже.
"""
from rest_framework.permissions import BasePermission

class Permission:
    """Атомарные разрешения."""
    MANAGE_STRUCTURE = 'manage_structure'   # создание/изменение подразделений/объектов
    MANAGE_USERS = 'manage_users'           # управление пользователями/ролями
    SET_RATES = 'set_rates'                 # задавать/менять ставки и начисления
    PAYOUT = 'payout'                       # проводить выплаты
    PETTY_CASH = 'petty_cash'               # выдавать подотчёт
    SCHEDULE = 'schedule'                   # формировать график (смены/часы)
    VIEW_ALL = 'view_all'                   # видеть всё (директор, бухгалтер)

ROLE_PERMISSIONS = {
    'director': {
        Permission.MANAGE_STRUCTURE,
        Permission.MANAGE_USERS,
        Permission.SET_RATES,
        Permission.SCHEDULE,
        Permission.VIEW_ALL,
    },
    'accountant': {
        Permission.PAYOUT,
        Permission.PETTY_CASH,
        Permission.VIEW_ALL,
    },
    'department_head': {Permission.SCHEDULE},
    'object_head': {Permission.SCHEDULE},
    'master': {Permission.SCHEDULE},
    'worker': set(),
}

def user_permissions(user):
    if not user or not user.is_authenticated:
        return set()
    if getattr(user, 'is_superuser', False):
        return set(ROLE_PERMISSIONS['director'])
    return ROLE_PERMISSIONS.get(getattr(user, 'role', None), set())

def has_permission(user, permission):
    return permission in user_permissions(user)

# --- DRF-классы ---

class HasPermission(BasePermission):
    """Базовый класс: подкласс обязан указать required_permission."""
    required_permission = None

    def has_permission(self, request, view):
        return has_permission(request.user, self.required_permission)

class CanManageStructure(HasPermission):
    required_permission = Permission.MANAGE_STRUCTURE

class CanManageUsers(HasPermission):
    required_permission = Permission.MANAGE_USERS

class CanSetRates(HasPermission):
    required_permission = Permission.SET_RATES

class CanPayout(HasPermission):
    required_permission = Permission.PAYOUT

class CanPettyCash(HasPermission):
    required_permission = Permission.PETTY_CASH

class CanSchedule(HasPermission):
    required_permission = Permission.SCHEDULE
