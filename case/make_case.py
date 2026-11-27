"""
Parametric 2-piece enclosure + internal mounting for Mini Stick ESP32.
Run:  blender -b -P make_case.py
Output: case_bottom.stl, case_top.stl, mini_stick_case.blend

All dimensions are in millimetres. Components are shown as MOCKUP objects in
the .blend (they are NOT exported to STL).
"""

import bpy
import os

# ---------------------------------------------------------------- CONFIG --
W, H, T = 58.0, 95.0, 24.0
WALL, FLOOR, ROOF, SPLIT = 2.0, 2.0, 2.0, 12.0

# OLED 0.96" SSD1306 128x64 (твой модуль 25.6x26.2x3 мм)
OLED_X, OLED_Y = 29.0, 72.0
OLED_WIN_W, OLED_WIN_H = 24.0, 13.0
OLED_W, OLED_H, OLED_T = 25.6, 26.2, 3.0
OLED_Z = 19.0          # низ платы OLED лежит на рёбрах крышки

# Кнопки ровно 6x6 мм (твои)
BTN_XS = (12.0, 29.0, 46.0)
BTN_Y = 48.0
BTN_HOLE = 6.4         # 6.0 мм + 0.4 мм зазор
BTN_BODY_Z = 17.5      # корпус кнопки 6x6x3: Z=16..19

# ИК-LED / приёмник и выход антенны
IR_XS = (22.0, 36.0)
IR_Y = 89.0
IR_R = 2.7             # под 5-мм компонент
ANT_X, ANT_Y = 50.0, 87.0
ANT_R = 3.5            # Ø7 мм под резьбу SMA (M6x0.5)
SMA_CB_R = 5.5         #counterbore под гайку SMA
SMA_CB_DEPTH = 3.0

# Type-C: гнездо выступает на 2 мм за край платы
USB_W, USB_D = 12.0, 9.0
USB_CLAMP_T = 1.5        # щёки фиксатора
USB_CLAMP_Z = 9.0        # верхняя перемычка фиксатора

# Угловые крепления корпуса M2 (не платёжные)
SCREW_INSET = 5.0
SCREW_HOLE_R = 1.05
POST_R = 2.2

# ESP32-WROOM-32 devkit с Type-C (твоя плата 52x28 мм)
ESP_W, ESP_H = 52.0, 28.0
ESP_BOARD_T = 1.6
ESP_Y0 = 3.0           # край платы заходит в вырез USB
ESP_HOLE_DX = 42.0     # межцентровое расстояние опор (уточни по своей плате)
ESP_HOLE_DY = 18.0
ESP_HOLE_R = 1.65      # отверстия платы Ø3 мм -> M3
ESP_POST_R = 3.0       # стойка Ø6 мм под M3
ESP_Z = 5.0            # плата лежит на стойках

# CC1101 breakout (твой модуль 28x15 мм, длинной стороной вдоль X)
CC_X, CC_Y = 3.0, 39.0
CC_W, CC_H = 28.0, 15.0
CC_SHELF_Z = 8.0       # полка внизу, плата над ней
CC_BOARD_T = 1.6

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
# --------------------------------------------------------------------------


def reset_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for c in list(bpy.data.collections):
        if c.name != "Collection":
            bpy.data.collections.remove(c)


def cube(name, cx, cy, cz, sx, sy, sz):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    o = bpy.context.object
    o.name = name
    o.dimensions = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def cylinder(name, cx, cy, cz, radius, depth, vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=(cx, cy, cz)
    )
    o = bpy.context.object
    o.name = name
    return o


def boolean(target, cutter, op):
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    cutter.select_set(False)
    m = target.modifiers.new(name="bool", type='BOOLEAN')
    m.operation = op
    m.solver = 'EXACT'
    m.object = cutter
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def subtract(t, c):
    boolean(t, c, 'DIFFERENCE')


def union(t, c):
    boolean(t, c, 'UNION')


def material(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = color
    return m


def move_to_collection(obj, coll):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)


