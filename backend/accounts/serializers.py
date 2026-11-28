"""
Сериализаторы приложения accounts.

Отвечают за:
- регистрацию клиента (RegisterSerializer);
- вход по email и паролю (LoginSerializer);
- выдачу и обновление данных пользователя (UserSerializer, UserUpdateSerializer);
- вложенные профили клиента и менеджера.
"""

import re
import uuid

from drf_spectacular.utils import extend_schema_field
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


# --- Телефон ---------------------------------------------------------------

_NON_DIGITS_RE = re.compile(r'\D')


def normalize_phone(value):
    """
    Приводит телефон к виду +7XXXXXXXXXX.

    Принимает форматы '8 999 123-45-67', '+7 (999) 1234567', '79991234567'.
    Городские и иностранные номера не нормализуются — считается мобильный РФ.
    """
    if not value:
        return ''

    digits = _NON_DIGITS_RE.sub('', value)

    if len(digits) == 11 and digits[0] in ('7', '8'):
        digits = '7' + digits[1:]
    elif len(digits) == 10:
        digits = '7' + digits

    if len(digits) != 11 or not digits.startswith('7'):
        raise serializers.ValidationError(
            _('Укажите телефон в формате +79991234567.')
        )

    return f'+{digits}'


class PhoneField(serializers.CharField):
    """Телефон с нормализацией до того, как его проверит регулярка модели."""

    def to_internal_value(self, data):
        return normalize_phone(super().to_internal_value(data))


# --- ИНН -------------------------------------------------------------------

# Веса контрольных цифр ИНН (юридическое лицо — 10 знаков, ИП/физлицо — 12).
INN_WEIGHTS_10 = (2, 4, 10, 3, 5, 9, 4, 6, 8)
INN_WEIGHTS_11 = (7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
INN_WEIGHTS_12 = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)

INN_FORMAT_ERROR = _('ИНН должен содержать 10 или 12 цифр.')


def _inn_control_digit(digits, weights):
    """Контрольная цифра ИНН по передним весам."""
    return sum(int(digit) * weight for digit, weight in zip(digits, weights)) % 11 % 10


def check_inn(value):
    """
    Проверяет ИНН: длину и контрольные цифры.

    Регулярка модели отсекает только неверную длину, здесь добавляется
    проверка контрольных разрядов — она ловит опечатки в одной цифре.
    """
    if not value:
        return ''

    inn = value.strip()

    if not inn.isdigit() or len(inn) not in (10, 12):
        raise serializers.ValidationError(INN_FORMAT_ERROR)

    if len(inn) == 10:
        expected = _inn_control_digit(inn[:9], INN_WEIGHTS_10)
        if expected != int(inn[9]):
            raise serializers.ValidationError(_('ИНН указан неверно: не совпадает контрольная цифра.'))
        return inn

    check_11 = _inn_control_digit(inn[:10], INN_WEIGHTS_11)
    check_12 = _inn_control_digit(inn[:11], INN_WEIGHTS_12)

    if check_11 != int(inn[10]) or check_12 != int(inn[11]):
        raise serializers.ValidationError(_('ИНН указан неверно: не совпадают контрольные цифры.'))

    return inn


class InnField(serializers.CharField):
    """ИНН: обрезает пробелы, затем проверяется регуляркой модели и контрольными цифрами."""

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        return value.strip() if value else value


# --- Ключ контрагента в 1С -------------------------------------------------

ONEC_GUID_ERROR = _('Ключ 1С должен быть корректным GUID.')


