from django.db import models
from django.db.models import Q
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _
import uuid


class UserQuerySet(models.QuerySet):
    """
    Набор запросов пользователя с типовыми фильтрами.
    """

    def clients(self):
        """Только клиенты."""
        return self.filter(role=User.Role.CLIENT)

    def managers(self):
        """Только менеджеры."""
        return self.filter(role=User.Role.MANAGER)

    def administrators(self):
        """Только администраторы."""
        return self.filter(role=User.Role.ADMIN)

    def staff(self):
        """Пользователи с доступом в админку."""
        return self.filter(is_staff=True)

    def active(self):
        """Активные пользователи."""
        return self.filter(is_active=True)

    def verified(self):
        """Подтверждённые пользователи."""
        return self.filter(is_verified=True)

    def with_profiles(self):
        """Ждём связанные профили одним запросом."""
        return self.select_related('client_profile', 'manager_profile')

    def search(self, query):
        """Поиск по email, ФИО и телефону."""
        query = (query or '').strip()
        if not query:
            return self.none()

        return self.filter(
            Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(phone__icontains=query)
        )


class UserManager(BaseUserManager.from_queryset(UserQuerySet)):
    """
    Менеджер пользователя. Авторизация по email, поэтому username
    проставляется автоматически из email.
    """

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError(_('Email обязателен для создания пользователя'))

        email = self.normalize_email(email)
        extra_fields.setdefault('username', email)

        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        """Создание обычного пользователя (по умолчанию — клиент)."""
        extra_fields.setdefault('role', User.Role.CLIENT)
        extra_fields['is_staff'] = False
        extra_fields['is_superuser'] = False
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        """Создание администратора."""
        extra_fields.setdefault('role', User.Role.ADMIN)

        if extra_fields.get('role') != User.Role.ADMIN:
            raise ValueError(
                _('Суперпользователь должен иметь роль «Администратор»')
            )

        return self._create_user(email, password, **extra_fields)


class User(AbstractUser):
    """
    Кастомная модель пользователя с расширенными полями и ролями.
    Заменяет стандартную модель Django User.
    """
    
    objects = UserManager()
    
    class Role(models.TextChoices):
        CLIENT = 'client', _('Клиент')
        MANAGER = 'manager', _('Менеджер')
        ADMIN = 'admin', _('Администратор')
    
    # Основные поля
    role = models.CharField(
        _('Роль'),
        max_length=10,
        choices=Role.choices,
        default=Role.CLIENT,
        help_text=_('Роль пользователя в системе')
    )
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message=_("Номер телефона должен быть в формате: '+79991234567'. Допускается до 15 цифр.")
    )
    
    phone = models.CharField(
        _('Телефон'),
        validators=[phone_regex],
        max_length=17,
        blank=True,
        help_text=_('Контактный телефон пользователя')
    )
    
    email = models.EmailField(
        _('Email адрес'),
        unique=True,
        help_text=_('Уникальный email адрес пользователя')
    )
    
    is_verified = models.BooleanField(
        _('Подтвержден'),
        default=False,
        help_text=_('Пользователь подтвердил email/телефон')
    )
    
    # Методы для проверки ролей
    @property
    def is_client(self):
        return self.role == self.Role.CLIENT
    
    @property
    def is_manager(self):
        return self.role == self.Role.MANAGER
    
    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN
    
    def save(self, *args, **kwargs):
        # При создании администратора устанавливаем соответствующие флаги
        if self.role == self.Role.ADMIN:
            self.is_staff = True
            self.is_superuser = True
        elif self.role == self.Role.MANAGER:
            self.is_staff = True
            self.is_superuser = False
        else:  # CLIENT
            self.is_staff = False
            self.is_superuser = False
        
        # Email должен быть уникальным
        if not self.username:
            self.username = self.email
        
        super().save(*args, **kwargs)
    
    class Meta:
        verbose_name = _('Пользователь')
        verbose_name_plural = _('Пользователи')
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['role']),
            models.Index(fields=['date_joined']),
        ]
    
    def __str__(self):
        return f"{self.get_full_name() or self.email} ({self.get_role_display()})"


