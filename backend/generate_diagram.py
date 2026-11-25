#!/usr/bin/env python
"""
Генерация ER-диаграммы RegionShop в PNG через Pillow.
"""
from PIL import Image, ImageDraw, ImageFont
import os

# Цвета
WHITE = '#ffffff'
BLACK = '#1f2937'
DARK_GRAY = '#6b7280'
LINE_GRAY = '#d1d5db'
LINE_STRONG = '#9ca3af'
SHADOW = '#e5e7eb'
BLUE = '#3b82f6'
GREEN = '#10b981'
ORANGE = '#f59e0b'
YELLOW = '#eab308'
PURPLE = '#8b5cf6'
CYAN = '#06b6d4'
TEAL = '#14b8a6'
ORANGE_LIGHT = '#f59e0b'


def draw_rounded_rect(draw, xy, radius=6, fill=WHITE, outline=LINE_STRONG, width=1):
    """Рисует скруглённый прямоугольник."""
    x0, y0, x1, y1 = xy
    r = radius
    draw.rectangle([x0 + r, y0, x1 - r, y1], fill=fill, outline=outline, width=width)
    draw.rectangle([x0, y0 + r, x1, y1 - r], fill=fill, outline=outline, width=width)
    draw.arc([x0, y0, x0 + 2*r, y0 + 2*r], 180, 270, fill=outline, width=width)
    draw.arc([x1 - 2*r, y0, x1, y0 + 2*r], 270, 360, fill=outline, width=width)
    draw.arc([x0, y1 - 2*r, x0 + 2*r, y1], 90, 180, fill=outline, width=width)
    draw.arc([x1 - 2*r, y1 - 2*r, x1, y1], 0, 90, fill=outline, width=width)


def draw_text_ellipsis(draw, text, x, y, max_w, font, fill, font_small=None):
    """Рисует текст с многоточием, если не помещается."""
    if font_small and draw.textlength(text, font=font) > max_w:
        short = text
        while draw.textlength(short, font=font_small) > max_w - 20 and len(short) > 3:
            short = short[:-1]
        text = short + '...'
        font = font_small
    draw.text((x, y), text, fill=fill, font=font)
    return draw.textlength(text, font=font) + 5


def draw_connection(draw, x1, y1, x2, y2, line_color=LINE_STRONG, dashed=True):
    """Рисует линию связи."""
    if dashed:
        draw.line([(x1, y1), (x2, y2)], fill=line_color, width=1)
    else:
        draw.line([(x1, y1), (x2, y2)], fill=line_color, width=2)


