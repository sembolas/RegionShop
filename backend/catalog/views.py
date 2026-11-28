"""
Представления (views) каталога товаров.

Эндпоинты:
- GET /api/catalog/products/         — список товаров;
- GET /api/catalog/products/{slug}/  — карточка товара;
- GET /api/catalog/categories/       — список категорий.

Каталог доступен без авторизации: глобальная настройка DRF требует
аутентификацию, поэтому здесь явно указан AllowAny.
"""

from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import Category, Price, Product, Stock
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


@extend_schema(tags=['Каталог'])
class ProductListView(generics.ListAPIView):
    """
    Список товаров каталога.

    Выборка оптимизирована менеджером ProductQuerySet.with_related:
    цена и остаток приходят аннотациями, категории — одним prefetch,
    поэтому пагинированный список не порождает N+1.
    """

    permission_classes = [AllowAny]
    serializer_class = ProductListSerializer

    def get_queryset(self):
        return Product.objects.active().with_related()


@extend_schema(tags=['Каталог'])
class ProductDetailView(generics.RetrieveAPIView):
    """
    Карточка товара по slug.

    Дополнительно подгружаются изображения, цены и остатки,
    чтобы отдать полную карточку одним набором запросов.
    """

    permission_classes = [AllowAny]
    serializer_class = ProductDetailSerializer
    lookup_field = 'slug'

    def get_queryset(self):
        return Product.objects.active().with_related().prefetch_related(
            'additional_images',
            Prefetch(
                'prices',
                queryset=Price.objects.filter(is_active=True),
            ),
            Prefetch(
                'stock_entries',
                queryset=Stock.objects.filter(is_active=True),
            ),
        )


@extend_schema(tags=['Каталог'])
class CategoryListView(generics.ListAPIView):
    """
    Список активных категорий.

    Количество товаров приходит аннотацией products_total
    (CategoryQuerySet.with_products_count).
    """

    permission_classes = [AllowAny]
    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        return Category.objects.active().with_products_count()
