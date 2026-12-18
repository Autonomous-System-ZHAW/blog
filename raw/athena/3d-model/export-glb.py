import bpy, sys, math
out = sys.argv[sys.argv.index("--")+1]
args = sys.argv[sys.argv.index("--")+1:]
ratio_big, ratio = float(args[1]), float(args[2])
planar = float(args[3]) if len(args) > 3 else 0.0   # planar dissolve angle in degrees (0 = off)
pos_bits = int(args[4]) if len(args) > 4 else 14
nrm_bits = int(args[5]) if len(args) > 5 else 10
# drop simulation-only objects: collision meshes and the tiny axle helpers
for o in list(bpy.data.objects):
    if o.name.endswith("_collision") or o.name in ("back_axle", "front_axle"):
        bpy.data.objects.remove(o, do_unlink=True)
# fix materials for the web (the .blend itself is not changed):
# the CAD export stored sRGB colour values in Blender's linear Base Color, which washes everything
# out to grey, and every material is fully matte. Convert the colours and give metals/gloss a finish.
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
for m in bpy.data.materials:
    if not m.node_tree: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b or b.inputs['Base Color'].is_linked: continue
    c = b.inputs['Base Color'].default_value
    b.inputs['Base Color'].default_value = (srgb_to_linear(c[0]), srgb_to_linear(c[1]), srgb_to_linear(c[2]), c[3])
    n = m.name.lower()
    if any(k in n for k in ('steel', 'aluminum', 'aluminium', 'shaft', 'bearing', 'spring', 'guid_pin', 'metal')):
        b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = 1.0, 0.35
    elif 'glossy' in n or 'paint' in n or 'carbon' in n:
        b.inputs['Roughness'].default_value = 0.3
    elif 'rubber' in n:
        b.inputs['Roughness'].default_value = 0.85
    else:
        b.inputs['Roughness'].default_value = 0.55
tot = 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    n = len(o.data.polygons)
    r = ratio_big if n > 100000 else ratio
    if planar > 0:
        # merge only faces that lie in one plane: flat CAD faces shrink, the shape stays exact
        d = o.modifiers.new("web_planar", 'DECIMATE'); d.decimate_type = 'DISSOLVE'
        d.angle_limit = math.radians(planar); d.delimit = {'MATERIAL', 'NORMAL'}
    if r < 1.0:
        m = o.modifiers.new("web", 'DECIMATE'); m.ratio = r
    tot += int(n * r)
print("TARGET_POLYS", tot)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_visible=False, export_apply=True,
    export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
    export_draco_position_quantization=pos_bits, export_draco_normal_quantization=nrm_bits,
    export_yup=True, export_cameras=False, export_lights=False, export_animations=False, export_extras=False)
