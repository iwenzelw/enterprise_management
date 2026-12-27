from django.db.models import Q, QuerySet
from accounts.models import UserRole
from organization.models import Department, ObjectUnit
from employees.models import Employee
from scheduling.models import Schedule
from .models import Assignment
from .permissions import Permission, has_permission


def _has_full_view(user) -> bool:
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or has_permission(user, Permission.VIEW_ALL))
    )


def scope_department_ids(user) -> QuerySet | None:
    if _has_full_view(user):
        return None
    if not user or not user.is_authenticated:
        return Department._default_manager.none().values_list('id', flat=True)

    assignments = Assignment.objects.filter(user=user)
    dept_ids = list(
        assignments.filter(department__isnull=False).values_list('department_id', flat=True)
    )

    if user.has_role(UserRole.OBJECT_HEAD) or user.has_role(UserRole.MASTER):
        obj_ids = assignments.filter(object_unit__isnull=False).values_list('object_unit_id', flat=True)
        obj_dept_ids = list(
            ObjectUnit.objects.filter(id__in=obj_ids, is_deleted=False)
            .values_list('department_id', flat=True)
        )
        dept_ids.extend(obj_dept_ids)

    return Department._default_manager.filter(id__in=set(dept_ids), is_deleted=False).values_list('id', flat=True)


def scope_departments(user, qs: QuerySet | None = None) -> QuerySet:
    base = (qs if qs is not None else Department._default_manager.all()).filter(is_deleted=False)
    dept_ids = scope_department_ids(user)
    if dept_ids is None:
        return base
    return base.filter(id__in=dept_ids)


def scope_objects(user, qs: QuerySet | None = None) -> QuerySet:
    base = (qs if qs is not None else ObjectUnit.objects.all()).filter(is_deleted=False)
    if _has_full_view(user):
        return base
    if not user or not user.is_authenticated:
        return base.none()

    assignments = Assignment.objects.filter(user=user)
    q = Q()
    if user.has_role(UserRole.DEPARTMENT_HEAD):
        dept_ids = assignments.filter(department__isnull=False).values_list('department_id', flat=True)
        q |= Q(department_id__in=dept_ids)

    if user.has_role(UserRole.OBJECT_HEAD) or user.has_role(UserRole.MASTER):
        obj_ids = assignments.filter(object_unit__isnull=False).values_list('object_unit_id', flat=True)
        q |= Q(id__in=obj_ids)

    if not q:
        return base.none()
    return base.filter(q).distinct()


def scope_employees(user, qs: QuerySet | None = None) -> QuerySet:
    base = (qs if qs is not None else Employee.objects.all()).filter(is_deleted=False)
    if _has_full_view(user):
        return base
    if not user or not user.is_authenticated:
        return base.none()
    if user.has_role(UserRole.WORKER) and len(user.active_roles) == 1:
        return base.filter(user=user)
    obj_ids = scope_objects(user).values_list('id', flat=True)
    return base.filter(Q(object_unit_id__in=obj_ids) | Q(user=user)).distinct()


def scope_schedules(user, qs: QuerySet | None = None) -> QuerySet:
    base = qs if qs is not None else Schedule.objects.all()
    if _has_full_view(user):
        return base
    if not user or not user.is_authenticated:
        return base.none()
    obj_ids = scope_objects(user).values_list('id', flat=True)
    return base.filter(object_unit_id__in=obj_ids).distinct()
