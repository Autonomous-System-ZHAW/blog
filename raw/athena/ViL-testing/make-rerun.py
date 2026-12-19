"""Vehicle-in-the-loop drive (follow the gap) from the rosbag as a Rerun recording for the blog post.

    python -m venv venv && venv/bin/pip install rerun-sdk==0.47.0 mcap mcap-ros2-support DracoPy fast-simplification
    venv/bin/python make-rerun.py <bag.mcap> <post folder> <car.glb> [name] [start s] [end s]

The real car drives on the empty lab floor; Isaac Sim mirrors its Vicon pose and simulates the lidar
in a virtual track, and follow the gap drives on that scan. One step, straight from the bag:
writes <name>.rrd (3D view of the virtual world: walls seen by the lidar, the current scan, the
follow-the-gap goal and the car; plots of speed and steering),
<name>.mp4 (lab camera, 720p) with <name>-frames.json (data time of each video frame) and
<name>-poster.jpg. Only [start, end] of the bag (seconds from its first camera frame) is used, and the
time in the viewer starts there at 0. The video plays outside Rerun, in a <video> laid over the empty
"Camera" view (see mpc-test/make-rerun.py and assets/js/rerun-embed.js).
The rerun-sdk version must not be newer than the web viewer (scripts/fetch-rerun-viewer.sh).
"""
import bisect, json, math, os, subprocess, sys, tempfile
import numpy as np
import rerun as rr
import rerun.blueprint as rrb
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from rerun_car import glb_mesh  # noqa: E402

bag, outdir, glb = sys.argv[1:4]
name = sys.argv[4] if len(sys.argv) > 4 else "drive"
T_START = float(sys.argv[5]) if len(sys.argv) > 5 else 14.0  # run 05: follow the gap starts at 17.1 s
T_END = float(sys.argv[6]) if len(sys.argv) > 6 else 1e9
DT, FPS = 0.05, 25
RED, BLUE, GREY, LIGHT, ORANGE, GREEN = [226, 86, 58], [92, 156, 230], [150, 146, 138], [225, 225, 225], \
    [240, 170, 60], [120, 200, 120]


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def compose(a, b):  # planar poses (x, y, heading)
    c, s = math.cos(a[2]), math.sin(a[2])
    return (a[0] + c * b[0] - s * b[1], a[1] + s * b[0] + c * b[1], a[2] + b[2])


def planar(tr):
    return (tr.translation.x, tr.translation.y, yaw(tr.rotation))


# ---- read the bag
cam, vic, cmd, rtf, scans, goals, curves, tf, tfs, info = [], [], [], [], [], [], [], {}, {}, None
h264 = tempfile.NamedTemporaryFile(suffix=".h264", delete=False)
topics = ["/camera/video", "/camera/camera_info", "/vicon/athena/athena", "/ackermann_cmd", "/rtf", "/scan", "/tf",
          "/mocap/tf_static", "/follow_the_gap/goal", "/follow_the_gap/curvature"]