def draw_table(draw, table, fonts):
    """Рисует таблицу."""
    x = table['x']
    y = table['y']
    w = 260
    header_h = 36
    row_h = 26
    h = header_h + len(table['fields']) * row_h
    color = table['color']
    
    # Тень
    draw.rounded_rectangle([x-2, y-2, x+w+2, y+h+2], radius=8, fill=SHADOW)
    
    # Фон
    draw.rounded_rectangle([x, y, x+w, y+h], radius=6, fill=WHITE, outline=LINE_STRONG, width=2)
    
    # Заголовок
    draw.rounded_rectangle([x, y, x+w, y+header_h], radius=6, fill=color)
    
    # Текст заголовка
    draw.text((x + w//2 - draw.textlength(table['id'], font=fonts['hdr'])//2, y + 12),
              table['id'], fill=WHITE, font=fonts['hdr'])
    
    # Поля
    for i, field in enumerate(table['fields']):
        fy = y + header_h + i * row_h
        
        # Иконка
        if field.get('pk'):
            draw.text((x + 10, fy + 8), 'PK', fill=YELLOW, font=fonts['small'])
            name_x = x + 34
        elif field.get('fk'):
            draw.text((x + 10, fy + 8), 'FK', fill=PURPLE, font=fonts['small'])
            name_x = x + 34
        else:
            name_x = x + 10
        
        # Название поля
        name_w = draw.textlength(field['name'], font=fonts['bold'])
        draw.text((name_x, fy + 8), field['name'], fill=BLACK, font=fonts['bold'])
        name_x += name_w + 8
        
        # Тип
        type_w = draw.textlength(field['type'], font=fonts['mono'])
        draw.text((name_x, fy + 8), field['type'], fill=DARK_GRAY, font=fonts['mono'])
        name_x += type_w + 6
        
        # Метки
        if field.get('unq'):
            draw.text((name_x, fy + 8), 'UNQ', fill=CYAN, font=fonts['small'])
            name_x += 30
        if field.get('idx'):
            draw.text((name_x, fy + 8), 'IDX', fill=TEAL, font=fonts['small'])
            name_x += 30
        if field.get('null'):
            draw.text((name_x, fy + 8), 'NULL', fill=ORANGE_LIGHT, font=fonts['small'])
            name_x += 30
    
    table['_y'] = y
    table['_h'] = h
    table['_x'] = x
    table['_w'] = w


def draw_connection_label(draw, x1, y1, x2, y2, label, type_label):
    """Рисует метку на линии связи."""
    mx = (x1 + x2) / 2
    my = (y1 + y2) / 2
    
    # Фон метки
    tw = draw.textlength(f"{type_label}", font=fonts['small']) + 20
    th = 20
    draw.rounded_rectangle([mx - tw//2 - 4, my - th//2 - 2, mx + tw//2 + 4, my + th//2 + 2],
                           radius=3, fill=WHITE, outline=LINE_STRONG, width=1)
    
    # Текст
    draw.text((mx - tw//2, my - 6), type_label, fill=BLACK, font=fonts['small'])
    draw.text((mx - draw.textlength(label, font=fonts['tiny'])//2, my + 4),
              label, fill=DARK_GRAY, font=fonts['tiny'])


# Таблицы
tables = [
    # Role
    {'id': 'accounts_role', 'x': 100, 'y': 80, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'name', 'type': 'VARCHAR(50)', 'unq': True},
     ]},
    
    # User
    {'id': 'accounts_user', 'x': 500, 'y': 80, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'email', 'type': 'EMAILFIELD', 'unq': True},
         {'name': 'username', 'type': 'VARCHAR(150)', 'null': True},
         {'name': 'password', 'type': 'VARCHAR(128)'},
         {'name': 'phone', 'type': 'VARCHAR(17)', 'null': True},
         {'name': 'role_id', 'type': 'BIGINT', 'fk': True, 'idx': True},
         {'name': 'is_active', 'type': 'BOOLEAN', 'idx': True},
         {'name': 'date_joined', 'type': 'TIMESTAMP', 'idx': True},
     ]},
    
    # ClientProfile
    {'id': 'accounts_clientprofile', 'x': 100, 'y': 380, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'user_id', 'type': 'BIGINT', 'fk': True, 'unq': True},
         {'name': 'company_name', 'type': 'VARCHAR(255)', 'null': True},
         {'name': 'inn', 'type': 'VARCHAR(12)'},
         {'name': 'onec_ref_key', 'type': 'UUID', 'null': True, 'idx': True},
         {'name': 'is_active_client', 'type': 'BOOLEAN', 'idx': True},
     ]},
    
    # ManagerProfile
    {'id': 'accounts_managerprofile', 'x': 500, 'y': 380, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'user_id', 'type': 'BIGINT', 'fk': True, 'unq': True},
         {'name': 'department_id', 'type': 'BIGINT', 'fk': True, 'null': True},
         {'name': 'position_id', 'type': 'BIGINT', 'fk': True, 'null': True},
         {'name': 'work_phone', 'type': 'VARCHAR(17)', 'null': True},
         {'name': 'can_manage_orders', 'type': 'BOOLEAN'},
     ]},
    
    # Department
    {'id': 'accounts_department', 'x': 900, 'y': 380, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'name', 'type': 'VARCHAR(100)', 'unq': True},
     ]},
    
    # Position
    {'id': 'accounts_position', 'x': 1200, 'y': 380, 'color': BLUE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'name', 'type': 'VARCHAR(100)', 'unq': True},
     ]},
    
    # Category
    {'id': 'catalog_category', 'x': 100, 'y': 600, 'color': GREEN,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'slug', 'type': 'VARCHAR(200)', 'unq': True},
         {'name': 'parent_id', 'type': 'BIGINT', 'fk': True, 'null': True},
         {'name': 'is_active', 'type': 'BOOLEAN', 'idx': True},
         {'name': 'order', 'type': 'POSINT', 'idx': True},
     ]},
    
    # Product
    {'id': 'catalog_product', 'x': 500, 'y': 600, 'color': GREEN,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'slug', 'type': 'VARCHAR(500)', 'unq': True},
         {'name': 'article', 'type': 'VARCHAR(100)', 'unq': True},
         {'name': 'onec_ref_key', 'type': 'UUID', 'unq': True},
         {'name': 'status', 'type': 'VARCHAR(20)'},
         {'name': 'is_active', 'type': 'BOOLEAN', 'idx': True},
         {'name': 'created_at', 'type': 'TIMESTAMP', 'idx': True},
     ]},
    
    # ProductImage
    {'id': 'catalog_productimage', 'x': 900, 'y': 600, 'color': GREEN,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'product_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'image', 'type': 'IMAGEFIELD'},
         {'name': 'is_main', 'type': 'BOOLEAN', 'idx': True},
     ]},
    
    # Price
    {'id': 'catalog_price', 'x': 100, 'y': 800, 'color': GREEN,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'product_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'value', 'type': 'DECIMAL(12,2)'},
         {'name': 'price_type', 'type': 'VARCHAR(50)'},
         {'name': 'is_active', 'type': 'BOOLEAN', 'idx': True},
         {'name': 'valid_from', 'type': 'TIMESTAMP', 'idx': True},
     ]},
    
    # Stock
    {'id': 'catalog_stock', 'x': 500, 'y': 800, 'color': GREEN,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'product_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'warehouse', 'type': 'VARCHAR(100)', 'unq': True},
         {'name': 'quantity', 'type': 'DECIMAL(10,3)'},
         {'name': 'reserved_quantity', 'type': 'DECIMAL(10,3)'},
     ]},
    
    # Cart
    {'id': 'orders_cart', 'x': 100, 'y': 1020, 'color': ORANGE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'user_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'session_key', 'type': 'VARCHAR(40)', 'null': True},
         {'name': 'is_active', 'type': 'BOOLEAN', 'idx': True},
     ]},
    
    # CartItem
    {'id': 'orders_cartitem', 'x': 500, 'y': 1020, 'color': ORANGE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'cart_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'product_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'quantity', 'type': 'POSINT'},
         {'name': 'price', 'type': 'DECIMAL(12,2)'},
     ]},
    
    # Order
    {'id': 'orders_order', 'x': 900, 'y': 1020, 'color': ORANGE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'order_number', 'type': 'VARCHAR(20)', 'unq': True},
         {'name': 'user_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'status', 'type': 'VARCHAR(20)'},
         {'name': 'payment_status', 'type': 'VARCHAR(20)'},
         {'name': 'total_amount', 'type': 'DECIMAL(12,2)'},
         {'name': 'final_amount', 'type': 'DECIMAL(12,2)'},
         {'name': 'created_at', 'type': 'TIMESTAMP', 'idx': True},
     ]},
    
    # OrderItem
    {'id': 'orders_orderitem', 'x': 100, 'y': 1220, 'color': ORANGE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'order_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'product_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'quantity', 'type': 'POSINT'},
         {'name': 'price', 'type': 'DECIMAL(12,2)'},
     ]},
    
    # OrderStatusHistory
    {'id': 'orders_orderstatushistory', 'x': 500, 'y': 1220, 'color': ORANGE,
     'fields': [
         {'name': 'id', 'type': 'BIGSERIAL', 'pk': True},
         {'name': 'order_id', 'type': 'BIGINT', 'fk': True},
         {'name': 'old_status', 'type': 'VARCHAR(20)', 'null': True},
         {'name': 'new_status', 'type': 'VARCHAR(20)'},
         {'name': 'changed_by_id', 'type': 'BIGINT', 'fk': True, 'null': True},
         {'name': 'changed_at', 'type': 'TIMESTAMP', 'idx': True},
     ]},
]

