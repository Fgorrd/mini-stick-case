"""
Practical 2-piece enclosure 80x40x28 mm for ESP32 + CC1101 + OLED + 3 buttons.
Based on the attached draft (80x40 body + 3 mm lid), rebuilt with mounts.

Run: blender -b -P make_case.py
Outputs: case_bottom.stl, case_top.stl, case_practical.blend
Only the two case parts with their mounting features — no mockups or labels.
"""

import bpy
import math
import os

# ------------------------------------------------------------------ CONFIG --
W, H, T = 80.0, 40.0, 28.0
WALL, FLOOR, SPLIT, ROOF = 2.0, 2.0, 25.0, 3.0

# case screws (M2) — по Y сдвинуты вне footprints ESP32
SCR_INSET_X = 5.0
SCR_INSET_Y = 2.0
SCR_HOLE_R = 1.05
SCR_POST_R = 2.5          # не заходит на ESP32 и полку CC1101

# ESP32 52x28, Type-C on the left short edge
ESP_X0, ESP_Y0 = 2.0, 6.0
ESP_W, ESP_H, ESP_T = 52.0, 28.0, 1.6
ESP_Z = 4.0
ESP_DX, ESP_DY = 44.0, 20.0
ESP_HOLE_R = 1.65          # board holes 3 mm -> M3
ESP_POST_R = 3.0

# USB: cut through the left wall, clamp around the receptacle
USB_CX, USB_CY = 3.0, 20.0
USB_CUT_W, USB_CUT_H = 8.0, 12.0
USB_CUT_Z0, USB_CUT_Z1 = 1.0, 10.0

# CC1101 28x15, повёрнут: 15 по X, 28 по Y — справа от ESP32
CC_X0, CC_Y0 = 58.0, 7.0
CC_W, CC_H, CC_T = 15.0, 28.0, 1.6
CC_SHELF_Z = 10.5
CC_POST_R = 2.3
CC_HOLE_R = 1.1           # M2 module holes

# SMA на коротком краю модуля + короткий выход в торце Y=40
SMA_X, SMA_Y, SMA_Z = 65.5, 35.0, 11.5
ANT_Z = 12.0
ANT_HOLE_R = 3.5          # M6x0.5 thread
ANT_CB_R = 5.5            # nut counterbore
ANT_CB_DEPTH = 3.0

# 3 buttons 6x6 in a carrier plate; plungers through the lid
BTN_XS = (10.0, 20.0, 30.0)
BTN_Y = 20.0
BTN_BODY_HOLE = 6.4
BTN_PLUNGER_HOLE = 3.4
BTN_CARRIER_Z = 24.5      # панель делает частью крышки

# IR LED + receiver
IR_XS = (40.0, 48.0)
IR_Y = 10.0
IR_R = 2.7

# OLED 25.6x26.2x3 under the lid
OLED_X, OLED_Y = 65.0, 20.0
OLED_W, OLED_H, OLED_T = 25.6, 26.2, 3.0
OLED_Z = 22.0
OLED_WIN_W, OLED_WIN_H = 24.0, 13.0

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
# --------------------------------------------------------------------------


def reset():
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


def cylinder(name, cx, cy, cz, radius, depth, axis='Z', vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=(cx, cy, cz))
    o = bpy.context.object
    o.name = name
    if axis == 'X':
        o.rotation_euler[1] = math.pi / 2
    elif axis == 'Y':
        o.rotation_euler[0] = math.pi / 2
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


def cut(t, c):
    boolean(t, c, 'DIFFERENCE')


def add(t, c):
    boolean(t, c, 'UNION')


def export(obj, filename):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = os.path.join(OUT_DIR, filename)
    try:
        bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)
    except AttributeError:
        bpy.ops.export_mesh.stl(filepath=path, use_selection=True)
    print("Exported:", path)


def corners():
    return ((SCR_INSET_X, SCR_INSET_Y), (W - SCR_INSET_X, SCR_INSET_Y),
            (SCR_INSET_X, H - SCR_INSET_Y), (W - SCR_INSET_X, H - SCR_INSET_Y))


def esp_holes():
    cx = ESP_X0 + ESP_W / 2
    cy = ESP_Y0 + ESP_H / 2
    return ((cx - ESP_DX / 2, cy - ESP_DY / 2),
            (cx + ESP_DX / 2, cy - ESP_DY / 2),
            (cx - ESP_DX / 2, cy + ESP_DY / 2),
            (cx + ESP_DX / 2, cy + ESP_DY / 2))


def cc_holes():
    return ((CC_X0 + 2.5, CC_Y0 + 2.5),
            (CC_X0 + CC_W - 2.5, CC_Y0 + 2.5),
            (CC_X0 + 2.5, CC_Y0 + CC_H - 2.5),
            (CC_X0 + CC_W - 2.5, CC_Y0 + CC_H - 2.5))


# ------------------------------------------------------------------- BUILD --
reset()
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 0.001
sc.unit_settings.length_unit = 'MILLIMETERS'

# ============================= BOTTOM (Z 0..25) ============================
bottom = cube("case_bottom", W / 2, H / 2, SPLIT / 2, W, H, SPLIT)
cut(bottom, cube("cavity", W / 2, H / 2, (FLOOR + SPLIT + 1) / 2,
                 W - 2 * WALL, H - 2 * WALL, SPLIT - FLOOR + 2))

# corner bosses + M2 holes
for x, y in corners():
    add(bottom, cylinder("corner_boss", x, y, (FLOOR + SPLIT) / 2,
                         SCR_POST_R, SPLIT - FLOOR))
    cut(bottom, cylinder("corner_hole", x, y, SPLIT / 2,
                         SCR_HOLE_R, SPLIT + 2))

