from enum import Enum
from rest_framework.permissions import BasePermission
from accounts.models import UserRole


class Permission(str, Enum):
    MANAGE_STRUCTURE = 'manage_structure'
    MANAGE_USERS = 'manage_users'
    MANAGE_EMPLOYEES = 'manage_employees'
    SET_RATES = 'set_rates'
    PAYOUT = 'payout'
    PETTY_CASH = 'petty_cash'
    SCHEDULE = 'schedule'
    VIEW_ALL = 'view_all'


ROLE_PERMISSIONS: dict[str, set[Permission]] = {
    UserRole.DIRECTOR: set(Permission),
    UserRole.ACCOUNTANT: {
        Permission.SET_RATES,
        Permission.PAYOUT,
        Permission.PETTY_CASH,
        Permission.VIEW_ALL,
    },
    UserRole.HR: {
        Permission.MANAGE_EMPLOYEES,
        Permission.VIEW_ALL,
    },
    UserRole.DEPARTMENT_HEAD: {
        Permission.SCHEDULE,
    },
    UserRole.OBJECT_HEAD: {
        Permission.SCHEDULE,
    },
    UserRole.MASTER: {
        Permission.SCHEDULE,
    },
    UserRole.WORKER: set(),
}


def user_permissions(user) -> set[Permission]:
    if not user or not user.is_authenticated:
        return set()
    if user.is_superuser:
        return set(Permission)
    perms: set[Permission] = set()
    for role in user.active_roles:
        perms |= ROLE_PERMISSIONS.get(role, set())
    return perms


def has_permission(user, perm: Permission) -> bool:
    return perm in user_permissions(user)


class HasAppPermission(BasePermission):
    required_permission: Permission | None = None

    def has_permission(self, request, view) -> bool:
        if self.required_permission is None:
            return bool(request.user and request.user.is_authenticated)
        return has_permission(request.user, self.required_permission)


class CanManageStructure(HasAppPermission):
    required_permission = Permission.MANAGE_STRUCTURE


class CanManageUsers(HasAppPermission):
    required_permission = Permission.MANAGE_USERS


class CanManageEmployees(HasAppPermission):
    required_permission = Permission.MANAGE_EMPLOYEES


class CanSetRates(HasAppPermission):
    required_permission = Permission.SET_RATES


class CanPayout(HasAppPermission):
    required_permission = Permission.PAYOUT


class CanPettyCash(HasAppPermission):
    required_permission = Permission.PETTY_CASH


class CanSchedule(HasAppPermission):
    required_permission = Permission.SCHEDULE