with open(bag, "rb") as f:
    for _, ch, m, d in make_reader(f, decoder_factories=[DecoderFactory()]).iter_decoded_messages(topics=topics):
        t, tp = m.log_time, ch.topic
        if tp == "/camera/video":
            cam.append(t); h264.write(bytes(d.data))
        elif tp == "/camera/camera_info":
            info = info or d
        elif tp == "/vicon/athena/athena":
            st = d.header.stamp.sec * 10**9 + d.header.stamp.nanosec
            vic.append((t, d.pose.position.x, d.pose.position.y, yaw(d.pose.orientation), st))
        elif tp == "/ackermann_cmd":
            cmd.append((t, d.drive.speed, math.degrees(d.drive.steering_angle)))
        elif tp == "/rtf":
            rtf.append((t, d.data))
        elif tp == "/tf":
            for tr in d.transforms:
                tf[(tr.header.frame_id, tr.child_frame_id)] = planar(tr.transform)
        elif tp == "/mocap/tf_static":
            for tr in d.transforms:
                tfs[(tr.header.frame_id, tr.child_frame_id)] = tr.transform
        elif tp == "/scan":
            chain = [("World", "odom"), ("odom", "base_link"), ("base_link", "lidar_link")]
            if all(k in tf for k in chain):
                base = compose(tf[chain[0]], tf[chain[1]])
                p = compose(base, tf[chain[2]])
                r = np.asarray(d.ranges)
                a = d.angle_min + np.arange(len(r)) * d.angle_increment
                ok = np.isfinite(r) & (r > d.range_min) & (r < d.range_max * 0.99)
                scans.append((t, p, r[ok] * np.cos(a[ok]), r[ok] * np.sin(a[ok]), base))
        elif tp == "/follow_the_gap/goal":
            goals.append((t, d.pose.position.x, d.pose.position.y))
        else:  # curvature: the arc follow the gap steers along, in lidar_link
            curves.append((t, [(p.x, p.y) for p in d.points]))
h264.close()

t0 = cam[0]
T = lambda t: (t - t0) / 1e9 - T_START  # viewer time: 0 at T_START
t_end = min(T_END, T(cam[-1]) + T_START) - T_START
inside = lambda t: 0.0 <= T(t) <= t_end

# ---- lidar pose (from the simulation's tf) at a log time: from the nearest earlier scan
scan_t = [s[0] for s in scans]


def lidar_pose(t):
    return scans[max(0, bisect.bisect_right(scan_t, t) - 1)][1]


def to_world(p, xs, ys):
    c, s = math.cos(p[2]), math.sin(p[2])
    return p[0] + c * np.asarray(xs) - s * np.asarray(ys), p[1] + s * np.asarray(xs) + c * np.asarray(ys)


# ---- virtual walls: every 3 cm cell that at least 5 scans hit (whole bag; the car stands still at first)
cells = {}
for t, p, xs, ys, _ in scans:
    wx, wy = to_world(p, xs, ys)
    for c in set(zip(np.floor(wx / 0.03).astype(int), np.floor(wy / 0.03).astype(int))):
        cells[c] = cells.get(c, 0) + 1
walls = np.array([[(cx + 0.5) * 0.03, (cy + 0.5) * 0.03, 0.0] for (cx, cy), n in cells.items() if n >= 5])

# ---- Vicon (map frame) -> World; drop glitches as in mpc-test/make-replay.py
wm = tfs[("World", "map")]
p_wm = planar(wm)
good, resets = [vic[0]], []
for p in vic[1:]:
    q_ = good[-1]; dt = (p[4] - q_[4]) / 1e9
    if math.hypot(p[1] - q_[1], p[2] - q_[2]) <= min(0.02 + 3.0 * dt, 0.1):
        good.append(p)
    elif dt > 0.3:
        resets.append(len(good)); good.append(p)
