"""Top internal view + exploded view. Run with case_practical.blend open."""
import bpy
import os
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
scene = bpy.context.scene

for name, color in (("case_bottom", (0.28, 0.30, 0.34, 1)),
                    ("case_top", (0.22, 0.48, 0.72, 1))):
    obj = bpy.data.objects.get(name)
    if obj and not obj.data.materials:
        m = bpy.data.materials.new(name + "_mat")
        m.diffuse_color = color
        obj.data.materials.append(m)

top = bpy.data.objects.get("case_top")
labels = bpy.data.collections.get("LABELS")

cam_data = bpy.data.cameras.new("LayoutCamera")
cam = bpy.data.objects.new("LayoutCamera", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = 'ORTHO'

light_data = bpy.data.lights.new("Key", type='AREA')
light_data.energy = 1200
light_data.shape = 'DISK'
light_data.size = 120
light = bpy.data.objects.new("Key", light_data)
scene.collection.objects.link(light)

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.78, 0.80, 0.84, 1)
bg.inputs[1].default_value = 0.7

try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'


def render(path, x, y):
    scene.render.resolution_x = x
    scene.render.resolution_y = y
    scene.render.filepath = os.path.join(OUT_DIR, path)
    bpy.ops.render.render(write_still=True)
    print("Rendered:", scene.render.filepath)


top.hide_render = True
cam.location = (40, 20, 160)
cam.rotation_euler = (0, 0, 0)
cam_data.ortho_scale = 92
light.location = (40, 60, 120)
light.rotation_euler = (Vector((40, 20, 0)) - light.location).to_track_quat('-Z', 'Y').to_euler()
render("internal_layout.png", 1200, 620)

top.hide_render = False
if labels:
    for o in labels.objects:
        o.hide_render = True

LIFT = 16.0
top.location.z += LIFT
for o in bpy.data.objects:
    if o.name.startswith(("MOCK_OLED", "MOCK_BTN", "MOCK_IR", "MOCK_ANTENNA")):
        o.location.z += LIFT

cam.location = (125, -120, 110)
target = Vector((40, 20, 22))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam_data.ortho_scale = 132
light.location = (60, -70, 150)
light.rotation_euler = (Vector((40, 20, 12)) - light.location).to_track_quat('-Z', 'Y').to_euler()
render("exploded_view.png", 1200, 900)
