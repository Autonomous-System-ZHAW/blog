# Photoreal 360-degree turntable of the CAD model with Cycles.
# blender -b --factory-startup --disable-autoexec athena.blend --python turntable.py -- OUTDIR HDR FRAMES SAMPLES WIDTH HEIGHT [ONLY_FRAME]
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index("--")+1:]
outdir, hdr, frames, samples, W, H = a[0], a[1], int(a[2]), int(a[3]), int(a[4]), int(a[5])
only = int(a[6]) if len(a) > 6 else None
sc = bpy.context.scene

# 1. drop simulation-only objects
for o in list(bpy.data.objects):
    if o.name.endswith("_collision") or o.name in ("back_axle", "front_axle") or o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)

# 2. materials: the CAD export stored sRGB values in the linear Base Color; give surfaces a finish
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
for m in bpy.data.materials:
    if not m.node_tree: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b or b.inputs['Base Color'].is_linked: continue
    c = b.inputs['Base Color'].default_value
    b.inputs['Base Color'].default_value = (lin(c[0]), lin(c[1]), lin(c[2]), c[3])
    n = m.name.lower()
    if any(k in n for k in ('steel', 'aluminum', 'aluminium', 'shaft', 'bearing', 'spring', 'guid_pin', 'metal')):
        b.inputs['Metallic'].default_value, b.inputs['Roughness'].default_value = 1.0, 0.32
    elif 'glossy' in n or 'paint' in n:
        b.inputs['Roughness'].default_value = 0.25
    elif 'carbon' in n:
        b.inputs['Roughness'].default_value = 0.3
    elif 'rubber' in n:
        b.inputs['Roughness'].default_value = 0.8
    elif 'epx' in n or 'abs' in n or 'acetal' in n:
        b.inputs['Roughness'].default_value = 0.6     # 3D-printed / moulded plastic
    else:
        b.inputs['Roughness'].default_value = 0.45

# 3. pivot: everything top-level under one empty at the model centre, on the floor
meshes = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ mathutils.Vector(c) for o in meshes for c in o.bound_box]
lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
ctr = (lo + hi) / 2; size = (hi - lo)
print("BBOX lo", tuple(round(v,3) for v in lo), "hi", tuple(round(v,3) for v in hi), "n", len(meshes))
for o in meshes:
    ps = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
    if max(abs(p[i]-ctr[i]) for p in ps for i in range(3)) > 0.3: print("FAR", o.name)
pivot = bpy.data.objects.new("turntable", None); sc.collection.objects.link(pivot)
pivot.location = (ctr.x, ctr.y, lo.z)
bpy.context.view_layer.update()   # pivot matrix must be current before parenting
for o in list(sc.objects):
    if o.parent is None and o is not pivot:
        mw = o.matrix_world.copy(); o.parent = pivot; o.matrix_world = mw

# 4. floor as shadow catcher (transparent film: the page supplies the backdrop)
bpy.ops.mesh.primitive_plane_add(size=max(size) * 12, location=(ctr.x, ctr.y, lo.z))
floor = bpy.context.active_object; floor.is_shadow_catcher = True

# 5. light: studio HDRI plus a large soft key light
w = bpy.data.worlds.new("studio"); sc.world = w; w.use_nodes = True
nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(hdr)
bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 1.0
nt.links.new(env.outputs['Color'], bg.inputs['Color'])
key = bpy.data.objects.new("key", bpy.data.lights.new("key", 'AREA')); sc.collection.objects.link(key)
key.data.shape = 'RECTANGLE'; key.data.size = max(size) * 3; key.data.size_y = max(size) * 2; key.data.energy = 40
key.location = ctr + mathutils.Vector((-max(size) * 1.5, -max(size) * 1.8, max(size) * 2.2))
key.rotation_euler = (ctr - key.location).to_track_quat('-Z', 'Y').to_euler()

# 6. camera: three-quarter view from slightly above
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 85
d = max(size) * 3.5; el = math.radians(24)
cam.location = ctr + mathutils.Vector((0, -d * math.cos(el), d * math.sin(el)))
cam.rotation_euler = (ctr + mathutils.Vector((0, 0, -size.z * 0.1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = False

# 7. render settings
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'; prefs.refresh_devices()
for dv in prefs.devices: dv.use = dv.type == 'OPTIX'
sc.cycles.device = 'GPU'
sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX'
sc.cycles.use_adaptive_sampling = True
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'

import time
rng = [only] if only is not None else range(frames)
for i in rng:
    pivot.rotation_euler = (0, 0, math.radians(-35 + 360 * i / frames))
    sc.render.filepath = f"{outdir}/f{i:03d}.png"
    t = time.time(); bpy.ops.render.render(write_still=True); print(f"FRAME {i} {time.time()-t:.1f}s")