off = sorted(t - st for t, *_, st in good)[len(good) // 2]
V = [(T(st + off), *compose(p_wm, (x, y, h))) for t, x, y, h, st in good]
vt = [v[0] for v in V]


def vspeed(i):  # speed from Vicon, central difference over 0.2 s, not across a reset
    j0 = max(0, bisect.bisect_left(vt, vt[i] - 0.1)); j1 = min(len(V) - 1, bisect.bisect_left(vt, vt[i] + 0.1))
    if any(j0 < j <= j1 for j in resets):
        return None
    dt = V[j1][0] - V[j0][0]
    return math.hypot(V[j1][1] - V[j0][1], V[j1][2] - V[j0][2]) / dt if dt > 0 else 0.0


sp = [vspeed(i) for i in range(len(V))]
sp = [sorted(w)[len(w) // 2] if (w := [v for v in sp[max(0, i - 4):i + 5] if v is not None]) and sp[i] is not None
      else None for i in range(len(sp))]

# ---- grid at 20 Hz
N = int(t_end / DT) + 1
grid_t = np.arange(N) * DT


def at(ts, k):  # index of the last sample at or before grid step k, or None
    i = bisect.bisect_right(ts, k * DT) - 1
    return i if i >= 0 else None


S = [(T(sc[0]), sc[4]) for sc in scans]  # simulated car (base_link pose)
st_ = [s[0] for s in S]
car_sim, car_vic, v_vic = [], [], []
for k in range(N):
    i = at(st_, k); car_sim.append(S[i][1] if i is not None else None)
    j = at(vt, k); car_vic.append(V[j][1:] if j is not None else None); v_vic.append(sp[j] if j is not None else None)

# ---- recording
os.makedirs(outdir, exist_ok=True)
rr.init("athena_vil_follow_the_gap")
car0 = np.array([car_sim[0][0], car_sim[0][1], 0.0])
blueprint = rrb.Blueprint(
    rrb.Vertical(
        rrb.Horizontal(
            rrb.Spatial2DView(name="Camera", origin="/camera", titlebar=False),  # stays empty: the <video> lies over it
            rrb.Spatial3DView(name="Virtual track", origin="/world", titlebar=False,
                              eye_controls=rrb.EyeControls3D(tracking_entity="/world/car", look_target=car0,
                                                             position=car0 + [-3.0, 1.2, 3.0], eye_up=[0, 0, 1])),
            column_shares=[3, 2],
        ),
        rrb.Horizontal(
            rrb.TimeSeriesView(name="Speed (m/s)", origin="/speed", titlebar=False,
                               axis_y=rrb.ScalarAxis(range=(0.0, 1.0))),
            rrb.TimeSeriesView(name="Steering command (°)", origin="/steering", titlebar=False,
                               axis_y=rrb.ScalarAxis(range=(-16.0, 16.0))),
        ),
        row_shares=[7, 3],
    ),
    rrb.BlueprintPanel(state="hidden"), rrb.SelectionPanel(state="hidden"), rrb.TimePanel(state="collapsed"),
)
rr.save(os.path.join(outdir, name + ".rrd"), default_blueprint=blueprint)

rr.log("/world", rr.ViewCoordinates.RIGHT_HAND_Z_UP, static=True)
rr.log("/world/walls", rr.Points3D(walls, colors=[GREY], radii=[0.012]), static=True)

# lab camera (frustum) from the mocap calibration
def quat(tr):
    return np.array([tr.rotation.x, tr.rotation.y, tr.rotation.z, tr.rotation.w])


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qrot(q, v):
    u, w = q[:3], q[3]
    return v + 2 * w * np.cross(u, v) + 2 * np.cross(u, np.cross(u, v))


mc = tfs[("map", "camera")]
t_mc = np.array([mc.translation.x, mc.translation.y, mc.translation.z])
t_wm = np.array([wm.translation.x, wm.translation.y, wm.translation.z])
q_wc, t_wc = qmul(quat(wm), quat(mc)), t_wm + qrot(quat(wm), t_mc)
k, w, h = info.k, info.width, info.height
scale = 1280 / w
rr.log("/world/camera", rr.Transform3D(translation=t_wc, quaternion=rr.Quaternion(xyzw=q_wc)), static=True)
rr.log("/world/camera", rr.Pinhole(focal_length=[k[0] * scale, k[4] * scale], principal_point=[k[2] * scale, k[5] * scale],
                                   resolution=[1280, round(h * scale)], camera_xyz=rr.ViewCoordinates.RDF,
                                   image_plane_distance=0.6), static=True)

# car model at the simulated base_link (+x forward, like the model)
Vm, Fm, Nm, Cm = glb_mesh(glb)
rr.log("/world/car", rr.Mesh3D(vertex_positions=Vm, triangle_indices=Fm, vertex_normals=Nm, vertex_colors=Cm),
       static=True)
# two invisible points 1.5 m around the car set the follow distance of the 3D view (it follows /world/car at a
# distance from that entity's size). Unlike in mpc-test they have to be on /world/car itself: that view shows the
# whole history and so takes the car's path into account, this one shows only the present.
rr.log("/world/car", rr.Points3D([[-1.5, -1.5, 0.0], [1.5, 1.5, 0.6]], radii=[0.0005], colors=[[13, 16, 17]]),
       static=True)

# trails, car pose: whole path so far, logged at every step
trail_s, trail_v = [], []
for k_ in range(N):
    rr.set_time("time", duration=float(grid_t[k_]))
    p = car_sim[k_]
    if p is not None:
        rr.log("/world/car", rr.Transform3D(translation=[p[0], p[1], 0.0],
                                            rotation_axis_angle=rr.RotationAxisAngle(axis=[0, 0, 1], radians=p[2])))
        trail_s.append([p[0], p[1], 0.01])
        rr.log("/world/simulation", rr.LineStrips3D([trail_s], colors=[BLUE], radii=[0.008]))
    q = car_vic[k_]
    if q is not None:
        trail_v.append([q[0], q[1], 0.012])
        rr.log("/world/vicon", rr.LineStrips3D([trail_v], colors=[RED], radii=[0.012]))

# current scan, goal and steering arc of follow the gap, in World
for t, p, xs, ys, _ in scans:
    if inside(t):
        rr.set_time("time", duration=T(t))
        wx, wy = to_world(p, xs, ys)
        rr.log("/world/scan", rr.Points3D(np.c_[wx, wy, np.full(len(wx), 0.12)], colors=[GREEN], radii=[0.015]))
for t, x, y in goals:
    if inside(t):
        rr.set_time("time", duration=T(t))
        gx, gy = to_world(lidar_pose(t), [x], [y])
        rr.log("/world/goal", rr.Points3D([[gx[0], gy[0], 0.12]], colors=[ORANGE], radii=[0.06]))
for t, pts in curves:
    if inside(t) and pts and max(abs(a) for xy in pts for a in xy) < 10:
        rr.set_time("time", duration=T(t))
        cx, cy = to_world(lidar_pose(t), [a for a, _ in pts], [b for _, b in pts])
        rr.log("/world/arc", rr.LineStrips3D([np.c_[cx, cy, np.full(len(cx), 0.12)]], colors=[ORANGE], radii=[0.01]))
# after the last command, follow the gap shows nothing any more
t_last = max(T(t) for t, *_ in cmd) + 0.15
rr.set_time("time", duration=t_last)
for e in ("/world/goal", "/world/arc"):
    rr.log(e, rr.Clear(recursive=False))


def send_series(path, ts, values, color, label, width=2.0):
    ts, values = np.asarray(ts, dtype=float), np.asarray(values, dtype=float)
    rr.send_columns(path, indexes=[rr.TimeColumn("time", duration=ts)], columns=rr.Scalars.columns(scalars=values))
    rr.log(path, rr.SeriesLines(colors=[color], names=[label], widths=[width]), static=True)


C = [(T(t), s, a) for t, s, a in cmd if inside(t)]
send_series("/speed/command", [c[0] for c in C], [c[1] for c in C], LIGHT, "command", 1.5)
idx = [i for i in range(len(V)) if sp[i] is not None and 0 <= V[i][0] <= t_end]
send_series("/speed/vicon", [V[i][0] for i in idx], [sp[i] for i in idx], RED, "Vicon")
send_series("/steering/command", [c[0] for c in C], [c[2] for c in C], RED, "command")
R = [(T(t), v) for t, v in rtf if inside(t)]

# ---- video: the clip [T_START, end] at 720p, and the data time of each frame
fr = [i for i, t in enumerate(cam) if inside(t)]
with open(os.path.join(outdir, name + "-frames.json"), "w") as f:
    json.dump({"fps": FPS, "frame_t": [round(T(cam[i]), 3) for i in fr]}, f, separators=(",", ":"))
mp4 = os.path.join(outdir, name + ".mp4")
# frames as they are in the bag, one after the other at FPS; frame_t maps them back to the data time
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-r", str(FPS), "-i", h264.name,
                "-vf", f"select='between(n\\,{fr[0]}\\,{fr[-1]})',setpts=N/{FPS}/TB,scale=1280:-2",
                "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-g", str(2 * FPS),
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", mp4], check=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", mp4, "-frames:v", "1", "-q:v", "4",
                os.path.join(outdir, name + "-poster.jpg")], check=True)
