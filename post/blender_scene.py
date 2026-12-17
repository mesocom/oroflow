"""Build and render a Blender (Cycles, GPU) scene from CM1 cloud volumes, real terrain and satellite imagery.

usage: blender -b --factory-startup --python post/blender_scene.py -- \
         --meta renders/blender/RUN --case CASE.json --dem DEM.npz --tex TEX.png --texbox S,N,W,E \
         --out renders/blender/SHOT --cam X,Y,Z --tgt X,Y,Z [--fov 50] [--exag 1.0] [--res 1920x1080] \
         [--samples 64] [--start MIN] [--end MIN] [--fpm 4] [--orbit DEG] [--still MIN] [--trails FILE]

Coordinates are km east / north of the case origin (lat0, lon0) and km above sea level.  The script writes the
cloud volumes as an OpenVDB sequence (blended between model minutes, --fpm frames per model minute), keyframes
the sun and sky to the real sun position, saves OUT/scene.blend and OUT/labels.json (screen positions of the
case's places per frame), then renders OUT/frames/####.png on the GPU (OptiX).  --still renders one frame.
"""
import json
import math
import os
import sys
from datetime import datetime, timedelta, timezone

import bpy
import numpy as np
import openvdb
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]


def opt(name, default=None, cast=str):   # last occurrence wins, so a shot can override shared args
    return cast(A[len(A) - 1 - A[::-1].index(name) + 1]) if name in A else default


def vec(s):
    return Vector([float(v) for v in s.split(",")])


META = opt("--meta"); OUT = opt("--out"); EX = opt("--exag", 1.0, float)
meta = json.load(open(os.path.join(META, "meta.json")))
case = json.load(open(opt("--case")))
FPM = opt("--fpm", 4, int)
T0, T1 = opt("--start", meta["frames"][0]["min"], float), opt("--end", meta["frames"][-1]["min"], float)
STILL = opt("--still", None, float)
if STILL is not None:
    T0 = T1 = STILL
NF = int(round((T1 - T0) * FPM)) + 1
W, H = (int(v) for v in opt("--res", "1920x1080").split("x"))
os.makedirs(os.path.join(OUT, "vdb"), exist_ok=True)
os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
lat0, lon0 = meta["lat0"], meta["lon0"]
KX = 111.2 * math.cos(math.radians(lat0))


def km(lat, lon):
    return (lon - lon0) * KX, (lat - lat0) * 111.2


# ---------------------------------------------------------------- scene, render settings
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"
sc.cycles.samples = opt("--samples", 64, int)
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPTIX"
sc.cycles.max_bounces = 8
sc.cycles.volume_bounces = opt("--vbounces", 4, int)
sc.cycles.transparent_max_bounces = 4
sc.cycles.volume_step_rate = opt("--step-rate", 1.0, float)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.fps = 30
sc.frame_start, sc.frame_end = 1, NF
sc.unit_settings.system = "NONE"
sc.render.use_persistent_data = True

# ---------------------------------------------------------------- terrain from the DEM, satellite texture
dem = np.load(opt("--dem"))
z = dem["z"].astype(np.float64) / 1000.0
xs, ys = dem["x"] / 1000.0, dem["y"] / 1000.0
if "lat0" in dem.files:      # same for the detailed DEM
    xs = xs + (float(dem["lon0"]) - lon0) * KX; ys = ys + (float(dem["lat0"]) - lat0) * 111.2
