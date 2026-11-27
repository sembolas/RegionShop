"""
Представления (views) для аутентификации и профиля пользователя.

Эндпоинты:
- POST /api/auth/register/ — регистрация клиента;
- POST /api/auth/login/    — вход, выдача JWT;
- POST /api/auth/logout/   — выход, отзыв refresh-токена;
- GET  /api/auth/me/       — данные текущего пользователя;
- PATCH /api/auth/me/      — обновление своего профиля.
"""

import logging

from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema, OpenApiExample, OpenApiResponse
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    UserSerializer,
    UserUpdateSerializer,
)
from .throttles import LoginThrottle

logger = logging.getLogger(__name__)


def build_tokens(user):
    """
    Формирует пару access/refresh токенов для пользователя.

    В payload добавляются роль и email, чтобы фронтенд мог
    строить интерфейс без дополнительного запроса.
    """
    refresh = RefreshToken.for_user(user)
    refresh['email'] = user.email
    refresh['role'] = user.role.name
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def auth_response(user, http_status=status.HTTP_200_OK):
    """Единый ответ для регистрации и входа: токены + данные пользователя."""
    return Response(
        {
            'user': UserSerializer(user).data,
            'tokens': build_tokens(user),
        },
        status=http_status,
    )


class RegisterView(APIView):
    """
    Регистрация нового клиента.

    Доступ без авторизации. Сразу возвращает JWT, чтобы фронтенду
    не требовался отдельный запрос на вход.
    """

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginThrottle]

    @extend_schema(
        tags=['auth'],
        summary='Регистрация клиента',
        request=RegisterSerializer,
        responses={201: UserSerializer},
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        logger.info('Зарегистрирован новый клиент: %s', user.email)
        return auth_response(user, status.HTTP_201_CREATED)


class LoginView(APIView):
    """Вход по email и паролю. Возвращает JWT и данные пользователя."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginThrottle]

    @extend_schema(
        tags=['auth'],
        summary='Вход в систему',
        request=LoginSerializer,
        responses={200: UserSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(
            data=request.data, context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        logger.info('Вход пользователя: %s', user.email)
        return auth_response(user)


class LogoutView(APIView):
    """
    Выход из системы.

    Отзывает переданный refresh-токен (заносит в blacklist).
    Access-токен продолжает жить до истечения срока — это особенность JWT.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['auth'],
        summary='Выход из системы',
        request=None,
        responses={205: None},
    )
    def post(self, request):
        refresh_token = request.data.get('refresh')

        if not refresh_token:
            return Response(
                {'refresh': [_('Не передан refresh-токен.')]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            # Токен уже отозван или некорректен — для клиента результат тот же
            logger.info('Попытка выхода с недействительным токеном')
            return Response(
                {'detail': _('Токен недействителен или уже отозван.')},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(status=status.HTTP_205_RESET_CONTENT)


class ProfileView(APIView):
    """
    Профиль текущего пользователя.

    GET  — полные данные с профилем по роли;
    PATCH — изменение имени, фамилии и телефона.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['auth'],
        summary='Данные текущего пользователя',
        responses={200: UserSerializer},
    )
    def get(self, request):
        return Response(UserSerializer(request.user).data)

    @extend_schema(
        tags=['auth'],
        summary='Обновление профиля',
        request=UserUpdateSerializer,
        responses={200: UserSerializer},
    )
    def patch(self, request):
        serializer = UserUpdateSerializer(
            request.user, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)
