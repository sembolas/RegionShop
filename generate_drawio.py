#!/usr/bin/env python
"""
Генератор ER-схемы RegionShop в формате draw.io (diagrams.net).

Результат — database_schema.drawio: открывается в diagrams.net как
нативная ER-диаграмма (таблицы со строками-атрибутами + связи crow's foot).

Запуск:  python generate_drawio.py
"""
import html

OUT_FILE = 'database_schema.drawio'

HEADER_H = 32          # высота заголовка таблицы
ROW_H = 26             # высота строки атрибута
COL_MARKER = 46        # ширина колонки маркера (PK/FK)
COL_NAME = 130         # ширина колонки имени
COL_TYPE = 84          # ширина колонки типа
TABLE_W = COL_MARKER + COL_NAME + COL_TYPE
ROW_GAP = 70           # вертикальный отступ между рядами
COL_GAP = 110          # горизонтальный отступ между колонками

# Цвета по модулям: (заливка таблицы, обводка, заливка заголовка, цвет заголовка)
MODULE_COLORS = {
    'accounts': ('#dbeafe', '#2563eb', '#3b82f6', '#ffffff'),
    'catalog': ('#dcfce7', '#16a34a', '#10b981', '#ffffff'),
    'orders': ('#fef3c7', '#d97706', '#f59e0b', '#ffffff'),
}