# Связи
connections = [
    ('accounts_role', 'accounts_user', '1:N', 'role_id'),
    ('accounts_user', 'accounts_clientprofile', '1:1', 'user_id'),
    ('accounts_user', 'accounts_managerprofile', '1:1', 'user_id'),
    ('accounts_department', 'accounts_managerprofile', '1:N', 'department_id'),
    ('accounts_position', 'accounts_managerprofile', '1:N', 'position_id'),
    ('catalog_category', 'catalog_product', 'M:N', 'categories'),
    ('catalog_product', 'catalog_productimage', '1:N', 'product_id'),
    ('catalog_product', 'catalog_price', '1:N', 'product_id'),
    ('catalog_product', 'catalog_stock', '1:N', 'product_id'),
    ('accounts_user', 'orders_cart', '1:N', 'user_id'),
    ('orders_cart', 'orders_cartitem', '1:N', 'cart_id'),
    ('catalog_product', 'orders_cartitem', '1:N', 'product_id'),
    ('accounts_user', 'orders_order', '1:N', 'user_id'),
    ('orders_order', 'orders_orderitem', '1:N', 'order_id'),
    ('catalog_product', 'orders_orderitem', '1:N', 'product_id'),
    ('orders_order', 'orders_orderstatushistory', '1:N', 'order_id'),
    ('accounts_user', 'orders_orderstatushistory', '1:N', 'changed_by'),
]

