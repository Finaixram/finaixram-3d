"""Render a Quaternius CC0 animal (.glb) to transparent sprite frames, one folder per move. python bake.py ANIMAL.glb OUTDIR"""
import bpy, sys, os, math, json, time
from mathutils import Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
glb, out = args[0], args[1]; engine = args[2] if len(args) > 2 else "CYCLES"
want = args[3:] or None
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
# ponytail: Vuena packs ship a helper Icosphere and duplicate *_LOD1 meshes that wreck framing; hide them
for o in [m for m in meshes if m.name.lower().startswith("icosphere") or "lod1" in m.name.lower()]:
    o.hide_render = True; o.hide_set(True)
meshes = [m for m in meshes if not m.hide_render]
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE_NEXT" if engine == "EEVEE" else "CYCLES"
if engine != "EEVEE":
    sc.cycles.samples = 12; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
LOOK2 = os.environ.get("LOOK", "v2") == "v2"  # v2 = blender-skills lighting/rendering guidance; LOOK=v1 for the old look
if LOOK2 and engine != "EEVEE": sc.cycles.samples = int(os.environ.get("SAMPLES", 16)); sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = int(os.environ.get("RES", 640 if LOOK2 else 384))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
# face right (+X on screen), slight three-quarter turn toward camera
arm.rotation_mode = "XYZ"
# bounds at rest
def bounds():
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for m in meshes:
        e = m.evaluated_get(dg); pts += [e.matrix_world @ v.co for v in e.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi
lo, hi = bounds(); size = hi - lo
# forward axis: longest horizontal extent; rotate so the animal walks toward +X
yaw = 0.0 if size.x >= size.y else math.radians(-90)
if os.environ.get("YAW_DEG"): yaw = math.radians(float(os.environ["YAW_DEG"]))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"
H = max(size.x, size.y, size.z)
cam.data.ortho_scale = H * 1.55
center = (lo + hi) / 2
cam.location = Vector((center.x, center.y - 10, center.z + H * 0.18)); cam.rotation_euler = (math.radians(84), 0, 0)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 4.0; sun.data.angle = math.radians(8); sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(30)); sc.collection.objects.link(sun)
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN")); fill.data.energy = 1.2; fill.rotation_euler = (math.radians(70), 0, math.radians(-140)); sc.collection.objects.link(fill)
if LOOK2:  # three-point rig: warm key 45 deg up / 30 deg side, cool fill at ~1/3, strong back rim so sprites pop off busy backgrounds
    sun.data.energy = 3.6; sun.data.color = (1.0, 0.92, 0.80); sun.rotation_euler = (math.radians(45), 0, math.radians(30))
    fill.data.energy = 1.1; fill.data.color = (0.78, 0.86, 1.0); fill.rotation_euler = (math.radians(60), 0, math.radians(-120))
    rim = bpy.data.objects.new("rim", bpy.data.lights.new("rim", "SUN")); rim.data.energy = 2.2; rim.data.color = (1.0, 0.97, 0.9)
    rim.data.angle = math.radians(3); rim.rotation_euler = (math.radians(-75), 0, 0); sc.collection.objects.link(rim)  # behind subject, grazing toward camera
    sc.view_settings.look = "AgX - Base Contrast"
    if os.environ.get("OUTLINE", "1") == "1":  # cartoon-style: thin ink outline keeps characters readable on busy backgrounds
        sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.6
        fs = bpy.context.view_layer.freestyle_settings; lset = fs.linesets[0] if fs.linesets else fs.linesets.new("ink")
        lset.linestyle = lset.linestyle or bpy.data.linestyles.new("ink"); lset.select_crease = False
        lset.linestyle.color = (0.12, 0.08, 0.06); lset.linestyle.thickness = 1.6
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
print("size", tuple(round(x, 2) for x in size), "yaw", yaw)
arm.rotation_euler[2] += yaw + math.radians(180 - 28)  # face right, turned a little toward camera
bpy.context.view_layer.update()
lo, hi = bounds(); size = hi - lo; center = (lo + hi) / 2
H = max(size.x, size.z)
cam.data.ortho_scale = H * 1.5
cam.location = Vector((center.x, center.y - 20, lo.z + H * 0.5 + 20 * math.tan(math.radians(10)))); cam.rotation_euler = (math.radians(80), 0, 0)
acts = {a.name: a for a in bpy.data.actions}
print("actions", list(acts)[:20])
if "--test" in sys.argv:
    arm.animation_data.action = next(a for n, a in acts.items() if n.split("_Animal")[0] == "Idle" or (n.startswith("idle_") and not n.startswith("idle_alt")))
    sc.frame_set(1); sc.render.filepath = out + "/test.png"; t = time.time(); bpy.ops.render.render(write_still=True); print("render s", round(time.time() - t, 1))