def check_onec_ref_key(value, instance=None):
    """
    Проверяет ключ контрагента 1С: формат GUID и отсутствие дубля.

    Один контрагент 1С не может быть привязан к двум разным клиентам —
    иначе заказы уйдут в 1С на неверную карточку.
    """
    if value in (None, ''):
        return None

    if isinstance(value, str):
        try:
            value = uuid.UUID(value.strip())
        except ValueError:
            raise serializers.ValidationError(ONEC_GUID_ERROR)

    duplicated = ClientProfile.objects.filter(onec_ref_key=value)
    if instance is not None:
        duplicated = duplicated.exclude(pk=instance.pk)

    if duplicated.exists():
        raise serializers.ValidationError(
            _('Этот контрагент 1С уже привязан к другому клиенту.')
        )

    return value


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
    inn = InnField(
        max_length=12,
        required=False,
        allow_blank=True,
        validators=model_field_validators(ClientProfile, 'inn'),
    )
    kpp = serializers.CharField(
        max_length=9, required=False, allow_blank=True
    )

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
            'onec_synced_at',
            'onec_sync_status',
            'created_at',
            'updated_at',
        ]

    def validate_inn(self, value):
        """Проверяет контрольные цифры ИНН."""
        return check_inn(value)

    def validate_kpp(self, value):
        """КПП — ровно 9 цифр, пустое значение допустимо (у ИП КПП нет)."""
        value = value.strip() if value else ''
        if value and (len(value) != 9 or not value.isdigit()):
            raise serializers.ValidationError(_('КПП должен содержать 9 цифр.'))
        return value

    def validate_onec_ref_key(self, value):
        """
        GUID контрагента 1С: формат и уникальность.

        Менять привязку вправе только менеджер — это правило безопасности
        из README. Клиент получает ошибку, даже если передаст верный GUID.
        """
        user = self.context.get('request_user') or getattr(
            self.context.get('request'), 'user', None
        )
        if not (user and user.is_authenticated and user.is_manager):
            raise serializers.ValidationError(
                _('Привязку к контрагенту 1С может изменить только менеджер.')
            )

        return check_onec_ref_key(value, self.instance)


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

    @extend_schema_field(serializers.DictField(allow_null=True, required=False))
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

    phone = PhoneField(
        max_length=17,
        required=False,
        allow_blank=True,
        validators=model_field_validators(User, 'phone'),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone']
        extra_kwargs = {
            'first_name': {'required': False},
            'last_name': {'required': False},
        }

    def validate_phone(self, value):
        """Телефон нормализован PhoneField, здесь проверяется занятость номера."""
        if not value:
            return value

        taken = User.objects.filter(phone=value)
        if self.instance is not None:
            taken = taken.exclude(pk=self.instance.pk)

        if taken.exists():
            raise serializers.ValidationError(
                _('Этот телефон уже используется в другой учётной записи.')
            )

        return value

    def validate_first_name(self, value):
        return value.strip() if value else value

    def validate_last_name(self, value):
        return value.strip() if value else value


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
    phone = PhoneField(
        max_length=17,
        required=False,
        allow_blank=True,
        validators=model_field_validators(User, 'phone'),
    )

    # Реквизиты компании (необязательные при регистрации)
    company_name = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    inn = InnField(
        max_length=12,
        required=False,
        allow_blank=True,
        validators=model_field_validators(ClientProfile, 'inn'),
    )
    kpp = serializers.CharField(max_length=9, required=False, allow_blank=True)
    contact_person = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )

    def validate_phone(self, value):
        """Телефон нормализован PhoneField, здесь проверяется занятость номера."""
        if not value:
            return value

        taken = User.objects.filter(phone=value)
        if taken.exists():
            raise serializers.ValidationError(
                _('Этот телефон уже зарегистрирован в другой учётной записи.')
            )

        return value

    def validate_inn(self, value):
        """Проверяет контрольные цифры ИНН."""
        return check_inn(value)

    def validate_kpp(self, value):
        """КПП — ровно 9 цифр, пустое значение допустимо."""
        value = value.strip() if value else ''
        if value and (len(value) != 9 or not value.isdigit()):
            raise serializers.ValidationError(_('КПП должен содержать 9 цифр.'))
        return value

    def validate_company_name(self, value):
        return value.strip() if value else value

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

        # Профиль создаётся сигналом и кэшируется на пользователе.
        # Берём именно этот экземпляр: если заполнять отдельный объект,
        # сериализатор отдаст закэшированный профиль с пустыми полями.
        profile = getattr(user, 'client_profile', None)
        if profile is None:
            profile = ClientProfile.objects.create(user=user)
            user._state.fields_cache['client_profile'] = profile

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