la, lo = dem["lat"], dem["lon"]
S_, N_, W_, E_ = (float(v) for v in opt("--texbox").split(","))
ny, nx = z.shape
X, Y = np.meshgrid(xs, ys)
verts = np.stack([X, Y, z * EX], -1).reshape(-1, 3)
ii, jj = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
q0 = (jj * nx + ii).ravel()
faces = np.stack([q0, q0 + 1, q0 + nx + 1, q0 + nx], 1)
me = bpy.data.meshes.new("terrain")
me.vertices.add(len(verts)); me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
me.loops.add(faces.size); me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
me.polygons.add(len(faces))
me.polygons.foreach_set("loop_start", (np.arange(len(faces)) * 4).astype(np.int32))
me.polygons.foreach_set("loop_total", np.full(len(faces), 4, np.int32))
uv = me.uv_layers.new(name="UV")
U = ((lo - W_) / (E_ - W_)).ravel(); V = ((la - S_) / (N_ - S_)).ravel()
uv.data.foreach_set("uv", np.stack([U[faces.ravel()], V[faces.ravel()]], 1).astype(np.float32).ravel())
me.update(); me.validate()
me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
terrain = bpy.data.objects.new("terrain", me)
sc.collection.objects.link(terrain)
mt = bpy.data.materials.new("ground"); mt.use_nodes = True
nt = mt.node_tree; bsdf = nt.nodes["Principled BSDF"]
img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(os.path.abspath(opt("--tex")))
img.interpolation = "Cubic"; img.extension = "EXTEND"
bright = nt.nodes.new("ShaderNodeBrightContrast"); bright.inputs["Bright"].default_value = 0.0
gam = nt.nodes.new("ShaderNodeGamma"); gam.inputs["Gamma"].default_value = 1.0
mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
mul.inputs["Factor"].default_value = 1.0; mul.inputs["B"].default_value = (1.2, 1.17, 1.12, 1)
nt.links.new(img.outputs["Color"], gam.inputs["Color"])
nt.links.new(gam.outputs["Color"], mul.inputs["A"])
hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = 1.35
nt.links.new(mul.outputs["Result"], hsv.inputs["Color"])
nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.92
bsdf.inputs["Specular IOR Level"].default_value = opt("--spec", 0.2, float)   # 0 for views into a low sun (grazing glare)
me.materials.append(mt)
# far field: a coarse DEM (--far, ~1 km) out to the horizon, sunk under the detailed DEM; else a plane
FAR = opt("--far")
if FAR:
    fd = np.load(FAR)
    fz = np.maximum(fd["z"].astype(np.float64) / 1000.0, 0.1)
    fxs, fys = fd["x"] / 1000.0, fd["y"] / 1000.0
    if "lat0" in fd.files:   # the far DEM may have its own origin: shift it onto this case's
        fxs = fxs + (float(fd["lon0"]) - lon0) * KX; fys = fys + (float(fd["lat0"]) - lat0) * 111.2
    FX, FY = np.meshgrid(fxs, fys)
    inside = (FX > xs[0] + 1) & (FX < xs[-1] - 1) & (FY > ys[0] + 1) & (FY < ys[-1] - 1)
    # inside the detailed DEM drop the far field below its lowest point: 1 km cells over a steep brow
    # interpolate well above the valley floor beside it and would show through
    fz = np.where(inside, float(z.min()) - 0.05, fz - 0.02)
    fny, fnx = fz.shape
    fv = np.stack([FX, FY, fz * EX], -1).reshape(-1, 3)
    fi, fj = np.meshgrid(np.arange(fnx - 1), np.arange(fny - 1))
    f0 = (fj * fnx + fi).ravel()
    ff = np.stack([f0, f0 + 1, f0 + fnx + 1, f0 + fnx], 1)
    fme = bpy.data.meshes.new("far")
    fme.vertices.add(len(fv)); fme.vertices.foreach_set("co", fv.astype(np.float32).ravel())
    fme.loops.add(ff.size); fme.loops.foreach_set("vertex_index", ff.ravel().astype(np.int32))
    fme.polygons.add(len(ff))
    fme.polygons.foreach_set("loop_start", (np.arange(len(ff)) * 4).astype(np.int32))
    fme.polygons.foreach_set("loop_total", np.full(len(ff), 4, np.int32))
    fme.update(); fme.validate()
    fme.polygons.foreach_set("use_smooth", np.ones(len(ff), bool))
    far = bpy.data.objects.new("far-ground", fme); sc.collection.objects.link(far)
else:
    bpy.ops.mesh.primitive_plane_add(size=900.0, location=(0, 0, (float(z.min()) - 0.01) * EX))
    far = bpy.context.object; far.name = "far-ground"