def export_stl(obj, filename):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(OUT_DIR, filename)
    try:
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)
    except AttributeError:
        bpy.ops.export_mesh.stl(filepath=path, use_selection=True)
    print("Exported:", path)


def corner_screws():
    return ((SCREW_INSET, SCREW_INSET), (W - SCREW_INSET, SCREW_INSET),
            (SCREW_INSET, H - SCREW_INSET), (W - SCREW_INSET, H - SCREW_INSET))


def esp_posts():
    x0 = (W - ESP_HOLE_DX) / 2.0
    x1 = x0 + ESP_HOLE_DX
    y0 = ESP_Y0 + (ESP_H - ESP_HOLE_DY) / 2.0
    y1 = y0 + ESP_HOLE_DY
    return ((x0, y0), (x1, y0), (x0, y1), (x1, y1))


# ------------------------------------------------------------------ BUILD --
reset_scene()
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = 'MILLIMETERS'

# ============================ НИЖНЯЯ ЧАСТЬ ================================
bottom = cube("case_bottom", W / 2, H / 2, SPLIT / 2, W, H, SPLIT)

subtract(bottom, cube("cavity", W / 2, H / 2, (FLOOR + SPLIT + 1) / 2,
                      W - 2 * WALL, H - 2 * WALL, SPLIT - FLOOR + 2))
# Фиксатор гнезда Type-C: две щёки + верхняя перемычка
for side in (-1, 1):
    cx = W / 2 + side * (USB_W / 2 + USB_CLAMP_T / 2)
    union(bottom, cube("usb_clamp_side", cx, 2.5, (FLOOR + USB_CLAMP_Z) / 2,
                       USB_CLAMP_T, 5.0, USB_CLAMP_Z - FLOOR))
union(bottom, cube("usb_clamp_bridge", W / 2, 2.5, USB_CLAMP_Z - 0.5,
                   USB_W + 2 * USB_CLAMP_T, 5.0, 1.0))
subtract(bottom, cube("usb", W / 2, 0, SPLIT / 2, USB_W, USB_D, SPLIT + 2))

# Угловые стойки M2
for x, y in corner_screws():
    union(bottom, cylinder("corner_post", x, y, FLOOR + (SPLIT - FLOOR) / 2,
                           POST_R, SPLIT - FLOOR))
    subtract(bottom, cylinder("corner_hole", x, y, SPLIT / 2,
                              SCREW_HOLE_R, SPLIT + 2))

# Стойки под ESP32 (высота до нижней плоскости платы = ESP_Z)
for x, y in esp_posts():
    union(bottom, cylinder("esp_post", x, y, (FLOOR + ESP_Z) / 2,
                           ESP_POST_R, ESP_Z - FLOOR))
    subtract(bottom, cylinder("esp_hole", x, y, ESP_Z / 2,
                              ESP_HOLE_R, ESP_Z + 3))

# Полка + направляющие + ножки под CC1101 (слева, Z=8)
shelf_cz = CC_SHELF_Z + 0.4
union(bottom, cube("cc_shelf", CC_X + CC_W / 2, CC_Y + CC_H / 2,
                   shelf_cz, CC_W + 2, CC_H + 2, 0.8))
union(bottom, cube("cc_rail_L", CC_X - 0.5, CC_Y + CC_H / 2,
                   CC_SHELF_Z + 2.15, 1.0, CC_H + 2, 2.7))
union(bottom, cube("cc_rail_R", CC_X + CC_W + 0.5, CC_Y + CC_H / 2,
                   CC_SHELF_Z + 2.15, 1.0, CC_H + 2, 2.7))
for ly in (CC_Y + 1.5, CC_Y + CC_H - 1.5):
    union(bottom, cube("cc_leg", CC_X + CC_W - 1.0, ly,
                       (FLOOR + CC_SHELF_Z) / 2, 2.0, 3.0, CC_SHELF_Z - FLOOR))

