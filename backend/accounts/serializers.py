"""
Сериализаторы приложения accounts.

Отвечают за:
- регистрацию клиента (RegisterSerializer);
- вход по email и паролю (LoginSerializer);
- выдачу и обновление данных пользователя (UserSerializer, UserUpdateSerializer);
- вложенные профили клиента и менеджера.
"""

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import ClientProfile, ManagerProfile, Role, User


def model_field_validators(model, field_name):
    """
    Возвращает валидаторы, объявленные на поле модели.

    Нужно, чтобы правила (телефон, ИНН) не дублировались в сериализаторах.
    """
    return list(model._meta.get_field(field_name).validators)


def check_password_strength(password, user=None):
    """
    Прогоняет пароль через стандартные валидаторы Django
    и переводит ошибки в формат DRF.
    """
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(list(exc.messages))


class RoleSerializer(serializers.ModelSerializer):
    """Справочник ролей."""

    class Meta:
        model = Role
        fields = ['id', 'name']


class ClientProfileSerializer(serializers.ModelSerializer):
    """Профиль клиента. Привязка к 1С доступна только для чтения."""

    is_linked_to_1c = serializers.BooleanField(read_only=True)
    display_name = serializers.CharField(read_only=True)

    class Meta:
        model = ClientProfile
        fields = [
            'id',
            'company_name',
            'inn',
            'kpp',
            'legal_address',
            'actual_address',
            'contact_person',
            'onec_ref_key',
            'onec_synced_at',
            'onec_sync_status',
            'notes',
            'is_active_client',
            'is_linked_to_1c',
            'display_name',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'onec_ref_key',
            'onec_synced_at',
            'onec_sync_status',
            'created_at',
            'updated_at',
        ]


class ManagerProfileSerializer(serializers.ModelSerializer):
    """Профиль менеджера. Отдел и должность отдаются названиями."""

    department = serializers.SlugRelatedField(slug_field='name', read_only=True)
    position = serializers.SlugRelatedField(slug_field='name', read_only=True)
    permissions_list = serializers.ListField(
        child=serializers.CharField(), read_only=True
    )

    class Meta:
        model = ManagerProfile
        fields = [
            'id',
            'department',
            'position',
            'work_phone',
            'internal_extension',
            'can_manage_orders',
            'can_manage_catalog',
            'can_manage_clients',
            'permissions_list',
            'notes',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class UserSerializer(serializers.ModelSerializer):
    """
    Данные пользователя для отдачи клиенту.

    Вместо обоих профилей отдаётся один — тот, что соответствует роли.
    """

    role = serializers.SlugRelatedField(slug_field='name', read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    is_client = serializers.BooleanField(read_only=True)
    is_manager = serializers.BooleanField(read_only=True)
    is_admin = serializers.BooleanField(read_only=True)
    profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'username',
            'first_name',
            'last_name',
            'full_name',
            'phone',
            'role',
            'is_client',
            'is_manager',
            'is_admin',
            'is_verified',
            'is_active',
            'date_joined',
            'last_login',
            'profile',
        ]
        read_only_fields = fields

    def get_profile(self, obj):
        """Возвращает профиль, соответствующий роли пользователя."""
        if obj.is_client:
            profile = getattr(obj, 'client_profile', None)
            if profile is None:
                return None
            return ClientProfileSerializer(profile, context=self.context).data

        if obj.is_manager:
            profile = getattr(obj, 'manager_profile', None)
            if profile is None:
                return None
            return ManagerProfileSerializer(profile, context=self.context).data

        return None


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Обновление собственного профиля (PATCH /api/auth/me/).

    Роль, email и флаги доступа изменить нельзя.
    """

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone']
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
            'phone': {
                'required': False,
                'allow_blank': True,
                'validators': model_field_validators(User, 'phone'),
            },
        }


class RegisterSerializer(serializers.Serializer):
    """
    Регистрация клиента.

    Создаёт пользователя с ролью «Клиент» и заполняет его профиль
    реквизитами компании, если они переданы.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    password_confirm = serializers.CharField(
        write_only=True, style={'input_type': 'password'}
    )
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    phone = serializers.CharField(
        max_length=17,
        required=False,
        allow_blank=True,
        validators=model_field_validators(User, 'phone'),
    )

    # Реквизиты компании (необязательные при регистрации)
    company_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    inn = serializers.CharField(
        max_length=12,
        required=False,
        allow_blank=True,
        validators=model_field_validators(ClientProfile, 'inn'),
    )
    kpp = serializers.CharField(max_length=9, required=False, allow_blank=True)
    contact_person = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )

    def validate_email(self, value):
        """Email приводится к нижнему регистру и должен быть уникальным."""
        email = User.objects.normalize_email(value).lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                _('Пользователь с таким email уже зарегистрирован.')
            )
        return email

    def validate(self, attrs):
        """Проверяет совпадение паролей и их надёжность."""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')

        if password != password_confirm:
            raise serializers.ValidationError(
                {'password_confirm': _('Пароли не совпадают.')}
            )

        check_password_strength(password)
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        """Создаёт пользователя-клиента и заполняет профиль."""
        profile_fields = {
            key: validated_data.pop(key)
            for key in ('company_name', 'inn', 'kpp', 'contact_person')
            if key in validated_data
        }
        validated_data.pop('password_confirm')

        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            phone=validated_data.get('phone', ''),
        )

        # Профиль создаётся сигналом, но при отсутствии сигнала создаём сами
        profile, _created = ClientProfile.objects.get_or_create(user=user)

        for field, value in profile_fields.items():
            setattr(profile, field, value)
        if profile_fields:
            profile.save()

        return user


class LoginSerializer(serializers.Serializer):
    """
    Вход по email и паролю.

    В validated_data возвращает объект пользователя в ключе `user`.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        email = User.objects.normalize_email(attrs.get('email', '')).lower()
        password = attrs.get('password')

        user = authenticate(
            request=self.context.get('request'),
            username=email,
            password=password,
        )

        if user is None:
            # Не раскрываем, что именно неверно: email или пароль
            raise serializers.ValidationError(
                _('Неверный email или пароль.')
            )

        if not user.is_active:
            raise serializers.ValidationError(
                _('Учётная запись отключена.')
            )

        attrs['user'] = user
        return attrs