os.unlink(h264.name)

# ---- numbers for the text
i0 = next(k_ for k_ in range(N) if car_sim[k_] and car_vic[k_])
dist = [math.hypot(car_sim[k_][0] - car_vic[k_][0], car_sim[k_][1] - car_vic[k_][1])
        for k_ in range(N) if car_sim[k_] and car_vic[k_]]
moving = [k_ for k_ in range(N) if v_vic[k_] and v_vic[k_] > 0.1]
L = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(trail_v, trail_v[1:]))
# the simulated car follows Vicon with a delay: shift that fits best, and the distance left after it
def gap(shift):
    d = [math.hypot(car_sim[k_][0] - car_vic[k_ - shift][0], car_sim[k_][1] - car_vic[k_ - shift][1])
         for k_ in moving if k_ - shift >= 0 and car_sim[k_] and car_vic[k_ - shift]]
    return float(np.median(d)), max(d)


lag = min(range(0, 21), key=lambda s_: gap(s_)[0])
print(f"simulation behind Vicon by {lag * DT:.2f} s; then distance median {gap(lag)[0]:.3f} max {gap(lag)[1]:.3f} m; "
      f"without shift while moving: median {gap(0)[0]:.3f} max {gap(0)[1]:.3f} m")
print(f"clip {t_end:.1f} s, follow the gap {C[0][0]:.1f}-{C[-1][0]:.1f} s, Vicon path {L:.2f} m, "
      f"moving {len(moving) * DT:.1f} s, Vicon speed max {max(v for v in v_vic if v):.2f} m/s, "
      f"steering {min(c[2] for c in C):.1f}..{max(c[2] for c in C):.1f} deg, "
      f"sim-Vicon distance median {np.median(dist):.3f} max {max(dist):.3f} m, "
      f"rtf median {np.median([r[1] for r in R]):.2f}, 10-90 % {np.percentile([r[1] for r in R], 10):.2f}-"
      f"{np.percentile([r[1] for r in R], 90):.2f}, "
      f"walls {len(walls)} points")
vm = [v_vic[k_] for k_ in range(N) if v_vic[k_] is not None and C[0][0] + 1.5 <= grid_t[k_] <= C[-1][0]]
dev = [(gap_k, math.hypot(car_sim[gap_k][0] - car_vic[gap_k - lag][0], car_sim[gap_k][1] - car_vic[gap_k - lag][1]))
       for gap_k in moving if gap_k >= lag and car_sim[gap_k] and car_vic[gap_k - lag]]
kmax = max(dev, key=lambda d: d[1])
print(f"Vicon speed while driving: median {np.median(vm):.2f}, p90 {np.percentile(vm, 90):.2f}; largest sim offset "
      f"{kmax[1]:.2f} m at {grid_t[kmax[0]]:.2f} s, offsets > 10 cm for {sum(d > 0.1 for _, d in dev) * DT:.2f} s; "
      f"walls x {walls[:, 0].min():.2f}..{walls[:, 0].max():.2f} y {walls[:, 1].min():.2f}..{walls[:, 1].max():.2f}")
print("written", name + ".rrd/.mp4/-frames.json/-poster.jpg to", outdir)
