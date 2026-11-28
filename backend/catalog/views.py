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
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import generics, filters
from rest_framework.permissions import AllowAny

from .filters import ProductFilter, ProductOrderingFilter
from .models import Category, Price, Product, Stock
from .serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
)


@extend_schema(tags=['Каталог'])
class ProductListView(generics.ListAPIView):
    """
    Список товаров каталога с фильтрацией, поиском и сортировкой.

    Поддерживаемые параметры запроса описаны в ProductFilter
    (category, min_price, max_price, in_stock, status, manufacturer,
    featured), а также search и ordering.

    Выборка оптимизирована менеджером ProductQuerySet.with_related:
    цена и остаток приходят аннотациями, категории — одним prefetch,
    поэтому пагинированный список не порождает N+1.
    """

    permission_classes = [AllowAny]
    serializer_class = ProductListSerializer
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        ProductOrderingFilter,
    ]
    filterset_class = ProductFilter
    search_fields = [
        'name',
        'article',
        'description',
        'short_description',
        'manufacturer',
    ]
    ordering_fields = ['price', 'created_at', 'name', 'rating']
    ordering = ['-created_at']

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
