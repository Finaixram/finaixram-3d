"""Render a 3D background for each story setting with Quaternius Stylized Nature assets. python bg.py SETTING OUT.png [samples]"""
import bpy, sys, math, random, os
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
setting, out = args[0], args[1]; samples = int(args[2]) if len(args) > 2 else 24; variant = int(args[3]) if len(args) > 3 else 0
SRC = os.environ.get("NATURE_SRC", "nature/ultimate-stylized-nature/sources")
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080  # sharper when the story camera zooms in
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = {"snow": -1.4, "night": 0.5, "beach": -0.8}.get(setting, -0.7)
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
G = {"snow": (0.62, 0.68, 0.78), "beach": (0.55, 0.40, 0.20), "night": (0.08, 0.17, 0.10)}.get(setting, (0.16, 0.34, 0.07))
def ground_mat(rgb):
    m = mat("ground", rgb); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    co = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 6
    nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0
    ramp = nt.nodes.new("ShaderNodeValToRGB"); e = ramp.color_ramp.elements
    e[0].color = (*(c * 0.62 for c in rgb), 1); e[1].color = (*(min(1, c * 1.18) for c in rgb), 1)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 0.25
    nt.links.new(co.outputs["Object"], nz.inputs["Vector"]); nt.links.new(co.outputs["Object"], nz2.inputs["Vector"])
    nt.links.new(nz.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], mix.inputs[6]); nt.links.new(nz2.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(nz2.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 60, 0)); bpy.context.object.data.materials.append(ground_mat(G))
for i in range(6):  # rolling hills
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R.uniform(18, 30), location=(R.uniform(-60, 60), R.uniform(70, 110), -12)); o = bpy.context.object
    o.scale = (2.2, 1, 0.8); bpy.ops.object.shade_smooth()
    o.data.materials.append(mat(f"hill{i}", tuple(c * R.uniform(0.85, 1.05) for c in (G if setting != "beach" else (0.35, 0.62, 0.3)))))
def blob(x, y, sx, sy, z, m, jit=0.18):
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1, fill_type="NGON", location=(x, y, z)); o = bpy.context.object
    for v in o.data.vertices: f = 1 + R.uniform(-jit, jit); v.co.x *= f; v.co.y *= f
    o.scale = (sx, sy, 1); o.data.materials.append(m); return o
if setting == "pond":
    blob(5, 10, 13.5, 4.6, 0.015, mat("shore", (0.42, 0.33, 0.2)))
    blob(5, 10, 12, 3.8, 0.03, mat("water", (0.05, 0.22, 0.32), rough=0.04))
if setting == "beach":
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 34, 0.02)); w = bpy.context.object
    w.scale = (300, 20, 1); w.data.materials.append(mat("water", (0.04, 0.3, 0.42), rough=0.04))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 24.2, 0.025)); f = bpy.context.object  # surf line
    f.scale = (300, 0.5, 1); f.data.materials.append(mat("foam", (0.85, 0.9, 0.92)))
trees = {"farm": ["NormalTree_1", "NormalTree_3", "MapleTree_2"], "jungle": ["PalmTree_1", "PalmTree_3", "NormalTree_2", "Bush_Large"],
         "pond": ["BirchTree_1", "NormalTree_4", "Bush_Flowers"], "beach": ["PalmTree_2", "PalmTree_4", "PalmTree_5"],
         "snow": ["PineTree_1", "PineTree_3", "PineTree_5"], "night": ["NormalTree_2", "PineTree_2", "MapleTree_4"],
         "park": ["BirchTree_2", "MapleTree_1", "MapleTree_3"]}[setting]
for i in range(14):  # back row of trees, leaving the middle lane open for the characters
    x = R.uniform(-40, 40); y = R.uniform(28, 55); place(R.choice(trees), x, y, R.uniform(0.9, 1.4))
for i in range(30):  # far tree line, softened by the mist
    place(R.choice(trees), R.uniform(-70, 70), R.uniform(60, 90), R.uniform(1.2, 1.8))
for x in (-13, -10.5, 10.5, 13):
    place(R.choice(trees), x + R.uniform(-0.8, 0.8), R.uniform(9, 14), R.uniform(0.9, 1.2))
if setting not in ("snow", "beach"):
    for i in range(120): place(R.choice(["Grass_Small", "Grass_Large", "Flower_1_Clump", "Flower_3_Clump", "Bush_Small_Flowers"]), R.uniform(-14, 14), R.uniform(1, 20), R.uniform(1.2, 2.0))
for i in range(5): place(R.choice(["Rock_1", "Rock_2", "Rock_3"]), R.uniform(-20, 20), R.uniform(6, 22), R.uniform(0.4, 0.9))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35 + 4 * variant; cam.location = (R.uniform(-3, 3) * (variant > 0), -14, 2.8 + 0.5 * variant); cam.rotation_euler = (math.radians(86 - 1.5 * variant), 0, math.radians(R.uniform(-6, 6) * (variant > 0)))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bgn = w.node_tree.nodes["Background"]
sky = {"night": (0.02, 0.03, 0.10), "snow": (0.65, 0.75, 0.9)}.get(setting, (0.45, 0.68, 0.95))
bgn.inputs[1].default_value = 1.0 if setting != "night" else 0.6
if setting == "night": bgn.inputs[0].default_value = (0.05, 0.07, 0.22, 1); bgn.inputs[1].default_value = 3.0
else:
    st = w.node_tree.nodes.new("ShaderNodeTexSky"); st.sky_type = "NISHITA"; st.sun_elevation = math.radians([35, 22, 48][variant % 3]); st.sun_rotation = math.radians([200, 150, 240][variant % 3])
    w.node_tree.links.new(st.outputs[0], bgn.inputs[0]); bgn.inputs[1].default_value = 0.55
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 1.6 if setting != "night" else 1.2; sun.data.angle = math.radians(6)
sun.data.color = (1, 0.95, 0.85) if setting != "night" else (0.6, 0.7, 1.0)
sun.rotation_euler = (math.radians(55), math.radians(15), math.radians(35))
sc.view_layers[0].use_pass_mist = True; w.mist_settings.start = 18; w.mist_settings.depth = 90; w.mist_settings.falloff = "QUADRATIC"
sc.use_nodes = True; nt = sc.node_tree; rl = nt.nodes["Render Layers"]; comp = nt.nodes["Composite"]
mx = nt.nodes.new("CompositorNodeMixRGB"); mx.inputs[2].default_value = {"night": (0.06, 0.08, 0.2, 1), "snow": (0.75, 0.84, 0.97, 1)}.get(setting, (0.62, 0.78, 0.96, 1))
mul = nt.nodes.new("CompositorNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.16
nt.links.new(rl.outputs["Mist"], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs[0])
hs = nt.nodes.new("CompositorNodeHueSat"); hs.inputs["Saturation"].default_value = 1.22 if setting != "snow" else 1.05
nt.links.new(rl.outputs["Image"], mx.inputs[1]); nt.links.new(mx.outputs[0], hs.inputs["Image"]); nt.links.new(hs.outputs["Image"], comp.inputs["Image"])
sc.render.filepath = out; bpy.ops.render.render(write_still=True); os._exit(0)
