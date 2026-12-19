"""Make the Rerun recording (.rrd) of the drive for the Rerun viewer in the blog post.

    python -m venv venv && venv/bin/pip install rerun-sdk==0.47.0 mcap mcap-ros2-support DracoPy fast-simplification
    venv/bin/python make-replay.py <bag.mcap> build drive         # filtered data, video, poster
    venv/bin/python make-rerun.py <bag.mcap> build <post folder> <car.glb> [name]

Reads <name>.json and <name>.mp4 from the build folder (from make-replay.py), the camera calibration
from the bag and the car model from the GLB (Draco-compressed, as on the vehicle page; reduced to
about 110k triangles). Writes <name>.rrd, and copies <name>.mp4 (with <name>-frames.json, the data time
of each frame) and <name>-poster.jpg into the post folder: the video plays outside Rerun, see below.
Only what is logged here ends up in the .rrd, not the whole bag.
The rerun-sdk version must not be newer than the web viewer (scripts/fetch-rerun-viewer.sh).
"""
import json, math, os, shutil, struct, sys
import numpy as np
import DracoPy, fast_simplification
import rerun as rr
import rerun.blueprint as rrb
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

bag, build, outdir, glb = sys.argv[1:5]
name = sys.argv[5] if len(sys.argv) > 5 else "drive"
D = json.load(open(os.path.join(build, name + ".json")))
video_path = os.path.join(build, name + ".mp4")

# colours for the dark viewer theme
RED, BLUE, GREY, LIGHT = [226, 86, 58], [92, 156, 230], [150, 146, 138], [225, 225, 225]


# ---- car model: GLB (glTF Y-up, +Z forward) -> one coloured mesh in the car frame (+X forward, +Z up)
def glb_mesh(path, target_tris=110000, min_tris=4000):
    b = open(path, "rb").read()
    n_json = struct.unpack("<I", b[12:16])[0]
    J = json.loads(b[20:20 + n_json])
    o = 20 + n_json
    BIN = b[o + 8:o + 8 + struct.unpack("<I", b[o:o + 4])[0]]

    def matrix(n):
        if "matrix" in n:
            return np.array(n["matrix"]).reshape(4, 4).T
        x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        M = np.eye(4)
        M[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        M[:3, :3] *= n.get("scale", [1, 1, 1])
        M[:3, 3] = n.get("translation", [0, 0, 0])
        return M

    parts = []

    def walk(i, M):
        n = J["nodes"][i]
        W = M @ matrix(n)
        for p in J["meshes"][n["mesh"]]["primitives"] if "mesh" in n else []:
            bv = J["bufferViews"][p["extensions"]["KHR_draco_mesh_compression"]["bufferView"]]
            s = bv.get("byteOffset", 0)
            d = DracoPy.decode(BIN[s:s + bv["byteLength"]])
            v = np.asarray(d.points, dtype=np.float64).reshape(-1, 3)
            f = np.asarray(d.faces, dtype=np.int64).reshape(-1, 3)
            v = v @ W[:3, :3].T + W[:3, 3]
            c = J["materials"][p["material"]]["pbrMetallicRoughness"].get("baseColorFactor", [.6, .6, .6, 1]) \
                if "material" in p else [.6, .6, .6, 1]
            parts.append((v, f, np.array(c[:3])))
        for ch in n.get("children", []):
            walk(ch, W)

    for r in J["scenes"][J.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))

    # weld duplicate vertices (Draco keeps seams split; simplifying across open seams tears holes)
    welded = []
    for v, f, c in parts:
        _, first, inv = np.unique(np.round(v, 6), axis=0, return_index=True, return_inverse=True)
        f = inv.reshape(-1)[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        welded.append((v[first], f, c))
    # reduce the parts with many triangles, but keep a minimum that grows with a part's size
    # (min_tris for 8 cm and more, e.g. a wheel; tiny screws get few): find the ratio k with
    # sum(min(n, max(floor, k * n))) = target_tris
    total = sum(len(f) for _, f, _ in welded)
    floor = [min_tris * min(1.0, np.linalg.norm(v.max(0) - v.min(0)) / 0.08) ** 2 for v, _, _ in welded]
    goal = lambda k: sum(min(len(f), max(fl, k * len(f))) for (_, f, _), fl in zip(welded, floor))
    lo_k, hi_k = 0.0, 1.0
    for _ in range(40):
        mid = (lo_k + hi_k) / 2
        lo_k, hi_k = (mid, hi_k) if goal(mid) < target_tris else (lo_k, mid)
    V, F, C, base = [], [], [], 0
    for (v, f, c), fl in zip(welded, floor):
        want = min(len(f), max(fl, lo_k * len(f)))
        if want < len(f):
            v, f = fast_simplification.simplify(v.astype(np.float32), f, target_reduction=1 - want / len(f))[:2]
        srgb = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)  # glTF colours are linear
        V.append(v); F.append(f + base); C.append(np.tile((srgb * 255).round().astype(np.uint8), (len(v), 1)))
        base += len(v)
    V, F, C = np.vstack(V).astype(np.float64), np.vstack(F), np.vstack(C)
    # glTF (x left, y up, z forward) -> car (x forward, y left, z up); centred, wheels on the ground
    V = V[:, [2, 0, 1]]
    lo, hi = V.min(0), V.max(0)
    V -= [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
    # normals with sharp edges: per corner, average only the neighbouring faces within 35 degrees
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])  # length = 2 x area
    fu = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
    cv, cf = F.reshape(-1), np.repeat(np.arange(len(F)), 3)  # corner -> vertex, face
    order = np.argsort(cv, kind="stable")
    bounds = np.flatnonzero(np.diff(cv[order])) + 1
    cn = np.zeros((len(cv), 3))
    cos_t = math.cos(math.radians(35))
    for g in np.split(order, bounds):
        u = fu[cf[g]]
        near = (u @ u.T) >= cos_t
        cn[g] = near @ fn[cf[g]]
    cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-20)
    # one vertex per (position, normal): corners with the same vertex and nearly the same normal share it
    key = np.c_[cv, np.round(cn * 64).astype(np.int64)]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    Vo, No, Co = V[cv[first]], cn[first], C[cv[first]]
    Fo = inv.reshape(-1, 3)
    print(f"car model: {total} -> {len(Fo)} triangles, {len(Vo)} vertices, size {hi - lo} m")
    return Vo.astype(np.float32), Fo.astype(np.uint32), No.astype(np.float32), Co