fm = bpy.data.materials.new("far"); fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.045, 0.055, 0.035, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
far.data.materials.append(fm)
far.visible_camera = bool(FAR)
# aerial perspective: a box of thin, uniform haze (Cycles samples a homogeneous volume analytically)
AIR = opt("--air", 0.03, float)
if AIR > 0:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 3.0 * EX))
    air = bpy.context.object; air.name = "air"; air.scale = (500.0, 500.0, 6.0 * EX)
    am = bpy.data.materials.new("air"); am.use_nodes = True; at = am.node_tree
    at.nodes.remove(at.nodes["Principled BSDF"])
    sv = at.nodes.new("ShaderNodeVolumePrincipled")
    sv.inputs["Density"].default_value = AIR
    sv.inputs["Color"].default_value = (0.78, 0.84, 0.95, 1)
    sv.inputs["Anisotropy"].default_value = 0.65
    at.links.new(sv.outputs["Volume"], at.nodes["Material Output"].inputs["Volume"])
    if hasattr(am.cycles, "homogeneous_volume"):
        am.cycles.homogeneous_volume = True
    air.data.materials.append(am)

# ---------------------------------------------------------------- cloud volumes (OpenVDB sequence)
frames = meta["frames"]
mins = np.array([f["min"] for f in frames])
cache = {}


def qc_at(k):
    if k not in cache:
        if len(cache) > 3:
            cache.pop(next(iter(cache)))
        cache[k] = np.load(os.path.join(META, frames[k]["file"]))["qc"].astype(np.float32)
    return cache[k]


dx, dz = meta["dx_km"], meta["dz_km"]
mat = [[dx, 0, 0, 0], [0, dx, 0, 0], [0, 0, dz * EX, 0],
       [meta["x0_km"] + dx / 2, meta["y0_km"] + dx / 2, meta["z0_km"] * EX, 1]]
times = [T0 + i / FPM for i in range(NF)]
for i, t in enumerate(times):
    path = os.path.join(OUT, "vdb", f"cloud_{i + 1:04d}.vdb")
    if os.path.exists(path):
        continue
    k = int(np.clip(np.searchsorted(mins, t, side="right") - 1, 0, len(mins) - 1))
    k1 = min(k + 1, len(mins) - 1)
    f = 0.0 if k1 == k else (t - mins[k]) / (mins[k1] - mins[k])
    a = qc_at(k) * (1 - f) + qc_at(k1) * f
    g = openvdb.FloatGrid()
    g.copyFromArray(np.ascontiguousarray(a.transpose(2, 1, 0)), tolerance=2e-3)
    g.transform = openvdb.createLinearTransform(mat)
    g.name = "density"
    g.gridClass = openvdb.GridClass.FOG_VOLUME
    openvdb.write(path, grids=[g])
vol = bpy.data.volumes.new("cloud")
vol.filepath = os.path.join(os.path.abspath(OUT), "vdb", "cloud_0001.vdb")
vol.is_sequence = NF > 1
vol.frame_start, vol.frame_duration, vol.frame_offset = 1, NF, 0
vol.sequence_mode = "CLIP"
cloud = bpy.data.objects.new("cloud", vol)
sc.collection.objects.link(cloud)
vm = bpy.data.materials.new("cloud"); vm.use_nodes = True
vt = vm.node_tree
for n in list(vt.nodes):
    if n.type != "OUTPUT_MATERIAL":
        vt.nodes.remove(n)