# Фиксатор SMA-разъёма на коротком краю модуля CC1101
SMA_Y = CC_Y + CC_H / 2
SMA_CX = CC_X + CC_W + 2.0
union(bottom, cube("sma_clamp_up", SMA_CX, SMA_Y, 11.4,
                   5.0, 11.0, 1.0))
union(bottom, cube("sma_clamp_dn", SMA_CX, SMA_Y, 8.5,
                   5.0, 11.0, 1.0))
union(bottom, cube("sma_clamp_back", SMA_CX + 2.0, SMA_Y, 10.0,
                   1.0, 11.0, 3.5))

# Канал для пигтейла вдоль правой стенки к выходу антенны
CH_Y0, CH_Y1 = SMA_Y, ANT_Y
union(bottom, cube("pigtail_floor", 55.0, (CH_Y0 + CH_Y1) / 2, 6.0,
                   2.0, CH_Y1 - CH_Y0 + 6.0, 1.0))
union(bottom, cube("pigtail_lip", 54.0, (CH_Y0 + CH_Y1) / 2, 8.0,
                   1.0, CH_Y1 - CH_Y0 + 6.0, 4.0))
union(bottom, cylinder("ant_guide", ANT_X, ANT_Y, 11.0, ANT_R + 1.0, 2.0))
subtract(bottom, cylinder("ant_guide_hole", ANT_X, ANT_Y, 11.0,
                          ANT_R, 4.0))

# ============================== ВЕРХНЯЯ ЧАСТЬ =============================
top = cube("case_top", W / 2, H / 2, (SPLIT + T) / 2, W, H, T - SPLIT)
subtract(top, cube("cavity_top", W / 2, H / 2, (SPLIT + T - ROOF) / 2,
                   W - 2 * WALL, H - 2 * WALL, T - ROOF - SPLIT + 0.2))
subtract(top, cube("usb_top", W / 2, 0, (SPLIT + T) / 2,
                   USB_W, USB_D, T - SPLIT + 2))

# Панель под кнопки 6x6 (доходит до боковых стенок)
union(top, cube("btn_carrier", W / 2, BTN_Y, 19.5, W - 2 * WALL, 12, 1.0))

# Два рёбра-полки под OLED 25.6x26.2 (дают опору ~1.6 мм по краям)
union(top, cube("oled_rib_front", W / 2, OLED_Y - OLED_H / 2 + 1.6,
                OLED_Z - 0.5, W - 2 * WALL, 3.2, 1.0))
union(top, cube("oled_rib_back", W / 2, OLED_Y + OLED_H / 2 - 1.6,
                OLED_Z - 0.5, W - 2 * WALL, 3.2, 1.0))

# Тубусы под ИК-компоненты и антенну (связывают отверстия с внутренним объёмом)
for x in IR_XS:
    union(top, cylinder("ir_tube", x, IR_Y, 20.0, IR_R + 0.6, 4.0))
union(top, cylinder("ant_tube", ANT_X, ANT_Y, 20.0, ANT_R + 1.5, 4.0))

# ---- Вырезы ----
subtract(top, cube("oled_window", OLED_X, OLED_Y, T + 1,
                   OLED_WIN_W, OLED_WIN_H, ROOF + 4))
for x in BTN_XS:                      # сквозь панель и крышку
    subtract(top, cube("btn_cut", x, BTN_Y, 24.0, BTN_HOLE, BTN_HOLE, 12.0))
for x in IR_XS:
    subtract(top, cylinder("ir_cut", x, IR_Y, 22.0, IR_R, 6.0))
subtract(top, cylinder("ant_cut", ANT_X, ANT_Y, 22.0, ANT_R, 6.0))
subtract(top, cylinder("ant_cb", ANT_X, ANT_Y, T - SMA_CB_DEPTH / 2,
                       SMA_CB_R, SMA_CB_DEPTH + 0.2))
for x, y in corner_screws():
    subtract(top, cylinder("screw_clear", x, y, T + 1,
                           SCREW_HOLE_R + 0.2, ROOF + 4))

# --------------------------------------------------------------- ЭКСПОРТ --
export_stl(bottom, "case_bottom.stl")
export_stl(top, "case_top.stl")