# Создаём изображение
width = 1500
height = 1560
img = Image.new('RGB', (width, height), WHITE)
draw = ImageDraw.Draw(img)

# Шрифты (попробуем системные)
try:
    fonts = {
        'hdr': ImageFont.truetype('segoeui.ttf', 13),
        'bold': ImageFont.truetype('segoeuib.ttf', 11),
        'normal': ImageFont.truetype('segoeui.ttf', 11),
        'mono': ImageFont.truetype('consola.ttf', 10),
        'small': ImageFont.truetype('segoeui.ttf', 9),
        'tiny': ImageFont.truetype('segoeui.ttf', 8),
    }
except:
    fonts = {
        'hdr': ImageFont.load_default(),
        'bold': ImageFont.load_default(),
        'normal': ImageFont.load_default(),
        'mono': ImageFont.load_default(),
        'small': ImageFont.load_default(),
        'tiny': ImageFont.load_default(),
    }

# Предварительно вычисляем размеры таблиц (без отрисовки)
TABLE_W = 260
HEADER_H = 36
ROW_H = 26

for table in tables:
    table['_x'] = table['x']
    table['_y'] = table['y']
    table['_w'] = TABLE_W
    table['_h'] = HEADER_H + len(table['fields']) * ROW_H

# 1. Рисуем связи (под таблицами)
for from_id, to_id, type_label, label in connections:
    from_table = next((t for t in tables if t['id'] == from_id), None)
    to_table = next((t for t in tables if t['id'] == to_id), None)
    if not from_table or not to_table:
        continue

    x1 = from_table['_x'] + from_table['_w'] // 2
    y1 = from_table['_y'] + from_table['_h'] // 2
    x2 = to_table['_x'] + to_table['_w'] // 2
    y2 = to_table['_y'] + to_table['_h'] // 2

    dx = x2 - x1
    dy = y2 - y1

    if abs(dx) > abs(dy):
        if dx > 0:
            x1 = from_table['_x'] + from_table['_w']
            x2 = to_table['_x']
        else:
            x1 = from_table['_x']
            x2 = to_table['_x'] + to_table['_w']
    else:
        if dy > 0:
            y1 = from_table['_y'] + from_table['_h']
            y2 = to_table['_y']
        else:
            y1 = from_table['_y']
            y2 = to_table['_y'] + to_table['_h']

    draw_connection(draw, x1, y1, x2, y2)
    draw_connection_label(draw, x1, y1, x2, y2, label, type_label)

# 2. Рисуем таблицы поверх связей
for table in tables:
    draw_table(draw, table, fonts)

# Заголовок
draw.text((width//2 - 150, 30), 'RegionShop — ER-диаграмма базы данных', fill=BLACK, font=fonts['bold'])
draw.text((width//2 - 120, 55), 'PostgreSQL 16  |  Django 5.0  |  15 таблиц', fill=DARK_GRAY, font=fonts['normal'])

# Легенда
ly = 1470
draw.text((50, ly), 'Легенда:', fill=BLACK, font=fonts['bold'])
legend_items = [
    ('PK', YELLOW),
    ('FK', PURPLE),
    ('UNQ', CYAN),
    ('IDX', TEAL),
    ('NULL', ORANGE_LIGHT),
]
for i, (text, color) in enumerate(legend_items):
    lx = 50 + i * 100
    draw.text((lx, ly + 25), text, fill=color, font=fonts['small'])

# Сохраняем
out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regionshop_er_diagram.png')
img.save(out_path, 'PNG')
print(f'PNG сохранён: {out_path}')
print(f'Размер: {img.size[0]}x{img.size[1]}')
