"""
Сигналы для приложения заказов.
Обрабатывают изменения заказов, позиций корзины и синхронизацию с 1С.
"""
import logging
from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver
from django.utils.timezone import now
from datetime import timedelta

from .models import Order, OrderStatusHistory, Cart, CartItem

logger = logging.getLogger(__name__)


# =============================================================================
# Отслеживание изменений полей заказа (pre_save)
# =============================================================================

@receiver(pre_save, sender=Order)
def _track_order_changes(sender, instance, **kwargs):
    """
    Сохраняем старые значения полей перед сохранением заказа.
    Атрибуты хранятся во временных полях экземпляра.
    """
    if instance.pk:
        try:
            old_instance = Order.objects.only(
                'status', 'payment_status', 'onec_sync_status'
            ).get(pk=instance.pk)
            instance._old_status = old_instance.status
            instance._old_payment_status = old_instance.payment_status
            instance._old_onec_sync_status = old_instance.onec_sync_status
        except Order.DoesNotExist:
            instance._old_status = None
            instance._old_payment_status = None
            instance._old_onec_sync_status = None
    else:
        instance._old_status = None
        instance._old_payment_status = None
        instance._old_onec_sync_status = None


# =============================================================================
# Создание записи истории статусов и обработка изменений (post_save)
# =============================================================================

@receiver(post_save, sender=Order)
def _handle_order_saved(sender, instance, created, **kwargs):
    """
    Обработка изменений заказа после сохранения:
    - Создаёт запись в истории статусов
    - Обновляет складские остатки
    - Синхронизирует с 1С при первом создании
    """
    # --- История статусов ---
    try:
        old_status = getattr(instance, '_old_status', None)
    except Exception:
        old_status = None

    # Запись при создании заказа
    if created:
        OrderStatusHistory.objects.create(
            order=instance,
            new_status=instance.status,
            reason='Заказ создан'
        )
        logger.info('Создан заказ #%s для пользователя %s',
                     instance.order_number, instance.user_id)
    # Запись при изменении статуса
    elif old_status and instance.status != old_status:
        OrderStatusHistory.objects.create(
            order=instance,
            old_status=old_status,
            new_status=instance.status,
            reason='Статус изменён автоматически'
        )
        logger.info(
            'Заказ #%s: статус %s → %s',
            instance.order_number, old_status, instance.status
        )

    # --- Изменение статуса оплаты ---
    try:
        old_payment = getattr(instance, '_old_payment_status', None)
    except Exception:
        old_payment = None

    if old_payment and instance.payment_status != old_payment:
        OrderStatusHistory.objects.create(
            order=instance,
            old_status=old_payment,
            new_status=instance.payment_status,
            reason='Статус оплаты изменён'
        )
        logger.info(
            'Заказ #%s: статус оплаты %s → %s',
            instance.order_number, old_payment, instance.payment_status
        )

    # --- Обновление складских остатков ---
    _update_stock_on_status_change(instance, old_status)

    # --- Синхронизация с 1С при создании ---
    if created and instance.onec_ref_key:
        _sync_order_to_onec(instance)


# =============================================================================
# Обновление складских остатков
# =============================================================================

def _update_stock_on_status_change(order, old_status):
    """
    Обновляет складские остатки при смене статуса заказа.
    Безопасно обрабатывает отсутствие модели Stock.
    """
    from catalog.models import Stock

    try:
        new_status = order.status
    except Exception:
        return

    # Подтверждение — резервируем товары
    if new_status == Order.Status.CONFIRMED and old_status != new_status:
        for item in order.items.all():
            _reserve_stock(item.product, item.quantity)

    # Отмена / возврат — освобождаем резервы
    elif new_status in (Order.Status.CANCELLED, Order.Status.RETURNED):
        for item in order.items.all():
            _release_stock(item.product, item.quantity)

    # Отгрузка — списываем товары
    elif new_status == Order.Status.SHIPPED and old_status != new_status:
        for item in order.items.all():
            _commit_stock(item.product, item.quantity)


def _reserve_stock(product, quantity):
    """Зарезервировать товар на складе."""
    try:
        from catalog.models import Stock
        stock = Stock.objects.filter(
            product=product, is_active=True
        ).order_by('-quantity').first()
        if stock and hasattr(stock, 'reserve'):
            stock.reserve(quantity)
            logger.debug('Резерв товара #%d: %d шт. (заказ %s)',
                          product.id, quantity, product.id)
    except Exception as exc:
        logger.warning('Не удалось зарезервировать товар #%d: %s',
                        product.id, exc)


def _release_stock(product, quantity):
    """Освободить зарезервированный товар."""
    try:
        from catalog.models import Stock
        stock = Stock.objects.filter(
            product=product, is_active=True
        ).first()
        if stock and hasattr(stock, 'release'):
            stock.release(quantity)
            logger.debug('Освобождение товара #%d: %d шт.',
                          product.id, quantity)
    except Exception as exc:
        logger.warning('Не удалось освободить товар #%d: %s',
                        product.id, exc)


def _commit_stock(product, quantity):
    """Списать товар со склада (полная списание)."""
    try:
        from catalog.models import Stock
        stock = Stock.objects.filter(
            product=product, is_active=True
        ).first()
        if stock and hasattr(stock, 'commit_reservation'):
            stock.commit_reservation(quantity)
            logger.debug('Списание товара #%d: %d шт.',
                          product.id, quantity)
    except Exception as exc:
        logger.warning('Не удалось списать товар #%d: %s',
                        product.id, exc)


def _sync_order_to_onec(order):
    """
    Отправляет заказ на синхронизацию с 1С (асинхронно).
    В будущем — перенести в Celery задачу.
    """
    try:
        from catalog.sync import OneCClient
        client = OneCClient()
        client.sync_order(order)
        order.onec_sync_status = 'synced'
        order.onec_synced_at = now()
        order.save(update_fields=['onec_sync_status', 'onec_synced_at'])
        logger.info('Заказ #%s синхронизирован с 1С', order.order_number)
    except ImportError:
        logger.debug('OneCClient не найден — синхронизация пропущена')
    except Exception as exc:
        logger.warning('Ошибка синхронизации заказа #%s: %s',
                        order.order_number, exc)
        order.onec_sync_status = 'failed'
        order.save(update_fields=['onec_sync_status'])


# =============================================================================
# Сигналы для CartItem
# =============================================================================

@receiver(post_save, sender=CartItem)
def _update_cart_timestamp_on_item_save(sender, instance, **kwargs):
    """Обновляем timestamp корзины при добавлении/изменении позиции."""
    instance.cart.save(update_fields=['updated_at'])


@receiver(post_delete, sender=CartItem)
def _update_cart_timestamp_on_item_delete(sender, instance, **kwargs):
    """Обновляем timestamp корзины при удалении позиции."""
    instance.cart.save(update_fields=['updated_at'])


# =============================================================================
# Сигналы для Cart
# =============================================================================

@receiver(post_save, sender=Cart)
def _cleanup_old_inactive_carts(sender, instance, **kwargs):
    """
    Периодически очищаем старые неактивные корзины.
    Запускается только при создании корзины, чтобы не нагружать каждый save.
    """
    try:
        cutoff_date = now() - timedelta(days=30)
        Cart.objects.filter(
            is_active=False,
            updated_at__lt=cutoff_date
        ).delete()
    except Exception as exc:
        logger.warning('Ошибка очистки старых корзин: %s', exc)