"""Потокобезопасное хранение текущего пользователя (thread-local) для автоматического аудита моделей."""

from contextvars import ContextVar

_current_user: ContextVar[object | None] = ContextVar('current_user', default=None)

def set_current_user(user) -> None:
    """Сохраняет текущего авторизованного пользователя в контекст запроса."""
    _current_user.set(user if getattr(user, 'is_authenticated', False) else None)

def get_current_user():
    """Возвращает текущего пользователя из контекста запроса (или None для фоновых задач)."""
    return _current_user.get()