class ClientProfileQuerySet(models.QuerySet):
    """
    Набор запросов профиля клиента.
    """

    def active(self):
        """Активные клиенты."""
        return self.filter(is_active_client=True)

    def linked_to_onec(self):
        """Профили, привязанные к контрагенту в 1С."""
        return self.filter(
            onec_ref_key__isnull=False,
            onec_sync_status='synced'
        )

    def not_linked(self):
        """Профили без привязки к 1С."""
        return self.filter(onec_ref_key__isnull=True)

    def needs_sync(self):
        """Профили, ожидающие синхронизации или с ошибкой."""
        return self.filter(onec_sync_status__in=['pending', 'failed'])

    def with_user(self):
        """Ждём пользователя одним запросом."""
        return self.select_related('user')

    def search(self, query):
        """Поиск по компании, ИНН и контактному лицу."""
        query = (query or '').strip()
        if not query:
            return self.none()

        return self.filter(
            Q(company_name__icontains=query)
            | Q(inn__icontains=query)
            | Q(contact_person__icontains=query)
            | Q(user__email__icontains=query)
        )


class ClientProfile(models.Model):
    """
    Расширенный профиль для клиентов компании.
    Содержит бизнес-информацию для интеграции с 1С.
    """
    
    objects = ClientProfileQuerySet.as_manager()
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='client_profile',
        verbose_name=_('Пользователь'),
        help_text=_('Связанный пользователь системы')
    )
    
    # Бизнес-информация
    company_name = models.CharField(
        _('Название компании'),
        max_length=255,
        blank=True,
        help_text=_('Официальное название компании клиента')
    )
    
    inn_regex = RegexValidator(
        regex=r'^\d{10}$|^\d{12}$',
        message=_("ИНН должен содержать 10 или 12 цифр")
    )
    
    inn = models.CharField(
        _('ИНН'),
        validators=[inn_regex],
        max_length=12,
        blank=True,
        help_text=_('Идентификационный номер налогоплательщика')
    )
    
    kpp = models.CharField(
        _('КПП'),
        max_length=9,
        blank=True,
        help_text=_('Код причины постановки на учет')
    )
    
    legal_address = models.TextField(
        _('Юридический адрес'),
        blank=True,
        help_text=_('Юридический адрес компании')
    )
    
    actual_address = models.TextField(
        _('Фактический адрес'),
        blank=True,
        help_text=_('Фактический адрес доставки')
    )
    
    contact_person = models.CharField(
        _('Контактное лицо'),
        max_length=255,
        blank=True,
        help_text=_('ФИО контактного лица для связи')
    )
    
    # Интеграция с 1С
    onec_ref_key = models.UUIDField(
        _('Ключ ссылки в 1С'),
        null=True,
        blank=True,
        help_text=_('Уникальный идентификатор контрагента в системе 1С (GUID)')
    )
    
    onec_synced_at = models.DateTimeField(
        _('Время синхронизации с 1С'),
        null=True,
        blank=True,
        help_text=_('Когда последний раз синхронизировались данные с 1С')
    )
    
    onec_sync_status = models.CharField(
        _('Статус синхронизации с 1С'),
        max_length=20,
        choices=[
            ('pending', _('Ожидает синхронизации')),
            ('synced', _('Синхронизировано')),
            ('failed', _('Ошибка синхронизации')),
            ('not_linked', _('Не привязан к 1С')),
        ],
        default='not_linked',
        help_text=_('Текущий статус привязки к системе 1С')
    )
    
    # Дополнительные поля
    notes = models.TextField(
        _('Заметки'),
        blank=True,
        help_text=_('Дополнительные заметки по клиенту')
    )
    
    is_active_client = models.BooleanField(
        _('Активный клиент'),
        default=True,
        help_text=_('Клиент активен и может делать заказы')
    )
    
    created_at = models.DateTimeField(
        _('Дата создания'),
        auto_now_add=True
    )
    
    updated_at = models.DateTimeField(
        _('Дата обновления'),
        auto_now=True
    )
    
    class Meta:
        verbose_name = _('Профиль клиента')
        verbose_name_plural = _('Профили клиентов')
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['inn']),
            models.Index(fields=['onec_ref_key']),
            models.Index(fields=['onec_sync_status']),
            models.Index(fields=['is_active_client']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Профиль: {self.user.email} ({self.company_name or 'без названия'})"
    
    def save(self, *args, **kwargs):
        # Автоматически создаем профиль при создании клиента
        if not self.pk and self.user.is_client:
            super().save(*args, **kwargs)
        elif self.user.is_client:
            super().save(*args, **kwargs)
    
    @property
    def is_linked_to_1c(self):
        """Проверка привязки к 1С"""
        return bool(self.onec_ref_key) and self.onec_sync_status == 'synced'
    
    @property
    def display_name(self):
        """Отображаемое имя компании"""
        return self.company_name or f"Клиент #{self.user.id}"


class ManagerProfileQuerySet(models.QuerySet):
    """
    Набор запросов профиля менеджера.
    """

    def can_manage_orders(self):
        """Менеджеры с разрешением на управление заказами."""
        return self.filter(can_manage_orders=True)

    def can_manage_catalog(self):
        return self.filter(can_manage_catalog=True)

    def can_manage_clients(self):
        return self.filter(can_manage_clients=True)

    def with_user(self):
        """Загружает пользователя одним запросом."""
        return self.select_related('user')

    def search(self, query):
        """Поиск по отделу, должности и телефону."""
        query = (query or '').strip()
        if not query:
            return self.none()

        return self.filter(
            Q(department__icontains=query)
            | Q(position__icontains=query)
            | Q(work_phone__icontains=query)
            | Q(user__email__icontains=query)
        )


class ManagerProfile(models.Model):
    """
    Профиль менеджера для дополнительной информации.
    """
    
    objects = ManagerProfileQuerySet.as_manager()
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='manager_profile',
        verbose_name=_('Менеджер'),
        help_text=_('Связанный пользователь-менеджер')
    )
    
    department = models.CharField(
        _('Отдел'),
        max_length=100,
        blank=True,
        help_text=_('Отдел, в котором работает менеджер')
    )
    
    position = models.CharField(
        _('Должность'),
        max_length=100,
        blank=True,
        help_text=_('Должность менеджера')
    )
    
    work_phone = models.CharField(
        _('Рабочий телефон'),
        max_length=17,
        blank=True,
        help_text=_('Рабочий телефон менеджера')
    )
    
    internal_extension = models.CharField(
        _('Внутренний номер'),
        max_length=10,
        blank=True,
        help_text=_('Внутренний телефонный номер')
    )
    
    can_manage_orders = models.BooleanField(
        _('Может управлять заказами'),
        default=True,
        help_text=_('Разрешение на управление заказами')
    )
    
    can_manage_catalog = models.BooleanField(
        _('Может управлять каталогом'),
        default=True,
        help_text=_('Разрешение на управление каталогом товаров')
    )
    
    can_manage_clients = models.BooleanField(
        _('Может управлять клиентами'),
        default=True,
        help_text=_('Разрешение на управление клиентами')
    )
    
    notes = models.TextField(
        _('Заметки'),
        blank=True,
        help_text=_('Дополнительные заметки по менеджеру')
    )
    
    created_at = models.DateTimeField(
        _('Дата создания'),
        auto_now_add=True
    )
    
    updated_at = models.DateTimeField(
        _('Дата обновления'),
        auto_now=True
    )
    
    class Meta:
        verbose_name = _('Профиль менеджера')
        verbose_name_plural = _('Профили менеджеров')
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Менеджер: {self.user.get_full_name() or self.user.email}"
    
    @property
    def permissions_list(self):
        """Список разрешений менеджера"""
        permissions = []
        if self.can_manage_orders:
            permissions.append('Управление заказами')
        if self.can_manage_catalog:
            permissions.append('Управление каталогом')
        if self.can_manage_clients:
            permissions.append('Управление клиентами')
        return permissions