# ================ МОКУПЫ КОМПОНЕНТОВ (только в .blend) ====================
mock = bpy.data.collections.new("COMPONENTS (mockup, not in STL)")
sc.collection.children.link(mock)

m_esp = material("MOCK_ESP32", (0.15, 0.55, 0.30, 1))
m_cc = material("MOCK_CC1101", (0.78, 0.45, 0.10, 1))
m_oled = material("MOCK_OLED", (0.10, 0.10, 0.14, 1))
m_btn = material("MOCK_BUTTON", (0.88, 0.88, 0.90, 1))
m_ir = material("MOCK_IR", (0.60, 0.10, 0.10, 1))

esp = cube("MOCK_ESP32_WROOM32", W / 2, ESP_Y0 + ESP_H / 2,
           ESP_Z + ESP_BOARD_T / 2, ESP_W, ESP_H, ESP_BOARD_T)
esp.data.materials.append(m_esp)
move_to_collection(esp, mock)

cc = cube("MOCK_CC1101", CC_X + CC_W / 2, CC_Y + CC_H / 2,
          CC_SHELF_Z + 0.8 + CC_BOARD_T / 2, CC_W, CC_H, CC_BOARD_T)
cc.data.materials.append(m_cc)
move_to_collection(cc, mock)

oled = cube("MOCK_OLED_128x64", OLED_X, OLED_Y,
            OLED_Z + OLED_T / 2, OLED_W, OLED_H, OLED_T)
oled.data.materials.append(m_oled)
move_to_collection(oled, mock)

for x in BTN_XS:
    b = cube("MOCK_BTN_6x6", x, BTN_Y, BTN_BODY_Z, 6.0, 6.0, 3.0)
    b.data.materials.append(m_btn)
    move_to_collection(b, mock)
    p = cube("MOCK_BTN_PLUNGER", x, BTN_Y, 22.5, 3.0, 3.0, 5.0)
    p.data.materials.append(m_btn)
    move_to_collection(p, mock)

for x in IR_XS:
    ir = cylinder("MOCK_IR_5mm", x, IR_Y, 20.5, 2.5, 6.0)
    ir.data.materials.append(m_ir)
    move_to_collection(ir, mock)

sma_mod = cylinder("MOCK_SMA_ON_MODULE", SMA_CX, SMA_Y, CC_SHELF_Z + 2.8,
                   4.2, 4.0)
sma_mod.rotation_euler[1] = 1.5707963267948966
sma_mod.data.materials.append(m_ir)
move_to_collection(sma_mod, mock)

sma = cylinder("MOCK_SMA_CONNECTOR", ANT_X, ANT_Y, 23.0, 4.8, 6.0)
sma.data.materials.append(m_ir)
move_to_collection(sma, mock)

pigtail = cube("MOCK_PIGTAIL", 54.6, (SMA_Y + ANT_Y) / 2, 6.5,
               1.2, ANT_Y - SMA_Y + 8.0, 1.2)
pigtail.data.materials.append(m_ir)
move_to_collection(pigtail, mock)

# Подписи (только в .blend, удобно при открытии)
labels = bpy.data.collections.new("LABELS")
sc.collection.children.link(labels)
for text, x, y, z in (
    ("ESP32 WROOM-32", 29, 18, 8),
    ("CC1101 28x15", 17, 46.5, 12),
    ("OLED 128x64", 29, 72, 23),
    ("6x6", 12, 48, 26),
    ("6x6", 29, 48, 26),
    ("6x6", 46, 48, 26),
    ("IR", 22, 89, 25),
    ("IR", 36, 89, 25),
    ("ANT", 50, 87, 25),
):
    cu = bpy.data.curves.new(text, type='FONT')
    cu.body = text
    cu.size = 2.6
    cu.align_x = 'CENTER'
    o = bpy.data.objects.new("label_" + text.replace(" ", "_"), cu)
    o.location = (x, y, z)
    labels.objects.link(o)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "mini_stick_case.blend"))
print("Done. Mockups:", mock.name)