# ---- camera calibration from the bag: World<-map, map<-camera, intrinsics
tfs, info = {}, None
with open(bag, "rb") as f:
    for _, ch, _, d in make_reader(f, decoder_factories=[DecoderFactory()]).iter_decoded_messages(
            topics=["/mocap/tf_static", "/camera/camera_info"]):
        if ch.topic == "/camera/camera_info":
            info = info or d
        else:
            for tr in d.transforms:
                tfs[(tr.header.frame_id, tr.child_frame_id)] = tr.transform
        if info and ("map", "camera") in tfs and ("World", "map") in tfs:
            break


def quat(t):
    return np.array([t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w])


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qrot(q, v):
    u, w = q[:3], q[3]
    return v + 2 * w * np.cross(u, v) + 2 * np.cross(u, np.cross(u, v))


wm, mc = tfs[("World", "map")], tfs[("map", "camera")]
q_wm, t_wm = quat(wm), np.array([wm.translation.x, wm.translation.y, wm.translation.z])
q_mc, t_mc = quat(mc), np.array([mc.translation.x, mc.translation.y, mc.translation.z])
q_wc, t_wc = qmul(q_wm, q_mc), t_wm + qrot(q_wm, t_mc)

# ---- layout: camera and 3D side by side on top, the two plots as a flat strip below.
# No title bars (no buttons to hide or maximise views); the panels are fixed by the embed script.
os.makedirs(outdir, exist_ok=True)
rr.init("athena_mpc_drive")
# the 3D view follows the car; it starts above and behind it, looking from the lab camera's side
k0 = next(i for i, x in enumerate(D["vx"]) if x is not None)
car0 = np.array([D["vx"][k0], D["vy"][k0], 0.0])
blueprint = rrb.Blueprint(
    rrb.Vertical(
        rrb.Horizontal(
            rrb.Spatial2DView(name="Camera", origin="/camera", titlebar=False),  # stays empty: the <video> lies over it
            rrb.Spatial3DView(name="Top view", origin="/world", titlebar=False,
                              time_ranges=rrb.VisibleTimeRange("time", start=rrb.TimeRangeBoundary.infinite(),
                                                               end=rrb.TimeRangeBoundary.cursor_relative()),
                              eye_controls=rrb.EyeControls3D(tracking_entity="/world/car", look_target=car0,
                                                             position=car0 + [0.0, -3.6, 3.0], eye_up=[0, 0, 1])),
            column_shares=[3, 2],
        ),
        rrb.Horizontal(
            rrb.TimeSeriesView(name="Speed (m/s)", origin="/speed", titlebar=False,
                               axis_y=rrb.ScalarAxis(range=(0.0, 1.2))),
            rrb.TimeSeriesView(name="Steering command (°)", origin="/steering", titlebar=False,
                               axis_y=rrb.ScalarAxis(range=(-16.0, 16.0))),
        ),
        row_shares=[7, 3],
    ),
    rrb.BlueprintPanel(state="hidden"), rrb.SelectionPanel(state="hidden"), rrb.TimePanel(state="collapsed"),
)
rr.save(os.path.join(outdir, name + ".rrd"), default_blueprint=blueprint)

