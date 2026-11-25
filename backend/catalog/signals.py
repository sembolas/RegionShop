"""
Сигналы для приложения каталога.
"""
import logging

from django.db.models import Sum
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import Product, Stock, Price

logger = logging.getLogger(__name__)

# Порог "ограниченного количества" товара
LOW_STOCK_THRESHOLD = 10


@receiver(post_save, sender=Stock)
def update_product_status_on_stock_change(sender, instance, **kwargs):
    """
    Пересчитываем статус товара при изменении остатков на любом складе.
    """
    product = instance.product

    total_available = Stock.objects.filter(
        product=product,
        is_active=True
    ).aggregate(total=Sum('quantity'))['total'] or 0

    if total_available <= 0:
        new_status = Product.Status.OUT_OF_STOCK
    elif total_available <= LOW_STOCK_THRESHOLD:
        new_status = Product.Status.LIMITED
    else:
        new_status = Product.Status.AVAILABLE

    # Снятый с производства товар не трогаем
    if product.status == Product.Status.DISCONTINUED:
        return

    # Сохраняем только при фактическом изменении
    if product.status != new_status:
        product.status = new_status
        product.save(update_fields=['status', 'updated_at'])
        logger.debug('Товар #%s: статус изменён на %s', product.pk, new_status)


@receiver(pre_save, sender=Price)
def deactivate_old_prices(sender, instance, **kwargs):
    """
    Деактивируем старые активные цены того же типа при создании новой.
    """
    if instance.is_active and instance.pk is None:
        Price.objects.filter(
            product=instance.product,
            price_type=instance.price_type,
            is_active=True
        ).update(is_active=False)


@receiver(post_save, sender=Product)
def create_default_price(sender, instance, created, **kwargs):
    """
    Создаём нулевую цену по умолчанию при создании товара,
    чтобы current_price не возвращал 0 без записи в таблице Price.
    """
    if created and not instance.prices.exists():
        Price.objects.create(
            product=instance,
            value=0,
            currency='RUB',
            price_type='retail',
            is_active=True
        )
