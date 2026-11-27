"""Render a quick isometric preview of the generated case.

Usage:
  blender -b mini_stick_case.blend -P render_preview.py
"""

import bpy
import os
from mathutils import Vector

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

scene = bpy.context.scene

# Materials
for name, color in (("case_bottom", (0.25, 0.27, 0.30, 1)),
                    ("case_top", (0.20, 0.45, 0.70, 1))):
    obj = bpy.data.objects.get(name)
    if not obj:
        continue
    mat = bpy.data.materials.new(name + "_mat")
    mat.diffuse_color = color
    obj.data.materials.clear()
    obj.data.materials.append(mat)

# Camera
cam_data = bpy.data.cameras.new("PreviewCamera")
cam = bpy.data.objects.new("PreviewCamera", cam_data)
scene.collection.objects.link(cam)
cam.location = (150, -170, 130)
target = Vector((29, 47, 12))
direction = target - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
cam_data.type = 'ORTHO'
cam_data.ortho_scale = 150
scene.camera = cam

# Lighting
light_data = bpy.data.lights.new("Key", type='AREA')
light_data.energy = 900
light_data.shape = 'DISK'
light_data.size = 120
light = bpy.data.objects.new("Key", light_data)
scene.collection.objects.link(light)
light.location = (60, -80, 150)
light.rotation_euler = (Vector((29, 47, 10)) - light.location).to_track_quat('-Z', 'Y').to_euler()

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs[0].default_value = (0.75, 0.78, 0.82, 1)
world.node_tree.nodes.get("Background").inputs[1].default_value = 0.6

# Render settings
try:
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
except TypeError:
    scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1100
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUT_DIR, "case_preview.png")

bpy.ops.render.render(write_still=True)
print("Preview:", scene.render.filepath)