pv = vt.nodes.new("ShaderNodeVolumePrincipled")
attr = vt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "density"
# break up the 250 m voxels a little: density x (0.55 + 0.9 * noise at a few hundred metres)
tc = vt.nodes.new("ShaderNodeTexCoord")
noise = vt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.0
noise.inputs["Detail"].default_value = 6.0; noise.inputs["Roughness"].default_value = 0.55
nm = vt.nodes.new("ShaderNodeMapRange"); nm.inputs["To Min"].default_value = 0.85; nm.inputs["To Max"].default_value = 1.15
m1 = vt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
m2 = vt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = opt("--density", 260.0, float)
vt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
vt.links.new(noise.outputs["Fac"], nm.inputs["Value"])
thr = vt.nodes.new("ShaderNodeMath"); thr.operation = "SUBTRACT"; thr.use_clamp = True
thr.inputs[1].default_value = opt("--qc-min", 0.015, float)
vt.links.new(attr.outputs["Fac"], thr.inputs[0]); vt.links.new(thr.outputs["Value"], m1.inputs[0]); vt.links.new(nm.outputs["Result"], m1.inputs[1])
vt.links.new(m1.outputs["Value"], m2.inputs[0])
vt.links.new(m2.outputs["Value"], pv.inputs["Density"])
pv.inputs["Color"].default_value = (1, 1, 1, 1)
pv.inputs["Anisotropy"].default_value = 0.55
vt.links.new(pv.outputs["Volume"], vt.nodes["Material Output"].inputs["Volume"])
vm.cycles.volume_interpolation = "CUBIC"
vol.materials.append(vm)

# ---------------------------------------------------------------- sun and sky at the real sun position
start = datetime.fromisoformat(case["start"]).replace(tzinfo=timezone.utc)


def sun_pos(dt, lat, lon):
    doy = dt.timetuple().tm_yday
    hr = dt.hour + dt.minute / 60 + dt.second / 3600
    g = 2 * math.pi / 365 * (doy - 1 + (hr - 12) / 24)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    dec = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    ha = math.radians((hr * 60 + eq + 4 * lon) / 4 - 180)
    la_ = math.radians(lat)
    el = math.asin(math.sin(la_) * math.sin(dec) + math.cos(la_) * math.cos(dec) * math.cos(ha))
    az = math.atan2(math.sin(ha), math.cos(ha) * math.sin(la_) - math.tan(dec) * math.cos(la_)) + math.pi
    return el, az % (2 * math.pi)


world = bpy.data.worlds.new("sky"); sc.world = world; world.use_nodes = True
wt = world.node_tree; bg = wt.nodes["Background"]
SKY = opt("--sky", "HOSEK_WILKIE")
sky = wt.nodes.new("ShaderNodeTexSky"); sky.sky_type = SKY
if SKY == "HOSEK_WILKIE":   # clamps below the horizon to the horizon colour
    sky.turbidity = 3.0; sky.ground_albedo = 0.25
else:
    sky.sun_disc = True; sky.altitude = 300.0; sky.air_density = 1.0; sky.aerosol_density = 1.6
wt.links.new(sky.outputs["Color"], bg.inputs["Color"])
# below the horizon show the horizon colour (no dark "ground" band beyond the DEM): z = max(z, 0.002)
tcw = wt.nodes.new("ShaderNodeTexCoord"); sep = wt.nodes.new("ShaderNodeSeparateXYZ")
mz = wt.nodes.new("ShaderNodeMath"); mz.operation = "MAXIMUM"; mz.inputs[1].default_value = 0.002
cmb = wt.nodes.new("ShaderNodeCombineXYZ")
wt.links.new(tcw.outputs["Generated"], sep.inputs[0]); wt.links.new(sep.outputs["X"], cmb.inputs["X"])
wt.links.new(sep.outputs["Y"], cmb.inputs["Y"]); wt.links.new(sep.outputs["Z"], mz.inputs[0])
wt.links.new(mz.outputs["Value"], cmb.inputs["Z"]); wt.links.new(cmb.outputs["Vector"], sky.inputs[0])
bg.inputs["Strength"].default_value = opt("--sky-strength", 1.0 if SKY == "HOSEK_WILKIE" else 0.35, float)
sun_d = bpy.data.lights.new("sun", "SUN"); sun_d.angle = math.radians(0.53)
sun = bpy.data.objects.new("sun", sun_d); sc.collection.objects.link(sun)
for i, t in enumerate(times):
    el, az = sun_pos(start + timedelta(minutes=t), lat0, lon0)
    s = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun.rotation_euler = (-s).to_track_quat("-Z", "Y").to_euler()
    sun_d.energy = 4.0 * max(0.0, min(1.0, math.degrees(el) / 6 + 0.15))
    sun_d.color = (1.0, 0.88 + 0.12 * min(1, math.degrees(el) / 25), 0.72 + 0.28 * min(1, math.degrees(el) / 25))
    sky.sun_elevation = el
    sky.sun_rotation = az
    sky.sun_direction = s   # measured: rotation 0 puts the sun toward +Y (north), 90 deg toward +X (east)
    for obj, path in ((sun, "rotation_euler"),):
        obj.keyframe_insert(path, frame=i + 1)
    sun_d.keyframe_insert("energy", frame=i + 1); sun_d.keyframe_insert("color", frame=i + 1)
    sky.keyframe_insert("sun_elevation", frame=i + 1); sky.keyframe_insert("sun_rotation", frame=i + 1)
    sky.keyframe_insert("sun_direction", frame=i + 1)

