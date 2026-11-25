# 📊 Схема базы данных RegionShop

> PostgreSQL 16 | Django 5.0 | psycopg2 2.9.10

---

## 📋 Содержание

1. [Сводная таблица](#сводная-таблица)
2. [accounts (Пользователи)](#1-accounts-пользователи)
3. [catalog (Каталог товаров)](#2-catalog-каталог-товаров)
4. [orders (Заказы и корзина)](#3-orders-заказы-и-корзина)
5. [Связи между таблицами](#связи-между-таблицами)
6. [Статусы и справочники](#статусы-и-справочники)
7. [Индексы](#индексы)

---

## Сводная таблица

| Таблица | Описание | Записей | Ключевые поля |
|---------|----------|---------|---------------|
| `accounts_user` | Пользователи (кастомная модель) | N | `email`, `role`, `phone` |
| `accounts_clientprofile` | Профили клиентов | N | `user_id`, `inn`, `onec_ref_key` |
| `accounts_managerprofile` | Профили менеджеров | N | `user_id`, `department` |
| `catalog_category` | Категории товаров | N | `slug`, `parent_id`, `onec_ref_key` |
| `catalog_product` | Товары | N | `slug`, `article`, `onec_ref_key` |
| `catalog_productimage` | Изображения товаров | N | `product_id` |
| `catalog_price` | Цены товаров (история) | N | `product_id`, `price_type` |
| `catalog_stock` | Остатки на складах | N | `product_id`, `warehouse` |
| `orders_cart` | Корзины пользователей | N | `user_id`, `session_key` |
| `orders_cartitem` | Позиции в корзине | N | `cart_id`, `product_id` |
| `orders_order` | Заказы клиентов | N | `order_number`, `user_id` |
| `orders_orderitem` | Позиции в заказах | N | `order_id`, `product_id` |
| `orders_orderstatushistory` | История статусов заказов | N | `order_id`, `status` |

---

## 1. accounts (Пользователи)

### `accounts_user` — Пользователи системы

**Базовая информация:**
| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `password` | VARCHAR(128) | Хеш пароля (PBKDF2) |
| `last_login` | TIMESTAMP | Последний вход |
| `is_superuser` | BOOLEAN | Администратор |
| `username` | VARCHAR(150) | Уникальное имя (auto из email) |
| `first_name` | VARCHAR(150) | Имя |
| `last_name` | VARCHAR(150) | Фамилия |
| `email` | EMAILFIELD | Уникальный email |
| `is_staff` | BOOLEAN | Доступ в админку |
| `is_active` | BOOLEAN | Активный пользователь |
| `date_joined` | TIMESTAMP | Дата регистрации |

**Кастомные поля:**
| Поле | Тип | Описание |
|------|-----|----------|
| `role` | VARCHAR(10) | `client` / `manager` / `admin` |
| `phone` | VARCHAR(17) | Телефон (regex `+79991234567`) |
| `is_verified` | BOOLEAN | Подтверждён email/телефон |

**Индексы:**
- `accounts_user_email_id3e0b7f` — UNIQUE на `email`
- `accounts_user_role_4e21b5c5` — на `role`
- `accounts_user_date_joined_8d0e9e1e` — на `date_joined`

**Связи:**
- `1:1` → `accounts_clientprofile` (через `user`)
- `1:1` → `accounts_managerprofile` (через `user`)
- `1:N` → `orders_order` (через `user`)
- `1:N` → `orders_cart` (через `user`)
- `1:N` → `orders_orderstatushistory` (через `changed_by`)

---

### `accounts_clientprofile` — Профиль клиента

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `user_id` | BIGINT | Связь с пользователем (ON DELETE CASCADE) |
| `company_name` | VARCHAR(255) | Название компании |
| `inn` | VARCHAR(12) | ИНН (10 или 12 цифр) |
| `kpp` | VARCHAR(9) | КПП |
| `legal_address` | TEXT | Юридический адрес |
| `actual_address` | TEXT | Фактический адрес |
| `contact_person` | VARCHAR(255) | Контактное лицо |
| `onec_ref_key` | UUID | Ключ контрагента в 1С |
| `onec_synced_at` | TIMESTAMP | Время синхронизации с 1С |
| `onec_sync_status` | VARCHAR(20) | `not_linked` / `pending` / `synced` / `failed` |
| `notes` | TEXT | Заметки |
| `is_active_client` | BOOLEAN | Активный клиент |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `accounts_clientprofile_user_id_c1e4b7a3` — UNIQUE (1:1 связь)
- `accounts_clientprofile_inn_4e21b5c5` — на `inn`
- `accounts_clientprofile_onec_ref_key_8d0e9e1e` — на `onec_ref_key`
- `accounts_clientprofile_onec_sync_status_4e21b5c5` — на `onec_sync_status`
- `accounts_clientprofile_is_active_client_8d0e9e1e` — на `is_active_client`
- `accounts_clientprofile_created_at_4e21b5c5` — на `created_at`

---

### `accounts_managerprofile` — Профиль менеджера

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `user_id` | BIGINT | Связь с пользователем (ON DELETE CASCADE) |
| `department` | VARCHAR(100) | Отдел |
| `position` | VARCHAR(100) | Должность |
| `work_phone` | VARCHAR(17) | Рабочий телефон |
| `internal_extension` | VARCHAR(10) | Внутренний номер |
| `can_manage_orders` | BOOLEAN | Управление заказами |
| `can_manage_catalog` | BOOLEAN | Управление каталогом |
| `can_manage_clients` | BOOLEAN | Управление клиентами |
| `notes` | TEXT | Заметки |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `accounts_managerprofile_user_id_c1e4b7a3` — UNIQUE (1:1 связь)

---

## 2. catalog (Каталог товаров)

### `catalog_category` — Категории товаров

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `name` | VARCHAR(200) | Название категории |
| `slug` | VARCHAR(200) | Уникальный URL-идентификатор |
| `description` | TEXT | Описание |
| `parent_id` | BIGINT | Родительская категория (само-ссылка) |
| `image` | IMAGEFIELD | Изображение категории |
| `onec_ref_key` | UUID | Ключ категории в 1С |
| `onec_code` | VARCHAR(50) | Код категории в 1С |
| `is_active` | BOOLEAN | Отображается в каталоге |
| `order` | POSITIVEINTEGER | Порядок сортировки |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `catalog_category_slug_id3e0b7f` — UNIQUE
- `catalog_category_parent_id4e21b5c5` — на `parent_id`
- `catalog_category_is_active_8d0e9e1e` — на `is_active`
- `catalog_category_onec_ref_key_4e21b5c5` — на `onec_ref_key`
- **Составной:** `cat_active_order` — на `(is_active, order)`

**Связи:**
- `M:N` ↔ `catalog_product` (через `catalog_product_categories`)
- `N:1` → `catalog_category` (через `parent_id`)
- `1:N` → `catalog_product` (через `categories`)

---

### `catalog_product` — Товары

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `name` | VARCHAR(500) | Название товара |
| `slug` | VARCHAR(500) | Уникальный URL-идентификатор |
| `description` | TEXT | Описание |
| `short_description` | VARCHAR(500) | Краткое описание |
| `article` | VARCHAR(100) | Уникальный артикул |
| `barcode` | VARCHAR(50) | Штрих-код |
| `manufacturer` | VARCHAR(200) | Производитель |
| `country_of_origin` | VARCHAR(100) | Страна производства |
| `weight` | DECIMAL(10,3) | Вес в кг |
| `dimensions` | VARCHAR(100) | Габариты (Д×Ш×В) |
| `status` | VARCHAR(20) | `available` / `limited` / `out_of_stock` / `discontinued` |
| `main_image` | IMAGEFIELD | Главное изображение |
| `onec_ref_key` | UUID | Уникальный ключ товара в 1С |
| `onec_code` | VARCHAR(50) | Код товара в 1С |
| `onec_synced_at` | TIMESTAMP | Время последней синхронизации с 1С |
| `is_active` | BOOLEAN | Отображается в каталоге |
| `is_featured` | BOOLEAN | Рекомендуемый товар |
| `rating` | DECIMAL(3,2) | Рейтинг (0–5) |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `catalog_product_slug_id3e0b7f` — UNIQUE
- `catalog_product_article_4e21b5c5` — UNIQUE
- `catalog_product_onec_ref_key_8d0e9e1e` — UNIQUE
- `catalog_product_onec_code_4e21b5c5` — UNIQUE
- `catalog_product_is_active_8d0e9e1e` — на `is_active`
- `catalog_product_is_featured_4e21b5c5` — на `is_featured`
- `catalog_product_status_8d0e9e1e` — на `status`
- `catalog_product_created_at_4e21b5c5` — на `created_at`
- **Составной:** `prod_active_status` — на `(is_active, status)`
- **Составной:** `prod_feat_act_created` — на `(is_featured, is_active, created_at)`

**Связи:**
- `M:N` ↔ `catalog_category` (через `catalog_product_categories`)
- `1:N` → `catalog_productimage` (через `product`)
- `1:N` → `catalog_price` (через `product`)
- `1:N` → `catalog_stock` (через `product`)
- `1:N` → `orders_cartitem` (через `product`)
- `1:N` → `orders_orderitem` (через `product`)

---

### `catalog_productimage` — Изображения товаров

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `product_id` | BIGINT | Товар (ON DELETE CASCADE) |
| `image` | IMAGEFIELD | Изображение |
| `caption` | VARCHAR(200) | Подпись |
| `order` | POSITIVEINTEGER | Порядок отображения |
| `is_main` | BOOLEAN | Главное изображение |
| `created_at` | TIMESTAMP | Дата создания |

**Индексы:**
- `catalog_productimage_product_id_order_id3e0b7f` — на `(product_id, order)`
- `catalog_productimage_is_main_8d0e9e1e` — на `is_main`

---

### `catalog_price` — История цен

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `product_id` | BIGINT | Товар (ON DELETE CASCADE) |
| `value` | DECIMAL(12,2) | Цена |
| `old_value` | DECIMAL(12,2) | Старая цена (для скидки) |
| `currency` | VARCHAR(3) | Валюта (по умолчанию RUB) |
| `price_type` | VARCHAR(50) | `retail` / `wholesale` / `special` / `promo` |
| `min_quantity` | POSITIVEINTEGER | Минимальное количество |
| `onec_price_type_ref` | UUID | Тип цены в 1С |
| `is_active` | BOOLEAN | Активна ли цена |
| `valid_from` | TIMESTAMP | Действует с |
| `valid_to` | TIMESTAMP | Действует до |
| `created_at` | TIMESTAMP | Дата создания |

**Индексы:**
- `catalog_price_product_id_is_active_4e21b5c5` — на `(product_id, is_active)`
- `catalog_price_price_type_8d0e9e1e` — на `price_type`
- `catalog_price_valid_from_valid_to_4e21b5c5` — на `(valid_from, valid_to)`
- `catalog_price_is_active_8d0e9e1e` — на `is_active`
- **Составной:** `price_prod_active_created` — на `(product_id, is_active, -created_at)`

---

### `catalog_stock` — Остатки на складах

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `product_id` | BIGINT | Товар (ON DELETE CASCADE) |
| `warehouse` | VARCHAR(100) | Название склада |
| `warehouse_ref` | UUID | Ключ склада в 1С |
| `quantity` | DECIMAL(10,3) | Общее количество |
| `reserved_quantity` | DECIMAL(10,3) | Зарезервировано |
| `onec_synced_at` | TIMESTAMP | Последняя синхронизация с 1С |
| `is_active` | BOOLEAN | Запись активна |
| `last_updated` | TIMESTAMP | Последнее обновление |
| `created_at` | TIMESTAMP | Дата создания |

**Ограничения:**
- `UNIQUE (product_id, warehouse)` — одна запись на товар-склад

**Индексы:**
- `catalog_stock_product_id_warehouse_4e21b5c5` — на `(product_id, warehouse)`
- `catalog_stock_warehouse_8d0e9e1e` — на `warehouse`
- `catalog_stock_is_active_4e21b5c5` — на `is_active`
- `catalog_stock_onec_synced_at_8d0e9e1e` — на `onec_synced_at`

**Вычисляемые поля:**
- `available_quantity` = `quantity - reserved_quantity`
- `is_low_stock` = `available_quantity <= 10`

---

## 3. orders (Заказы и корзина)

### `orders_cart` — Корзина пользователя

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `user_id` | BIGINT | Владелец (ON DELETE CASCADE) |
| `session_key` | VARCHAR(40) | Ключ сессии для анонимных |
| `is_active` | BOOLEAN | Корзина активна |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `orders_cart_user_id_is_active_4e21b5c5` — на `(user_id, is_active)`
- `orders_cart_session_key_8d0e9e1e` — на `session_key`
- `orders_cart_created_at_4e21b5c5` — на `created_at`

**Связи:**
- `N:1` → `accounts_user` (через `user_id`)
- `1:N` → `orders_cartitem` (через `cart_id`)

---

### `orders_cartitem` — Позиции в корзине

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `cart_id` | BIGINT | Корзина (ON DELETE CASCADE) |
| `product_id` | BIGINT | Товар (ON DELETE CASCADE) |
| `quantity` | POSITIVEINTEGER | Количество |
| `price` | DECIMAL(12,2) | Цена при добавлении в корзину |
| `added_at` | TIMESTAMP | Дата добавления |
| `updated_at` | TIMESTAMP | Дата обновления |

**Ограничения:**
- `UNIQUE (cart_id, product_id)` — один товар в корзине

**Индексы:**
- `orders_cartitem_cart_id_product_id_4e21b5c5` — на `(cart_id, product_id)`
- `orders_cartitem_added_at_8d0e9e1e` — на `added_at`

**Вычисляемые поля:**
- `total_price` = `quantity * price`
- `is_available` = `product.is_active AND product.current_stock >= quantity`

---

### `orders_order` — Заказ клиента

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `order_number` | VARCHAR(20) | Уникальный номер (YYYYMMDDNNNN) |
| `user_id` | BIGINT | Клиент (ON DELETE PROTECT) |
| `status` | VARCHAR(20) | Статус (см. ниже) |
| `contact_person` | VARCHAR(255) | Контактное лицо |
| `phone` | VARCHAR(20) | Телефон |
| `email` | EMAILFIELD | Email для уведомлений |
| `delivery_address` | TEXT | Полный адрес доставки |
| `delivery_city` | VARCHAR(100) | Город |
| `delivery_postal_code` | VARCHAR(20) | Почтовый индекс |
| `delivery_notes` | TEXT | Примечания к доставке |
| `payment_status` | VARCHAR(20) | Статус оплаты (см. ниже) |
| `payment_method` | VARCHAR(20) | Способ оплаты (см. ниже) |
| `total_amount` | DECIMAL(12,2) | Общая сумма |
| `discount_amount` | DECIMAL(12,2) | Сумма скидки |
| `tax_amount` | DECIMAL(12,2) | Сумма налога |
| `final_amount` | DECIMAL(12,2) | Итоговая сумма к оплате |
| `onec_ref_key` | UUID | Ключ в 1С |
| `onec_document_number` | VARCHAR(50) | Номер документа в 1С |
| `onec_synced_at` | TIMESTAMP | Время синхронизации с 1С |
| `onec_sync_status` | VARCHAR(20) | `pending` / `synced` / `failed` / `not_needed` |
| `notes` | TEXT | Внутренние примечания |
| `manager_notes` | TEXT | Примечания менеджера |
| `is_urgent` | BOOLEAN | Срочный заказ |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `orders_order_order_number_id3e0b7f` — UNIQUE
- `orders_order_user_id_created_at_4e21b5c5` — на `(user_id, created_at)`
- `orders_order_created_at_8d0e9e1e` — на `created_at`
- `orders_order_onec_ref_key_4e21b5c5` — на `onec_ref_key`
- `orders_order_onec_sync_status_8d0e9e1e` — на `onec_sync_status`
- **Составной:** `ord_status_created_idx` — на `(status, -created_at)`
- **Составной:** `ord_paystat_created_idx` — на `(payment_status, -created_at)`
- **Составной:** `ord_user_status_idx` — на `(user_id, status)`

**Связи:**
- `N:1` → `accounts_user` (через `user_id`)
- `1:N` → `orders_orderitem` (через `order_id`)
- `1:N` → `orders_orderstatushistory` (через `order_id`)

---

### `orders_orderitem` — Позиции в заказе

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `order_id` | BIGINT | Заказ (ON DELETE CASCADE) |
| `product_id` | BIGINT | Товар (ON DELETE PROTECT) |
| `quantity` | POSITIVEINTEGER | Количество |
| `price` | DECIMAL(12,2) | Цена при оформлении заказа |
| `cart_item_price` | DECIMAL(12,2) | Цена в корзине (для сравнения) |
| `onec_ref_key` | UUID | Ключ позиции в 1С |
| `created_at` | TIMESTAMP | Дата создания |
| `updated_at` | TIMESTAMP | Дата обновления |

**Индексы:**
- `orders_orderitem_order_id_product_id_4e21b5c5` — на `(order_id, product_id)`
- `orders_orderitem_product_id_8d0e9e1e` — на `product_id`

**Вычисляемые поля:**
- `total_price` = `quantity * price`
- `price_difference` = `price - cart_item_price`
- `is_price_changed` = `cart_item_price IS NOT NULL AND price != cart_item_price`

---

### `orders_orderstatushistory` — История статусов заказов

| Поле | Тип | Описание |
|------|-----|----------|
| `id` | BIGSERIAL | Первичный ключ |
| `order_id` | BIGINT | Заказ (ON DELETE CASCADE) |
| `old_status` | VARCHAR(20) | Старый статус |
| `new_status` | VARCHAR(20) | Новый статус |
| `changed_by_id` | BIGINT | Пользователь, изменивший статус |
| `reason` | TEXT | Причина изменения |
| `notes` | TEXT | Дополнительные примечания |
| `changed_at` | TIMESTAMP | Время изменения |

**Индексы:**
- `orders_orderstatushistory_order_id_changed_at_4e21b5c5` — на `(order_id, changed_at)`
- `orders_orderstatushistory_changed_by_id_8d0e9e1e` — на `changed_by_id`

---

## Связи между таблицами

```
accounts_user (1) ──── (1) accounts_clientprofile
accounts_user (1) ──── (1) accounts_managerprofile
accounts_user (1) ──── (N) orders_order
accounts_user (1) ──── (N) orders_cart
accounts_user (1) ──── (N) orders_orderstatushistory (changed_by)

catalog_category (1) ──── (N) catalog_category (parent)
catalog_category (M) ──── (N) catalog_product (через catalog_product_categories)
catalog_category (1) ──── (N) catalog_product (categories)

catalog_product (1) ──── (N) catalog_productimage
catalog_product (1) ──── (N) catalog_price
catalog_product (1) ──── (N) catalog_stock
catalog_product (1) ──── (N) orders_cartitem
catalog_product (1) ──── (N) orders_orderitem

orders_cart (1) ──── (N) orders_cartitem
orders_order (1) ──── (N) orders_orderitem
orders_order (1) ──── (N) orders_orderstatushistory
```

---

## Статусы и справочники

### `accounts_user.role`
| Значение | Описание |
|----------|----------|
| `client` | Клиент |
| `manager` | Менеджер |
| `admin` | Администратор |

### `catalog_product.status`
| Значение | Описание |
|----------|----------|
| `available` | В наличии |
| `limited` | Ограниченное количество |
| `out_of_stock` | Нет в наличии |
| `discontinued` | Снят с производства |

### `catalog_price.price_type`
| Значение | Описание |
|----------|----------|
| `retail` | Розничная |
| `wholesale` | Оптовая |
| `special` | Специальная |
| `promo` | Акционная |

### `orders_order.status`
| Значение | Описание |
|----------|----------|
| `new` | Новый |
| `processing` | В обработке |
| `confirmed` | Подтверждён |
| `assembling` | Комплектуется |
| `shipped` | Отгружен |
| `delivered` | Доставлен |
| `cancelled` | Отменён |
| `returned` | Возвращён |

### `orders_order.payment_status`
| Значение | Описание |
|----------|----------|
| `pending` | Ожидает оплаты |
| `partial` | Частично оплачен |
| `paid` | Оплачен |
| `refunded` | Возврат |
| `failed` | Ошибка оплаты |

### `orders_order.payment_method`
| Значение | Описание |
|----------|----------|
| `cash` | Наличные |
| `card` | Банковская карта |
| `transfer` | Банковский перевод |
| `online` | Онлайн-оплата |

### `catalog_category.onec_sync_status`
| Значение | Описание |
|----------|----------|
| `not_linked` | Не привязан к 1С |
| `pending` | Ожидает синхронизации |
| `synced` | Синхронизирован |
| `failed` | Ошибка синхронизации |

### `orders_order.onec_sync_status`
| Значение | Описание |
|----------|----------|
| `pending` | Ожидает синхронизации |
| `synced` | Синхронизирован |
| `failed` | Ошибка синхронизации |
| `not_needed` | Синхронизация не требуется |

---

## Индексы

### Одиночные индексы

| Таблица | Поле | Назначение |
|---------|------|------------|
| `accounts_user` | `email` | Уникальный поиск по email |
| `accounts_user` | `role` | Фильтрация по роли |
| `accounts_user` | `date_joined` | Сортировка по регистрации |
| `accounts_clientprofile` | `inn` | Поиск по ИНН |
| `accounts_clientprofile` | `onec_ref_key` | Поиск по ключу 1С |
| `accounts_clientprofile` | `is_active_client` | Фильтр активных клиентов |
| `catalog_category` | `slug` | Уникальный URL |
| `catalog_category` | `parent_id` | Иерархия категорий |
| `catalog_category` | `is_active` | Фильтр активных |
| `catalog_product` | `slug` | Уникальный URL |
| `catalog_product` | `article` | Уникальный артикул |
| `catalog_product` | `onec_ref_key` | Уникальный ключ 1С |
| `catalog_product` | `onec_code` | Уникальный код 1С |
| `catalog_product` | `is_active` | Фильтр активных |
| `catalog_product` | `is_featured` | Фильтр рекомендуемых |
| `catalog_product` | `status` | Фильтр по статусу |
| `catalog_productimage` | `product_id` | Поиск изображений товара |
| `catalog_productimage` | `is_main` | Фильтр главного изображения |
| `catalog_price` | `product_id` | Поиск цен товара |
| `catalog_price` | `price_type` | Фильтр по типу цены |
| `catalog_price` | `valid_from` / `valid_to` | Проверка актуальности |
| `catalog_stock` | `product_id` / `warehouse` | Уникальная запись на товар-склад |
| `catalog_stock` | `warehouse` | Поиск по складу |
| `catalog_stock` | `is_active` | Фильтр активных записей |
| `orders_cart` | `user_id` / `is_active` | Поиск активной корзины |
| `orders_cart` | `session_key` | Поиск по сессии |
| `orders_cartitem` | `cart_id` / `product_id` | Уникальная запись в корзине |
| `orders_order` | `order_number` | Уникальный номер заказа |
| `orders_order` | `user_id` / `created_at` | История заказов |
| `orders_order` | `status` | Фильтр по статусу |
| `orders_order` | `payment_status` | Фильтр по оплате |
| `orders_order` | `onec_ref_key` | Поиск по ключу 1С |
| `orders_order` | `onec_sync_status` | Фильтр по синхронизации |
| `orders_orderitem` | `order_id` / `product_id` | Позиции заказа |
| `orders_orderitem` | `product_id` | Поиск по товару |
| `orders_orderstatushistory` | `order_id` / `changed_at` | История статусов |
| `orders_orderstatushistory` | `changed_by_id` | История действий пользователя |

### Составные индексы

| Таблица | Индекс | Поля | Назначение |
|---------|--------|------|------------|
| `catalog_category` | `cat_active_order` | `(is_active, order)` | Сортировка каталога |
| `catalog_product` | `prod_active_status` | `(is_active, status)` | Фильтр доступных товаров |
| `catalog_product` | `prod_feat_act_created` | `(is_featured, is_active, created_at)` | Рекомендуемые |
| `catalog_price` | `price_prod_active_created` | `(product_id, is_active, -created_at)` | Актуальная цена |
| `orders_order` | `ord_status_created_idx` | `(status, -created_at)` | Дашборд менеджера: заказы по статусу |
| `orders_order` | `ord_paystat_created_idx` | `(payment_status, -created_at)` | Отчёты по оплатам |
| `orders_order` | `ord_user_status_idx` | `(user_id, status)` | История заказов клиента с фильтром |

---

## Примечания

1. **Генерация номера заказа** — `YYYYMMDDNNNN` (например, `202611250001`), генерируется автоматически через `select_for_update()` для защиты от race condition.

2. **Авто-создание профилей** — сигналы `accounts.signals` автоматически создают `ClientProfile` или `ManagerProfile` при регистрации пользователя.

3. **Синхронизация с 1С** — все ключевые модели (`Product`, `Category`, `Order`, `Stock`) содержат поля `onec_ref_key`, `onec_code`, `onec_synced_at`, `onec_sync_status`.

4. **Остатки** — `Stock.available_quantity = quantity - reserved_quantity`. При изменении статуса заказа автоматически обновляются резервы.

5. **Удаление пользователя** — `ON DELETE CASCADE` для корзин и профилей, `ON DELETE PROTECT` для заказов (нельзя удалить клиента с заказами).

---

*Сгенерировано автоматически на основе Django моделей*  
*Версия: 1.0 | Дата: 25 ноября 2026*