# Vuena cute-animal clip names -> the shared move names used by three_d.py
VUENA = {"idle": "Idle", "idle_alt": "Idle_2", "walk": "Walk", "run": "Gallop", "fly": "Gallop", "jump": "Gallop_Jump",
         "eat": "Eating", "sit": "Sit", "sleep": "Sleep", "attack": "Attack_Headbutt", "call": "Call", "hit": "Idle_HitReact1", "death": "Death"}
# Kenney CC0 Mini Characters (humans) clip names -> shared move names
KENNEY = {"idle": "Idle", "walk": "Walk", "sprint": "Gallop", "jump": "Gallop_Jump", "die": "Death", "emote-no": "Idle_HitReact1",
          "emote-yes": "Idle_2", "crouch": "Idle_Headlow", "sit": "Sit", "pick-up": "Eating", "interact-right": "Call",
          "attack-kick-right": "Attack_Headbutt"}
def norm(n):  # "Idle_AnimalArmature" (Quaternius), "idle_cat" (Vuena) or "emote-yes" (Kenney) -> shared move name
    if n in KENNEY: return KENNEY[n]
    base = n.split("_Animal")[0]
    if base == n and "_" in n and n.rsplit("_", 1)[0] in VUENA: base = VUENA[n.rsplit("_", 1)[0]]
    return base
WANT = ["Sit", "Sleep", "Call", "Idle", "Idle_2", "Walk", "Gallop", "Gallop_Jump", "Jump_toIdle", "Jump_ToIdle", "Idle_HitReact1", "Idle_Headlow",
        "Idle_2_HeadLow", "Eating", "Attack_Headbutt", "Attack", "Death"]
if "--test" not in sys.argv:
    os.makedirs(out, exist_ok=True)
    meta = {"res": sc.render.resolution_x, "anims": {}}
    # pixel row of the ground (lowest rest point) in the ortho render
    gz = lo.z; cz = cam.location.z - 20 * math.tan(math.radians(10))  # camera looks slightly down; approximate centre
    for n, a in acts.items():
        key = norm(n)
        if key not in WANT: continue
        key = {"Jump_ToIdle": "Jump_toIdle", "Idle_2_HeadLow": "Idle_Headlow", "Attack": "Attack_Headbutt"}.get(key, key)
        arm.animation_data.action = a
        f0, f1 = int(a.frame_range[0]), int(a.frame_range[1])
        step = max(2, -(-(f1 - f0 + 1) // 24))  # at most ~24 frames per move
        frames = list(range(f0, f1 + 1, step))
        os.makedirs(f"{out}/{key}", exist_ok=True)
        for i, f in enumerate(frames):
            sc.frame_set(f); sc.render.filepath = f"{out}/{key}/{i:03d}.png"; bpy.ops.render.render(write_still=True)
        meta["anims"][key] = {"frames": len(frames), "fps": sc.render.fps / step}
        print("done", key, len(frames), flush=True)
    json.dump(meta, open(f"{out}/meta.json", "w"))
    os._exit(0)
