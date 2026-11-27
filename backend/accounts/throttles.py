"""
Throttle-классы для ограничения частоты запросов к API.

Используют кэш-бэкенд (Redis в production, LocMemCache локально).
Применяются через DEFAULT_THROTTLE_RATES в REST_FRAMEWORK или
явно через permission_classes на view.
"""

from rest_framework.throttling import SimpleRateThrottle


class UserRateThrottle(SimpleRateThrottle):
    """
    Ограничение на запросы от каждого авторизованного пользователя.

    Зависит от rate `user` в REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].
    Применяется, когда request.user аутентифицирован.
    """

    scope = 'user'

    def get_cache_key(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return None  # Применяется только к авторизованным
        return f'throttle_user_{request.user.pk}'


class AnonymousRateThrottle(SimpleRateThrottle):
    """
    Ограничение на запросы от неавторизованных пользователей.

    Зависит от rate `anonymous` в REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].
    Применяется, когда request.user не аутентифицирован.
    """

    scope = 'anonymous'

    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            return None  # Не применяется к авторизованным
        return f'throttle_anon_{request.META.get("REMOTE_ADDR", "unknown")}'


class LoginThrottle(SimpleRateThrottle):
    """
    Строгое ограничение на login/register — защита от brute-force.

    Зависит от rate `login` в REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'].
    """

    scope = 'login'

    def get_cache_key(self, request, view):
        return f'throttle_login_{request.META.get("REMOTE_ADDR", "unknown")}'
