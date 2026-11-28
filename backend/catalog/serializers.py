"""
Сериализаторы приложения catalog.

Отвечают за:
- категории каталога (CategorySerializer, CategoryDetailSerializer);
- товары в списке и в карточке (ProductListSerializer, ProductDetailSerializer);
- изображения, цены и остатки товара (ProductImageSerializer,
  PriceSerializer, StockSerializer).

Сериализаторы списков умеют читать аннотации из ProductQuerySet /
CategoryQuerySet (total_stock, current_price_value, products_total),
поэтому работают и с оптимизированными выборками, и с обычными объектами.
"""

from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Category, Price, Product, ProductImage, Stock


# --- Изображения ------------------------------------------------------------


class ProductImageSerializer(serializers.ModelSerializer):
    """Дополнительное изображение товара."""

    image = serializers.ImageField(read_only=True)

    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'caption', 'order', 'is_main']
        read_only_fields = fields


# --- Цены -------------------------------------------------------------------


class PriceSerializer(serializers.ModelSerializer):
    """Цена товара. Скидка рассчитывается на стороне модели."""

    discount_percent = serializers.DecimalField(
        max_digits=5, decimal_places=1, read_only=True
    )
    is_current = serializers.BooleanField(read_only=True)

    class Meta:
        model = Price
        fields = [
            'id',
            'product',
            'value',
            'old_value',
            'currency',
            'price_type',
            'min_quantity',
            'discount_percent',
            'is_active',
            'is_current',
            'valid_from',
            'valid_to',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'discount_percent',
            'is_current',
            'valid_from',
            'created_at',
        ]


# --- Остатки ----------------------------------------------------------------


class StockSerializer(serializers.ModelSerializer):
    """Остаток товара на складе. Свободное количество считает модель."""

    available_quantity = serializers.DecimalField(
        max_digits=10, decimal_places=3, read_only=True
    )
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Stock
        fields = [
            'id',
            'product',
            'warehouse',
            'quantity',
            'reserved_quantity',
            'available_quantity',
            'is_low_stock',
            'is_active',
            'onec_synced_at',
            'last_updated',
        ]
        read_only_fields = [
            'id',
            'available_quantity',
            'is_low_stock',
            'onec_synced_at',
            'last_updated',
        ]


# --- Категории --------------------------------------------------------------


class CategorySerializer(serializers.ModelSerializer):
    """
    Категория каталога для списков и вложенных связей.

    Количество товаров берётся из аннотации `products_total`
    (CategoryQuerySet.with_products_count) без дополнительных запросов.
    """

    parent = serializers.PrimaryKeyRelatedField(read_only=True)
    products_count = serializers.SerializerMethodField()
    image = serializers.ImageField(read_only=True)

    class Meta:
        model = Category
        fields = [
            'id',
            'name',
            'slug',
            'description',
            'parent',
            'image',
            'is_active',
            'order',
            'products_count',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.IntegerField)
    def get_products_count(self, obj):
        """Берём аннотацию, если выборка её посчитала, иначе считаем по связи."""
        annotated = getattr(obj, 'products_total', None)
        if annotated is not None:
            return annotated
        return obj.products.count()


class CategoryDetailSerializer(CategorySerializer):
    """Категория с вложенными подкатегориями и полным путём в иерархии."""

    children = serializers.SerializerMethodField()
    full_path = serializers.CharField(read_only=True)

    class Meta(CategorySerializer.Meta):
        fields = CategorySerializer.Meta.fields + ['children', 'full_path']
        read_only_fields = fields

    @extend_schema_field(CategorySerializer(many=True))
    def get_children(self, obj):
        """Прямые подкатегории (без рекурсии), чтобы не уходить в глубину."""
        children = [child for child in obj.children.all() if child.is_active]
        return CategorySerializer(children, many=True, context=self.context).data


# --- Товары -----------------------------------------------------------------


class ProductListSerializer(serializers.ModelSerializer):
    """
    Товар для списка каталога: только поля, нужные карточке.

    Остаток и цена берутся из аннотаций `total_stock` и `current_price_value`
    (ProductQuerySet.with_related), поэтому список не порождает N+1.
    """

    categories = CategorySerializer(many=True, read_only=True)
    main_image = serializers.ImageField(read_only=True)
    current_price = serializers.SerializerMethodField()
    total_stock = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()
    status_display = serializers.CharField(
        source='get_status_display', read_only=True
    )

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'slug',
            'article',
            'short_description',
            'main_image',
            'categories',
            'manufacturer',
            'status',
            'status_display',
            'current_price',
            'total_stock',
            'is_available',
            'is_featured',
            'rating',
            'created_at',
        ]
        read_only_fields = fields

    @extend_schema_field(serializers.DecimalField(max_digits=12, decimal_places=2))
    def get_current_price(self, obj):
        """
        Аннотация подзапроса приоритетнее отдельного запроса к Price.

        Значение отдаётся строкой с двумя знаками — так же, как PriceSerializer.value,
        чтобы фронтенд не терял точность на float.
        """
        annotated = getattr(obj, 'current_price_value', None)
        value = annotated if annotated is not None else obj.current_price
        return f'{Decimal(value):.2f}'

    @extend_schema_field(serializers.DecimalField(max_digits=12, decimal_places=3))
    def get_total_stock(self, obj):
        """Аннотация суммы остатков приоритетнее агрегата по связи."""
        annotated = getattr(obj, 'total_stock', None)
        value = annotated if annotated is not None else obj.current_stock
        return f'{Decimal(value):.3f}'

    @extend_schema_field(serializers.BooleanField)
    def get_is_available(self, obj):
        """
        Доступность для заказа.

        Считается по аннотации остатка: обращение к свойству модели
        is_available выполнило бы отдельный агрегат на каждый товар.
        """
        annotated = getattr(obj, 'total_stock', None)
        stock = annotated if annotated is not None else obj.current_stock
        return obj.is_active and obj.status in (
            Product.Status.AVAILABLE,
            Product.Status.LIMITED,
        ) and stock > 0


class ProductDetailSerializer(ProductListSerializer):
    """Полная карточка товара: описание, характеристики, изображения, цены, остатки."""

    additional_images = ProductImageSerializer(many=True, read_only=True)
    prices = PriceSerializer(many=True, read_only=True)
    stock_entries = StockSerializer(many=True, read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            'description',
            'barcode',
            'country_of_origin',
            'weight',
            'dimensions',
            'onec_code',
            'onec_synced_at',
            'is_active',
            'additional_images',
            'prices',
            'stock_entries',
            'updated_at',
        ]
        read_only_fields = fields
