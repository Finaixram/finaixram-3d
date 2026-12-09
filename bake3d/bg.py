"""Render a 3D background for each story setting with Quaternius Stylized Nature assets. python bg.py SETTING OUT.png [samples]"""
import bpy, sys, math, random, os
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
setting, out = args[0], args[1]; samples = int(args[2]) if len(args) > 2 else 24; variant = int(args[3]) if len(args) > 3 else 0
SRC = os.environ.get("NATURE_SRC", "nature/ultimate-stylized-nature/sources")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -1.3
R = random.Random(sum(map(ord, setting)) + 101 * variant)
def mat(name, rgb, rough=0.9, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = emit
    return m
PAL = {"leaves": (0.10, 0.40, 0.06), "maple": (0.85, 0.35, 0.08), "birch": (0.55, 0.75, 0.2), "pine": (0.08, 0.35, 0.18),
       "palm": (0.2, 0.6, 0.15), "bark": (0.32, 0.2, 0.12), "birchbark": (0.9, 0.88, 0.82), "grass": (0.12, 0.42, 0.06),
       "flowers": (0.95, 0.45, 0.65), "rock": (0.5, 0.5, 0.52), "trunk": (0.55, 0.42, 0.28)}
_M = {}
def pal_mat(name):
    n = name.lower()
    key = ("birch" if "birch" in n and "leaves" in n else "pine" if "pine" in n and "leaves" in n
           else "palm" if "palm" in n and "leaves" in n else "birchbark" if "birch" in n else "trunk" if "trunk" in n else "bark" if "bark" in n
           else "flowers" if "flower" in n else "grass" if "grass" in n else "rock" if "rock" in n else "leaves")
    if setting == "snow" and key in ("leaves", "pine"): key = "pine"
    if key not in _M: _M[key] = mat(key, PAL[key])
    return _M[key]
def tex_fix(objs):
    for o in objs:
        for slot in getattr(o, "material_slots", []):
            if slot.material: slot.material = pal_mat(slot.material.name)
        continue
        for slot in getattr(o, "material_slots", []):
            m = slot.material
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    p = os.path.join(SRC, "Textures", os.path.basename(n.image.filepath))
                    if os.path.exists(p): n.image.filepath = p; n.image.reload()
_cache = {}
def place(name, x, y, s=1.0, rot=None):
    if name not in _cache:
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=f"{SRC}/FBX/{name}.fbx")
        new = [o for o in bpy.data.objects if o not in before]; tex_fix(new)
        for o in new: o.hide_render = True; o.hide_viewport = True
        _cache[name] = [o for o in new if o.type == "MESH"]
    for src in _cache[name]:
        o = src.copy(); sc.collection.objects.link(o); o.hide_render = False; o.hide_viewport = False
        o.location = (x, y, 0); o.scale = (src.scale[0] * s, src.scale[1] * s, src.scale[2] * s)
        o.rotation_euler = (math.pi / 2, 0, rot if rot is not None else R.uniform(0, 6.28))  # FBX meshes are Y-up: stand them on the ground
G = {"snow": (0.50, 0.56, 0.64), "beach": (0.45, 0.33, 0.15), "night": (0.10, 0.22, 0.12)}.get(setting, (0.13, 0.40, 0.07))
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 60, 0)); bpy.context.object.data.materials.append(mat("ground", G))
for i in range(6):  # rolling hills
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R.uniform(18, 30), location=(R.uniform(-60, 60), R.uniform(70, 110), -12)); o = bpy.context.object
    o.scale = (2.2, 1, 0.8); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(f"hill{i}", tuple(c * R.uniform(0.85, 1.05) for c in (G if setting != "beach" else (0.35, 0.62, 0.3)))))
if setting in ("pond", "beach"):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(4 if setting == "pond" else 0, 9 if setting == "pond" else 30, 0.02)); w = bpy.context.object
    w.scale = (16, 4, 1) if setting == "pond" else (300, 20, 1); w.data.materials.append(mat("water", (0.15, 0.45, 0.75), rough=0.05))
trees = {"farm": ["NormalTree_1", "NormalTree_3", "MapleTree_2"], "jungle": ["PalmTree_1", "PalmTree_3", "NormalTree_2", "Bush_Large"],
         "pond": ["BirchTree_1", "NormalTree_4", "Bush_Flowers"], "beach": ["PalmTree_2", "PalmTree_4", "PalmTree_5"],
         "snow": ["PineTree_1", "PineTree_3", "PineTree_5"], "night": ["NormalTree_2", "PineTree_2", "MapleTree_4"],
         "park": ["BirchTree_2", "MapleTree_1", "MapleTree_3"]}[setting]
for i in range(14):  # back row of trees, leaving the middle lane open for the characters
    x = R.uniform(-40, 40); y = R.uniform(28, 55); place(R.choice(trees), x, y, R.uniform(0.9, 1.4))
for x in (-13, -10.5, 10.5, 13):
    place(R.choice(trees), x + R.uniform(-0.8, 0.8), R.uniform(9, 14), R.uniform(0.9, 1.2))
if setting not in ("snow", "beach"):
    for i in range(70): place(R.choice(["Grass_Small", "Grass_Large", "Flower_1_Clump", "Flower_3_Clump", "Bush_Small_Flowers"]), R.uniform(-14, 14), R.uniform(1, 20), R.uniform(1.2, 2.0))
for i in range(5): place(R.choice(["Rock_1", "Rock_2", "Rock_3"]), R.uniform(-20, 20), R.uniform(6, 22), R.uniform(0.4, 0.9))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35 + 4 * variant; cam.location = (R.uniform(-3, 3) * (variant > 0), -14, 4.2 + 0.6 * variant); cam.rotation_euler = (math.radians(82 - 1.5 * variant), 0, math.radians(R.uniform(-6, 6) * (variant > 0)))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bgn = w.node_tree.nodes["Background"]
sky = {"night": (0.02, 0.03, 0.10), "snow": (0.65, 0.75, 0.9)}.get(setting, (0.45, 0.68, 0.95))
bgn.inputs[1].default_value = 1.0 if setting != "night" else 0.6
if setting == "night": bgn.inputs[0].default_value = (0.05, 0.07, 0.22, 1); bgn.inputs[1].default_value = 3.0
else:
    st = w.node_tree.nodes.new("ShaderNodeTexSky"); st.sky_type = "NISHITA"; st.sun_elevation = math.radians([35, 22, 48][variant % 3]); st.sun_rotation = math.radians([200, 150, 240][variant % 3])
    w.node_tree.links.new(st.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = 0.18
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 1.6 if setting != "night" else 1.2; sun.data.angle = math.radians(6)
sun.data.color = (1, 0.95, 0.85) if setting != "night" else (0.6, 0.7, 1.0)
sun.rotation_euler = (math.radians(55), math.radians(15), math.radians(35))
sc.render.filepath = out; bpy.ops.render.render(write_still=True); os._exit(0)