# ---------------------------------------------------------------- camera (optional slow orbit about the target)
cam_d = bpy.data.cameras.new("cam"); cam_d.lens_unit = "FOV"; cam_d.angle = math.radians(opt("--fov", 50.0, float))
cam_d.clip_start, cam_d.clip_end = 0.05, 400.0
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
c0, tg = vec(opt("--cam")), vec(opt("--tgt"))
c0.z *= EX; tg.z *= EX
orbit = math.radians(opt("--orbit", 0.0, float))
labels = {"places": [], "frames": []}
places = case["view3d"]["places"]
pz = []
for p in places:
    x, y = km(p["lat"], p["lon"])
    j = int(np.clip(np.searchsorted(ys, y), 0, ny - 1)); i_ = int(np.clip(np.searchsorted(xs, x), 0, nx - 1))
    pz.append(Vector((x, y, z[j, i_] * EX + 0.06)))
    labels["places"].append({"name": p["name"], "kind": p.get("kind", "town")})
for i in range(NF):
    a = orbit * (i / max(1, NF - 1) - 0.5)
    off = c0 - tg
    rot = Vector((off.x * math.cos(a) - off.y * math.sin(a), off.x * math.sin(a) + off.y * math.cos(a), off.z))
    cam.location = tg + rot
    cam.rotation_euler = (tg - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.keyframe_insert("location", frame=i + 1); cam.keyframe_insert("rotation_euler", frame=i + 1)
    sc.frame_set(i + 1)
    row = []
    for pv_ in pz:
        q = world_to_camera_view(sc, cam, pv_)
        row.append([round(q.x * W, 1), round((1 - q.y) * H, 1), round(q.z, 2)])
    labels["frames"].append({"min": round(times[i], 2), "local": (start + timedelta(minutes=times[i])).isoformat(), "xy": row})
json.dump(labels, open(os.path.join(OUT, "labels.json"), "w"))

# ---------------------------------------------------------------- haze: mist pass mixed toward the horizon colour
sc.view_layers[0].use_pass_mist = True
world.mist_settings.start = opt("--mist-start", 4.0, float); world.mist_settings.depth = opt("--mist-depth", 160.0, float); world.mist_settings.falloff = "QUADRATIC"
sc.render.use_compositing = True
try:   # Blender 5: compositor node group on the scene
    ng = bpy.data.node_groups.new("comp", "CompositorNodeTree"); sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    out = ng.nodes.new("NodeGroupOutput"); ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    mix = ng.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["B"].default_value = (0.55, 0.62, 0.72, 1)
    fac = ng.nodes.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; fac.inputs[1].default_value = opt("--haze", 0.0, float)
    ng.links.new(rl.outputs["Mist"], fac.inputs[0]); ng.links.new(fac.outputs["Value"], mix.inputs["Factor"])
    ng.links.new(rl.outputs["Image"], mix.inputs["A"]); ng.links.new(mix.outputs["Result"], out.inputs[0])
except Exception as e:  # noqa: BLE001
    print("compositor haze skipped:", e)
    sc.render.use_compositing = False

sc.render.filepath = os.path.join(os.path.abspath(OUT), "frames", "")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(OUT), "scene.blend"))
print(f"scene: {NF} frames, model minutes {T0}..{T1}", flush=True)
if "--no-render" not in A:
    bpy.ops.render.render(animation=True)