# ---------------------------------------------------------------------------
# Описание таблиц.
# row / col — положение на полотне (auto-раскладка по сетке).
# fields: (имя, тип, маркер) где маркер: pk | fk | '' ; flags — доп. метки.
# ---------------------------------------------------------------------------
TABLES = [
    {'id': 'accounts_role', 'module': 'accounts', 'row': 0, 'col': 0, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('name', 'VARCHAR(50)', '', 'UNIQUE'),
    ]},
    {'id': 'accounts_user', 'module': 'accounts', 'row': 0, 'col': 1, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('password', 'VARCHAR(128)', '', ''),
        ('email', 'VARCHAR(254)', '', 'UNIQUE'),
        ('username', 'VARCHAR(150)', '', ''),
        ('first_name', 'VARCHAR(150)', '', ''),
        ('last_name', 'VARCHAR(150)', '', ''),
        ('phone', 'VARCHAR(17)', '', 'NULL'),
        ('role_id', 'BIGINT', 'fk', ''),
        ('is_verified', 'BOOLEAN', '', ''),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('is_staff', 'BOOLEAN', '', ''),
        ('is_superuser', 'BOOLEAN', '', ''),
        ('date_joined', 'TIMESTAMPTZ', '', 'IDX'),
        ('last_login', 'TIMESTAMPTZ', '', 'NULL'),
    ]},
    {'id': 'accounts_clientprofile', 'module': 'accounts', 'row': 1, 'col': 0, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('user_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('company_name', 'VARCHAR(255)', '', 'NULL'),
        ('inn', 'VARCHAR(12)', '', 'IDX'),
        ('kpp', 'VARCHAR(9)', '', 'NULL'),
        ('legal_address', 'TEXT', '', 'NULL'),
        ('actual_address', 'TEXT', '', 'NULL'),
        ('contact_person', 'VARCHAR(255)', '', 'NULL'),
        ('onec_ref_key', 'UUID', '', 'IDX/NULL'),
        ('onec_sync_status', 'VARCHAR(20)', '', 'IDX'),
        ('onec_synced_at', 'TIMESTAMPTZ', '', 'NULL'),
        ('is_active_client', 'BOOLEAN', '', 'IDX'),
        ('notes', 'TEXT', '', 'NULL'),
        ('created_at', 'TIMESTAMPTZ', '', 'IDX'),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'accounts_managerprofile', 'module': 'accounts', 'row': 1, 'col': 1, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('user_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('department_id', 'BIGINT', 'fk', 'NULL'),
        ('position_id', 'BIGINT', 'fk', 'NULL'),
        ('work_phone', 'VARCHAR(17)', '', 'NULL'),
        ('internal_extension', 'VARCHAR(10)', '', 'NULL'),
        ('can_manage_orders', 'BOOLEAN', '', ''),
        ('can_manage_catalog', 'BOOLEAN', '', ''),
        ('can_manage_clients', 'BOOLEAN', '', ''),
        ('notes', 'TEXT', '', 'NULL'),
        ('created_at', 'TIMESTAMPTZ', '', ''),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'accounts_department', 'module': 'accounts', 'row': 1, 'col': 2, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('name', 'VARCHAR(100)', '', 'UNIQUE'),
    ]},
    {'id': 'accounts_position', 'module': 'accounts', 'row': 1, 'col': 3, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('name', 'VARCHAR(100)', '', 'UNIQUE'),
    ]},
    {'id': 'catalog_category', 'module': 'catalog', 'row': 2, 'col': 0, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('name', 'VARCHAR(200)', '', ''),
        ('slug', 'VARCHAR(200)', '', 'UNIQUE'),
        ('description', 'TEXT', '', 'NULL'),
        ('parent_id', 'BIGINT', 'fk', 'NULL'),
        ('image', 'VARCHAR(100)', '', 'NULL'),
        ('onec_ref_key', 'UUID', '', 'IDX/NULL'),
        ('onec_code', 'VARCHAR(50)', '', 'NULL'),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('order', 'INTEGER', '', 'IDX'),
        ('created_at', 'TIMESTAMPTZ', '', ''),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'catalog_product', 'module': 'catalog', 'row': 2, 'col': 1, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('name', 'VARCHAR(500)', '', ''),
        ('slug', 'VARCHAR(500)', '', 'UNIQUE'),
        ('article', 'VARCHAR(100)', '', 'UNIQUE'),
        ('description', 'TEXT', '', 'NULL'),
        ('short_description', 'VARCHAR(500)', '', 'NULL'),
        ('barcode', 'VARCHAR(50)', '', 'NULL'),
        ('manufacturer', 'VARCHAR(200)', '', 'NULL'),
        ('country_of_origin', 'VARCHAR(100)', '', 'NULL'),
        ('weight', 'NUMERIC(10,3)', '', 'NULL'),
        ('dimensions', 'VARCHAR(100)', '', 'NULL'),
        ('status', 'VARCHAR(20)', '', 'IDX'),
        ('main_image', 'VARCHAR(100)', '', 'NULL'),
        ('onec_ref_key', 'UUID', '', 'UNIQUE'),
        ('onec_code', 'VARCHAR(50)', '', 'UNIQUE'),
        ('onec_synced_at', 'TIMESTAMPTZ', '', 'NULL'),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('is_featured', 'BOOLEAN', '', 'IDX'),
        ('rating', 'NUMERIC(3,2)', '', ''),
        ('created_at', 'TIMESTAMPTZ', '', 'IDX'),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'catalog_productimage', 'module': 'catalog', 'row': 2, 'col': 2, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('product_id', 'BIGINT', 'fk', ''),
        ('image', 'VARCHAR(100)', '', ''),
        ('caption', 'VARCHAR(200)', '', 'NULL'),
        ('order', 'INTEGER', '', 'IDX'),
        ('is_main', 'BOOLEAN', '', 'IDX'),
        ('created_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'catalog_price', 'module': 'catalog', 'row': 2, 'col': 3, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('product_id', 'BIGINT', 'fk', 'IDX'),
        ('value', 'NUMERIC(12,2)', '', ''),
        ('old_value', 'NUMERIC(12,2)', '', 'NULL'),
        ('currency', 'VARCHAR(3)', '', ''),
        ('price_type', 'VARCHAR(50)', '', 'IDX'),
        ('min_quantity', 'INTEGER', '', ''),
        ('onec_price_type_ref', 'UUID', '', 'NULL'),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('valid_from', 'TIMESTAMPTZ', '', 'IDX'),
        ('valid_to', 'TIMESTAMPTZ', '', 'IDX/NULL'),
        ('created_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'catalog_stock', 'module': 'catalog', 'row': 3, 'col': 0, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('product_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('warehouse', 'VARCHAR(100)', '', 'UNIQUE/IDX'),
        ('warehouse_ref', 'UUID', '', 'NULL'),
        ('quantity', 'NUMERIC(10,3)', '', ''),
        ('reserved_quantity', 'NUMERIC(10,3)', '', ''),
        ('onec_synced_at', 'TIMESTAMPTZ', '', 'IDX/NULL'),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('last_updated', 'TIMESTAMPTZ', '', ''),
        ('created_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'orders_cart', 'module': 'orders', 'row': 3, 'col': 1, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('user_id', 'BIGINT', 'fk', 'IDX'),
        ('session_key', 'VARCHAR(40)', '', 'NULL/IDX'),
        ('is_active', 'BOOLEAN', '', 'IDX'),
        ('created_at', 'TIMESTAMPTZ', '', 'IDX'),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'orders_cartitem', 'module': 'orders', 'row': 3, 'col': 2, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('cart_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('product_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('quantity', 'INTEGER', '', ''),
        ('price', 'NUMERIC(12,2)', '', 'NULL'),
        ('added_at', 'TIMESTAMPTZ', '', 'IDX'),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'orders_order', 'module': 'orders', 'row': 3, 'col': 3, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('order_number', 'VARCHAR(20)', '', 'UNIQUE'),
        ('user_id', 'BIGINT', 'fk', 'IDX'),
        ('status', 'VARCHAR(20)', '', 'IDX'),
        ('contact_person', 'VARCHAR(255)', '', ''),
        ('phone', 'VARCHAR(20)', '', ''),
        ('email', 'VARCHAR(254)', '', ''),
        ('delivery_address', 'TEXT', '', ''),
        ('delivery_city', 'VARCHAR(100)', '', ''),
        ('delivery_postal_code', 'VARCHAR(20)', '', 'NULL'),
        ('delivery_notes', 'TEXT', '', 'NULL'),
        ('payment_status', 'VARCHAR(20)', '', 'IDX'),
        ('payment_method', 'VARCHAR(20)', '', ''),
        ('total_amount', 'NUMERIC(12,2)', '', ''),
        ('discount_amount', 'NUMERIC(12,2)', '', ''),
        ('tax_amount', 'NUMERIC(12,2)', '', ''),
        ('final_amount', 'NUMERIC(12,2)', '', ''),
        ('onec_ref_key', 'UUID', '', 'IDX/NULL'),
        ('onec_document_number', 'VARCHAR(50)', '', 'NULL'),
        ('onec_sync_status', 'VARCHAR(20)', '', 'IDX'),
        ('onec_synced_at', 'TIMESTAMPTZ', '', 'NULL'),
        ('notes', 'TEXT', '', 'NULL'),
        ('manager_notes', 'TEXT', '', 'NULL'),
        ('is_urgent', 'BOOLEAN', '', ''),
        ('created_at', 'TIMESTAMPTZ', '', 'IDX'),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'orders_orderitem', 'module': 'orders', 'row': 4, 'col': 0, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('order_id', 'BIGINT', 'fk', 'UNIQUE'),
        ('product_id', 'BIGINT', 'fk', 'IDX'),
        ('quantity', 'INTEGER', '', ''),
        ('price', 'NUMERIC(12,2)', '', ''),
        ('cart_item_price', 'NUMERIC(12,2)', '', 'NULL'),
        ('onec_ref_key', 'UUID', '', 'NULL'),
        ('created_at', 'TIMESTAMPTZ', '', ''),
        ('updated_at', 'TIMESTAMPTZ', '', ''),
    ]},
    {'id': 'orders_orderstatushistory', 'module': 'orders', 'row': 4, 'col': 1, 'fields': [
        ('id', 'BIGSERIAL', 'pk', ''),
        ('order_id', 'BIGINT', 'fk', 'IDX'),
        ('old_status', 'VARCHAR(20)', '', 'NULL'),
        ('new_status', 'VARCHAR(20)', '', ''),
        ('changed_by_id', 'BIGINT', 'fk', 'NULL/IDX'),
        ('reason', 'TEXT', '', 'NULL'),
        ('notes', 'TEXT', '', 'NULL'),
        ('changed_at', 'TIMESTAMPTZ', '', 'IDX'),
    ]},
]

# ---------------------------------------------------------------------------
# Связи: (from, to, тип, подпись FK, стиль кардинальности)
# ---------------------------------------------------------------------------
EDGES = [
    ('accounts_role', 'accounts_user', '1:N', 'role_id', 'one_many'),
    ('accounts_user', 'accounts_clientprofile', '1:1', 'user_id', 'one_one'),
    ('accounts_user', 'accounts_managerprofile', '1:1', 'user_id', 'one_one'),
    ('accounts_department', 'accounts_managerprofile', '1:N', 'department_id', 'one_many'),
    ('accounts_position', 'accounts_managerprofile', '1:N', 'position_id', 'one_many'),
    ('catalog_category', 'catalog_product', 'M:N', 'product_categories', 'many_many'),
    ('catalog_category', 'catalog_category', '1:N', 'parent_id (self)', 'one_many'),
    ('catalog_product', 'catalog_productimage', '1:N', 'product_id', 'one_many'),
    ('catalog_product', 'catalog_price', '1:N', 'product_id', 'one_many'),
    ('catalog_product', 'catalog_stock', '1:N', 'product_id', 'one_many'),
    ('accounts_user', 'orders_cart', '1:N', 'user_id', 'one_many'),
    ('orders_cart', 'orders_cartitem', '1:N', 'cart_id', 'one_many'),
    ('catalog_product', 'orders_cartitem', '1:N', 'product_id', 'one_many'),
    ('accounts_user', 'orders_order', '1:N', 'user_id', 'one_many'),
    ('orders_order', 'orders_orderitem', '1:N', 'order_id', 'one_many'),
    ('catalog_product', 'orders_orderitem', '1:N', 'product_id', 'one_many'),
    ('orders_order', 'orders_orderstatushistory', '1:N', 'order_id', 'one_many'),
    ('accounts_user', 'orders_orderstatushistory', '1:N', 'changed_by_id', 'one_many'),
]

# Стили кардинальности draw.io (crow's foot)
CARDINALITY = {
    'one_one': ('ERone', 'ERone'),
    'one_many': ('ERone', 'ERmany'),
    'many_one': ('ERmany', 'ERone'),
    'many_many': ('ERmany', 'ERmany'),
}


def table_height(table):
    """Полная высота таблицы: заголовок + строки атрибутов."""
    return HEADER_H + len(table['fields']) * ROW_H


def build_layout():
    """Раскладывает таблицы по рядам/колонкам, возвращает {id: (x, y, w, h)}."""
    rows = {}
    for t in TABLES:
        rows.setdefault(t['row'], []).append(t)

    layout = {}
    y = 80
    row_heights = {}
    for r in sorted(rows):
        row_heights[r] = max(table_height(t) for t in rows[r])

    for r in sorted(rows):
        for t in rows[r]:
            x = 80 + t['col'] * (TABLE_W + COL_GAP)
            layout[t['id']] = (x, y, TABLE_W, table_height(t))
        y += row_heights[r] + ROW_GAP

    return layout, y


def esc(value):
    return html.escape(str(value), quote=True)


def table_style(module):
    fill, stroke, head_fill, head_color = MODULE_COLORS[module]
    return (
        'shape=table;startSize={h};container=1;collapsible=0;'
        'childLayout=tableLayout;fixedRows=1;rowLines=1;fontStyle=1;'
        'align=center;resizeLast=1;html=1;fillColor={fill};strokeColor={stroke};'
        'fontColor={fc};swimlaneFillColor={hf};rounded=1;'
    ).format(h=HEADER_H, fill=fill, stroke=stroke, fc=head_color, hf=head_fill)


def row_style():
    return (
        'shape=tableRow;horizontal=0;startSize=0;swimlaneHead=0;swimlaneBody=0;'
        'fillColor=none;collapsible=0;dropTarget=0;points=[[0,0.5],[1,0.5]];'
        'portConstraint=eastwest;fontSize=11;top=0;left=0;right=0;bottom=0;'
    )


def cell_style(extra=''):
    return (
        'shape=partialRectangle;connectable=0;fillColor=none;top=0;left=0;'
        'bottom=0;right=0;fontSize=11;overflow=hidden;spacingLeft=6;' + extra
    )


def render_table(table, layout):
    """Возвращает список mxCell для одной таблицы."""
    x, y, w, h = layout[table['id']]
    tid = table['id']
    cells = []

    cells.append(
        f'<mxCell id="{tid}" value="{esc(tid)}" style="{esc(table_style(table["module"]))}" '
        f'vertex="1" parent="1">'
        f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
    )

    for i, (name, ftype, marker, flags) in enumerate(table['fields']):
        rid = f'{tid}_r{i}'
        cells.append(
            f'<mxCell id="{rid}" value="" style="{esc(row_style())}" '
            f'vertex="1" parent="{tid}">'
            f'<mxGeometry y="{HEADER_H + i * ROW_H}" width="{w}" height="{ROW_H}" '
            f'as="geometry"/></mxCell>'
        )

        marker_text = {'pk': 'PK', 'fk': 'FK', '': ''}[marker]
        marker_color = '#b45309' if marker == 'pk' else '#6d28d9'
        cells.append(
            f'<mxCell id="{rid}_m" value="{marker_text}" '
            f'style="{esc(cell_style(f"fontStyle=1;fontColor={marker_color};"))}" '
            f'vertex="1" parent="{rid}">'
            f'<mxGeometry width="{COL_MARKER}" height="{ROW_H}" as="geometry">'
            f'<mxRectangle width="{COL_MARKER}" height="{ROW_H}" as="alternateBounds"/>'
            f'</mxGeometry></mxCell>'
        )

        cells.append(
            f'<mxCell id="{rid}_n" value="{esc(name)}" '
            f'style="{esc(cell_style("fontStyle=1;"))}" vertex="1" parent="{rid}">'
            f'<mxGeometry x="{COL_MARKER}" width="{COL_NAME}" height="{ROW_H}" as="geometry">'
            f'<mxRectangle width="{COL_NAME}" height="{ROW_H}" as="alternateBounds"/>'
            f'</mxGeometry></mxCell>'
        )

        type_text = ftype if not flags else f'{ftype} · {flags}'
        cells.append(
            f'<mxCell id="{rid}_t" value="{esc(type_text)}" '
            f'style="{esc(cell_style("align=right;spacingRight=6;fontColor=#475569;"))}" '
            f'vertex="1" parent="{rid}">'
            f'<mxGeometry x="{COL_MARKER + COL_NAME}" width="{COL_TYPE}" '
            f'height="{ROW_H}" as="geometry">'
            f'<mxRectangle width="{COL_TYPE}" height="{ROW_H}" as="alternateBounds"/>'
            f'</mxGeometry></mxCell>'
        )

    return cells


def render_edge(index, conn, layout):
    """Создаёт связь между таблицами с подписью кардинальности."""
    src, dst, label, fk, card = conn
    start_arrow, end_arrow = CARDINALITY[card]
    eid = f'edge_{index}'

    # Самосвязь рисуем с выносом вправо
    if src == dst:
        points = (
            f'<Array as="points">'
            f'<mxPoint x="{layout[src][0] + TABLE_W + 40}" y="{layout[src][1] + HEADER_H + 2 * ROW_H}"/>'
            f'<mxPoint x="{layout[src][0] + TABLE_W + 40}" y="{layout[src][1] + HEADER_H + 4 * ROW_H}"/>'
            f'</Array>'
        )
    else:
        points = ''

    return (
        f'<mxCell id="{eid}" value="{esc(label)}&lt;div style=&quot;font-size:9px&quot;&gt;'
        f'{esc(fk)}&lt;/div&gt;" '
        f'style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;jettySize=auto;'
        f'exitX=1;exitY=0.5;exitDx=0;exitDy=0;entryX=0;entryY=0.5;entryDx=0;entryDy=0;'
        f'startArrow={start_arrow};endArrow={end_arrow};startFill=0;endFill=0;'
        f'strokeColor=#64748b;fontSize=10;fontStyle=1;fontColor=#334155;'
        f'labelBackgroundColor=#ffffff;" '
        f'edge="1" parent="1" source="{src}" target="{dst}">'
        f'<mxGeometry relative="1" as="geometry">{points}</mxGeometry></mxCell>'
    )


def render_legend(max_y):
    """Блок легенды под диаграммой."""
    y = max_y + 30
    cells = []
    for module, title in (('accounts', 'accounts — пользователи и справочники'),
                          ('catalog', 'catalog — товары, цены, остатки'),
                          ('orders', 'orders — корзины и заказы')):
        fill, stroke, head_fill, _ = MODULE_COLORS[module]
        cells.append(
            f'<mxCell id="legend_{module}" value="{esc(title)}" '
            f'style="rounded=1;whiteSpace=wrap;html=1;fillColor={fill};'
            f'strokeColor={stroke};fontStyle=1;fontSize=12;" vertex="1" parent="1">'
            f'<mxGeometry x="80" y="{y}" width="260" height="34" as="geometry"/></mxCell>'
        )
        y += 44

    cells.append(
        '<mxCell id="legend_marks" value="PK — первичный ключ &amp;nbsp;|&amp;nbsp; '
        'FK — внешний ключ &amp;nbsp;|&amp;nbsp; UNIQUE — уникальное ограничение &amp;nbsp;|&amp;nbsp; '
        'IDX — индекс &amp;nbsp;|&amp;nbsp; NULL — допускает пустое значение'
        '" style="text;html=1;align=left;verticalAlign=middle;fontSize=11;fontColor=#475569;" '
        'vertex="1" parent="1">'
        f'<mxGeometry x="360" y="{y}" width="900" height="24" as="geometry"/></mxCell>'
    )
    return cells


def main():
    layout, max_y = build_layout()

    body = []
    for table in TABLES:
        body.extend(render_table(table, layout))
    for i, conn in enumerate(EDGES):
        body.append(render_edge(i, conn, layout))
    body.extend(render_legend(max_y))

    page_w = 80 + 4 * (TABLE_W + COL_GAP) + 200
    page_h = max_y + 260

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="app.diagrams.net" agent="generate_drawio.py" version="24.7.7">\n'
        f'  <diagram id="regionshop-db" name="RegionShop — схема БД">\n'
        f'    <mxGraphModel dx="1400" dy="900" grid="1" gridSize="10" guides="1" '
        f'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        f'pageWidth="{page_w}" pageHeight="{page_h}" math="0" shadow="0">\n'
        '      <root>\n'
        '        <mxCell id="0" />\n'
        '        <mxCell id="1" parent="0" />\n'
        '        ' + '\n        '.join(body) + '\n'
        '      </root>\n'
        '    </mxGraphModel>\n'
        '  </diagram>\n'
        '</mxfile>\n'
    )

    with open(OUT_FILE, 'w', encoding='utf-8') as f:
        f.write(xml)

    print(f'Готово: {OUT_FILE}')
    print(f'Таблиц: {len(TABLES)}, связей: {len(EDGES)}')
    print(f'Размер полотна: {page_w}x{page_h}')


if __name__ == '__main__':
    main()