# ESP32 posts + M3 holes
for x, y in esp_holes():
    add(bottom, cylinder("esp_post", x, y, (FLOOR - 1 + ESP_Z) / 2,
                         ESP_POST_R, ESP_Z - FLOOR + 1))   # заходит в дно на 1 мм
    cut(bottom, cylinder("esp_hole", x, y, ESP_Z / 2,
                         ESP_HOLE_R, ESP_Z + 3))

# USB clamp stays inside the wall — must not overlap the ESP32 footprint
for side in (-1, 1):
    y = USB_CY + side * (USB_CUT_H / 2 + 0.75)
    add(bottom, cube("usb_cheek", 0.5, y, 5.5, 3.0, 1.5, 7.0))
add(bottom, cube("usb_bridge", 0.5, USB_CY, 10.5, 3.0, 15.0, 1.0))
cut(bottom, cube("usb_open", USB_CX, USB_CY,
                 (USB_CUT_Z0 + USB_CUT_Z1) / 2,
                 USB_CUT_W, USB_CUT_H, USB_CUT_Z1 - USB_CUT_Z0))

# CC1101 shelf beside the ESP32 — legs never cross the ESP32 board
add(bottom, cube("cc_shelf", CC_X0 + CC_W / 2, CC_Y0 + CC_H / 2,
                 CC_SHELF_Z - 0.25, CC_W + 2, CC_H + 2, 0.5))
for x, y in cc_holes():
    add(bottom, cube("cc_leg", x, y, (FLOOR + CC_SHELF_Z) / 2,
                     3.0, 3.0, CC_SHELF_Z - FLOOR))
    add(bottom, cylinder("cc_post", x, y, CC_SHELF_Z + 1.0,
                         CC_POST_R, 2.0))
    cut(bottom, cylinder("cc_hole", x, y, CC_SHELF_Z + 1.0,
                         CC_HOLE_R, 5.0))

# clamp on the SMA connector (short edge of the module)
add(bottom, cube("sma_clamp_top", SMA_X, SMA_Y + 1.0, 13.5, 12.0, 4.0, 1.0))
add(bottom, cube("sma_clamp_dn", SMA_X, SMA_Y + 1.0, 9.25, 12.0, 4.0, 1.0))

# short pigtail channel + SMA bulkhead in the Y=40 wall
add(bottom, cube("pigtail_floor", SMA_X, 37.5, 11.25, 11.0, 7.0, 1.0))
add(bottom, cube("pigtail_lip_l", SMA_X - 4.5, 37.5, 13.0, 1.0, 7.0, 4.0))
add(bottom, cube("pigtail_lip_r", SMA_X + 4.5, 37.5, 13.0, 1.0, 7.0, 4.0))
add(bottom, cylinder("ant_boss", SMA_X, 40.0, ANT_Z, 5.0, 6.0, axis='Y'))
cut(bottom, cylinder("ant_hole", SMA_X, 40.0, ANT_Z,
                     ANT_HOLE_R, 12.0, axis='Y'))
cut(bottom, cylinder("ant_counterbore", SMA_X, 42.0, ANT_Z,
                     ANT_CB_R, ANT_CB_DEPTH, axis='Y'))

# OLED rails are tied into the front/back walls, not left floating
for x in (55.5, 76.0):
    add(bottom, cube("oled_rail", x, OLED_Y, OLED_Z - 0.5, 1.5, 38.0, 1.0))

# ================================ LID (25..28) =============================
lid = cube("case_top", W / 2, H / 2, (SPLIT + T) / 2, W, H, T - SPLIT)

# button carrier and IR tubes belong to the lid, so the ESP32 can be lowered in
add(lid, cube("btn_carrier", 26.0, BTN_Y, BTN_CARRIER_Z, 44.0, 18.0, 1.0))
for x in BTN_XS:
    cut(lid, cube("btn_body_hole", x, BTN_Y, BTN_CARRIER_Z,
                  BTN_BODY_HOLE, BTN_BODY_HOLE, 3.0))
for x in IR_XS:
    add(lid, cylinder("ir_tube", x, IR_Y, 23.5, IR_R + 0.6, 3.0))
# OLED retaining clips hang from the lid (overlap it by 1 mm)
for x in (55.0, 76.5):
    for y in (OLED_Y - OLED_H / 2 + 1.0, OLED_Y + OLED_H / 2 - 1.0):
        add(lid, cube("oled_clip", x, y, 25.0, 2.0, 2.0, 2.0))

# all lid cuts go fully through the 3 mm plate (and through carrier/tubes)
CZ = (SPLIT + T) / 2
CD = T + 6
cut(lid, cube("oled_window", OLED_X, OLED_Y, CZ,
              OLED_WIN_W, OLED_WIN_H, CD))
for x in BTN_XS:
    cut(lid, cube("btn_plunger_hole", x, BTN_Y, CZ,
                  BTN_PLUNGER_HOLE, BTN_PLUNGER_HOLE, CD))
for x in IR_XS:
    cut(lid, cylinder("ir_clear", x, IR_Y, CZ, IR_R, CD))
for x, y in corners():
    cut(lid, cylinder("screw_clear", x, y, CZ,
                      SCR_HOLE_R + 0.2, CD))

export(bottom, "case_bottom.stl")
export(lid, "case_top.stl")

for m in list(bpy.data.materials):
    if m.users == 0:
        bpy.data.materials.remove(m)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT_DIR, "case_practical.blend"))
print("Done.")
