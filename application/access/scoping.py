"""Фильтрация queryset по скоупу пользователя.

Единственное место, где определяется «какие объекты/сотрудники видны».
ViewSet вызывает `scope_*()` в `get_queryset()`.
"""
from accounts.models import UserRole
from access.models import Assignment
from organization.models import Department, ObjectUnit

def _ids(queryset):
    return queryset.values_list('id', flat=True)

def scope_department_ids(user):
    """ID подразделений, доступных пользователю."""
    if not user or not user.is_authenticated:
        return Department.objects.none().values_list('id', flat=True)

    if user.role == UserRole.DIRECTOR:
        return _ids(Department.objects.all())

    if user.role == UserRole.DEPARTMENT_HEAD:
        return Assignment.department_ids_for(user)

    if user.role == UserRole.OBJECT_HEAD:
        obj_ids = Assignment.object_ids_for(user)
        return _ids(ObjectUnit.objects.filter(id__in=obj_ids))

    return Department.objects.none().values_list('id', flat=True)

def scope_object_ids(user):
    """ID объектов, доступных пользователю."""
    if not user or not user.is_authenticated:
        return ObjectUnit.objects.none().values_list('id', flat=True)

    if user.role in (UserRole.DIRECTOR, UserRole.ACCOUNTANT):
        return _ids(ObjectUnit.objects.all())

    if user.role == UserRole.DEPARTMENT_HEAD:
        dept_ids = Assignment.department_ids_for(user)
        return _ids(ObjectUnit.objects.filter(department_id__in=dept_ids))

    if user.role in (UserRole.OBJECT_HEAD, UserRole.MASTER):
        return Assignment.object_ids_for(user)

    return ObjectUnit.objects.none().values_list('id', flat=True)

def scope_departments(qs, user):
    return qs.filter(id__in=scope_department_ids(user))

def scope_objects(qs, user):
    return qs.filter(id__in=scope_object_ids(user))

def scope_employees(qs, user):
    if user.role in (UserRole.DIRECTOR, UserRole.ACCOUNTANT):
        return qs
    return qs.filter(object_unit_id__in=scope_object_ids(user))

def scope_schedules(qs, user):
    if user.role == UserRole.DIRECTOR:
        return qs
    return qs.filter(object_unit_id__in=scope_object_ids(user))
