"""
Фильтры каталога товаров.

Параметры запроса GET /api/catalog/products/:
- category     — slug или id категории;
- min_price    — минимальная актуальная цена;
- max_price    — максимальная актуальная цена;
- in_stock     — true/false, есть ли товар на складе;
- status       — статус товара (available, limited, out_of_stock, discontinued);
- manufacturer — производитель (частичное совпадение);
- featured     — только рекомендуемые товары;
- search       — поиск по названию, артикулу, описанию и производителю;
- ordering     — сортировка (price, created_at, name, rating и с минусом).

Фильтры цены и наличия опираются на аннотации ProductQuerySet
(current_price_value, total_stock): фильтрация по связи prices дала бы
дубли товаров с несколькими ценами, а аннотация — нет.
"""

import django_filters
from django.utils.translation import gettext_lazy as _
from rest_framework import filters

from .models import Product


class ProductFilter(django_filters.FilterSet):
    """Фильтры списка товаров каталога."""

    category = django_filters.CharFilter(
        method='filter_category',
        label=_('Категория (slug или id)'),
    )
    min_price = django_filters.NumberFilter(
        method='filter_min_price',
        label=_('Минимальная цена'),
    )
    max_price = django_filters.NumberFilter(
        method='filter_max_price',
        label=_('Максимальная цена'),
    )
    in_stock = django_filters.BooleanFilter(
        method='filter_in_stock',
        label=_('В наличии'),
    )
    featured = django_filters.BooleanFilter(
        field_name='is_featured',
        label=_('Рекомендуемые'),
    )
    status = django_filters.ChoiceFilter(
        choices=Product.Status.choices,
        label=_('Статус'),
    )
    manufacturer = django_filters.CharFilter(
        field_name='manufacturer',
        lookup_expr='icontains',
        label=_('Производитель'),
    )

    class Meta:
        model = Product
        fields = []

    def _annotate(self, queryset, method):
        """Добавляет аннотацию, если её ещё нет в выборке."""
        if method == 'price':
            if 'current_price_value' not in queryset.query.annotations:
                return queryset.with_current_price()
        elif method == 'stock':
            if 'total_stock' not in queryset.query.annotations:
                return queryset.with_total_stock()
        return queryset

    def filter_category(self, queryset, name, value):
        """Категория: принимает slug или числовой id."""
        value = (value or '').strip()
        if not value:
            return queryset

        if value.isdigit():
            return queryset.filter(categories__id=int(value))
        return queryset.filter(categories__slug=value)

    def filter_min_price(self, queryset, name, value):
        if value is None:
            return queryset
        return self._annotate(queryset, 'price').filter(
            current_price_value__gte=value
        )

    def filter_max_price(self, queryset, name, value):
        if value is None:
            return queryset
        return self._annotate(queryset, 'price').filter(
            current_price_value__lte=value
        )

    def filter_in_stock(self, queryset, name, value):
        if value is None:
            return queryset
        queryset = self._annotate(queryset, 'stock')
        if value:
            return queryset.filter(total_stock__gt=0)
        return queryset.filter(total_stock__lte=0)


class ProductOrderingFilter(filters.OrderingFilter):
    """
    Сортировка списка товаров.

    Параметр `price` маппится на аннотацию current_price_value:
    отдельного поля цены у товара нет — цены лежат в связанной модели.
    """

    PRICE_ALIAS = 'price'
    PRICE_ANNOTATION = 'current_price_value'

    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view)
        if not ordering:
            return ordering

        result = []
        for field in ordering:
            descending = field.startswith('-')
            name = field.lstrip('-')
            if name == self.PRICE_ALIAS:
                name = self.PRICE_ANNOTATION
            result.append(f'-{name}' if descending else name)
        return result
