"""Контекстные процессоры для передачи прав доступа в HTML-шаблоны."""

from access.permissions import user_permissions


def ui_permissions(request):
    """Добавляет в контекст каждого шаблона множество строковых прав perms_set.

    Используется в меню навигации (_work_navbar.html и _manage_navbar.html),
    чтобы скрывать разделы, на которые у пользователя нет прав.
    """
    if not request.user.is_authenticated:
        return {'perms_set': set()}

    # Собираем строковые коды всех прав с учётом всех ролей пользователя
    perms = {p.value for p in user_permissions(request.user)}
    return {'perms_set': perms}