# ---- static: world axes, reference path, camera, car model
rr.log("/world", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
ref = np.array([[x, y, 0.0] for x, y in D["ref"]])
rr.log("/world/reference", rr.LineStrips3D([ref], colors=[GREY], radii=[0.03]), static=True)
k, w, h = info.k, info.width, info.height
scale = 1280 / w  # the video is 1280 px wide
rr.log("/world/camera", rr.Transform3D(translation=t_wc, quaternion=rr.Quaternion(xyzw=q_wc)), static=True)
rr.log("/world/camera", rr.Pinhole(focal_length=[k[0] * scale, k[4] * scale], principal_point=[k[2] * scale, k[5] * scale],
                                   resolution=[1280, round(h * scale)], camera_xyz=rr.ViewCoordinates.RDF,
                                   image_plane_distance=0.6), static=True)
V, F, N, C = glb_mesh(glb)
rr.log("/world/car", rr.Mesh3D(vertex_positions=V, triangle_indices=F, vertex_normals=N, vertex_colors=C), static=True)
# two invisible points 1.5 m around the car: the 3D view follows /world/car and picks its distance from the
# size of what it follows; without them it starts a few cm from the car
rr.log("/world/car/extent", rr.Points3D([[-1.5, -1.5, 0.0], [1.5, 1.5, 0.6]], radii=[0.0005], colors=[[13, 16, 17]]),
       static=True)

# ---- video: not in the .rrd. Rerun's web player showed a loading state for almost every new frame
# (it flickered), so the post plays the MP4 in a plain <video> laid over the empty "Camera" view and keeps
# it in step with Rerun's time (assets/js/rerun-embed.js). Data time of frame i: frame_t[i].
shutil.copy(video_path, os.path.join(outdir, name + ".mp4"))
with open(os.path.join(outdir, name + "-frames.json"), "w") as f:
    json.dump({"fps": D["fps"], "frame_t": D["frame_t"]}, f, separators=(",", ":"))

# ---- 20 Hz data
t = np.arange(len(D["vx"])) * D["dt"]


def send_points(path, xs, ys, color, radius):
    idx = [i for i in range(len(xs)) if xs[i] is not None]
    pos = np.array([[xs[i], ys[i], 0.0] for i in idx])
    rr.send_columns(path, indexes=[rr.TimeColumn("time", duration=t[idx])],
                    columns=rr.Points3D.columns(positions=pos).partition([1] * len(idx)))
    rr.log(path, rr.Points3D.from_fields(colors=[color], radii=[radius]), static=True)


send_points("/world/driven", D["vx"], D["vy"], RED, 0.02)
send_points("/world/localisation", D["lx"], D["ly"], BLUE, 0.012)

# car pose from Vicon (the model is static, its transform changes over time)
for i in range(len(t)):
    if D["vx"][i] is not None:
        rr.set_time("time", duration=float(t[i]))
        rr.log("/world/car", rr.Transform3D(translation=[D["vx"][i], D["vy"][i], 0.0],
                                            rotation_axis_angle=rr.RotationAxisAngle(axis=[0, 0, 1], radians=D["vh"][i])))


def send_series(path, values, color, label, width=2.0):
    idx = [i for i in range(len(values)) if values[i] is not None]
    rr.send_columns(path, indexes=[rr.TimeColumn("time", duration=t[idx])],
                    columns=rr.Scalars.columns(scalars=[values[i] for i in idx]))
    rr.log(path, rr.SeriesLines(colors=[color], names=[label], widths=[width]), static=True)


send_series("/speed/command", D["v_cmd"], LIGHT, "command", 1.5)
send_series("/speed/vicon", D["v_gt"], RED, "Vicon")
send_series("/speed/localisation", D["v_loc"], BLUE, "localisation", 1.5)
send_series("/steering/command", D["steer"], RED, "command")
shutil.copy(os.path.join(build, name + "-poster.jpg"), os.path.join(outdir, name + "-poster.jpg"))
print("written", os.path.join(outdir, name + ".rrd"))
