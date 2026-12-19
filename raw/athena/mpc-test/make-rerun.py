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
import json, os, shutil, sys
import numpy as np
import rerun as rr
import rerun.blueprint as rrb
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rerun_car import glb_mesh  # noqa: E402

bag, build, outdir, glb = sys.argv[1:5]
name = sys.argv[5] if len(sys.argv) > 5 else "drive"
D = json.load(open(os.path.join(build, name + ".json")))
video_path = os.path.join(build, name + ".mp4")

# colours for the dark viewer theme
RED, BLUE, GREY, LIGHT = [226, 86, 58], [92, 156, 230], [150, 146, 138], [225, 225, 225]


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
