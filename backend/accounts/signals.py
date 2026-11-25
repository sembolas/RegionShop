"""
Сигналы для приложения аккаунтов.
Автоматически создают и сохраняют связанные профили пользователя.
"""
import logging

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User, ClientProfile, ManagerProfile

logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Создаём связанный профиль при создании пользователя.
    Флаги is_staff/is_superuser устанавливаются в User.save().
    """
    if not created:
        return

    try:
        if instance.is_client:
            ClientProfile.objects.get_or_create(user=instance)
        elif instance.is_manager:
            ManagerProfile.objects.get_or_create(user=instance)
        # Для ADMIN профиль не создаётся
    except Exception as exc:
        logger.error('Не удалось создать профиль для пользователя %s: %s',
                     instance.pk, exc)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Сохраняем связанный профиль при сохранении пользователя.
    """
    try:
        if instance.is_client:
            instance.client_profile.save()
        elif instance.is_manager:
            instance.manager_profile.save()
    except (ClientProfile.DoesNotExist, ManagerProfile.DoesNotExist):
        # Профиль ещё не создан — будет создан create_user_profile
        pass
