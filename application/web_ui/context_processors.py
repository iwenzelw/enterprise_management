"""Контекстные процессоры для передачи прав доступа и активного предприятия в HTML-шаблоны."""

from access.permissions import user_permissions
from core.models import Company

def ui_permissions(request):
    """Добавляет в контекст каждого шаблона права пользователя (perms_set) и активное предприятие."""
    company = Company.objects.filter(is_active=True).order_by('id').first()
    if not request.user.is_authenticated:
        return {'perms_set': set(), 'current_company': company}

    perms = {p.value for p in user_permissions(request.user)}
    return {'perms_set': perms, 'current_company': company}
