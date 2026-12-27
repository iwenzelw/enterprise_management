"""Middleware для фиксации текущего пользователя в контексте аудита на время HTTP-запроса."""

from .audit import set_current_user

class CurrentUserMiddleware:
    """Записывает request.user в contextvars при входе запроса и очищает после ответа."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        set_current_user(getattr(request, 'user', None))
        try:
            return self.get_response(request)
        finally:
            set_current_user(None)
