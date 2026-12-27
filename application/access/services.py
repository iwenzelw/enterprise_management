"""Сервисы управления скоупом. Права проверяем здесь (или во view)."""
from access.models import Assignment
from access.permissions import Permission, has_permission

def assign_scope(*, user, scope_type, scope_id, actor):
    """Назначить пользователю скоуп (подразделение или объект)."""
    if not has_permission(actor, Permission.MANAGE_STRUCTURE):
        raise PermissionError('Нет права manage_structure')
    return Assignment.objects.get_or_create(
        user=user, scope_type=scope_type, scope_id=scope_id,
    )[0]

def revoke_scope(*, user, scope_type, scope_id, actor):
    if not has_permission(actor, Permission.MANAGE_STRUCTURE):
        raise PermissionError('Нет права manage_structure')
    Assignment.objects.filter(
        user=user, scope_type=scope_type, scope_id=scope_id,
    ).delete()
