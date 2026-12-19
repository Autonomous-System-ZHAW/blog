"""Prepare a drive from a rosbag (MCAP) for make-rerun.py: filtered data (JSON), video and poster.

    python -m venv venv && venv/bin/pip install mcap mcap-ros2-support   (ffmpeg must be installed)
    venv/bin/python make-replay.py <bag.mcap> <build folder> [name] [poster second]

Writes <name>.json, <name>.mp4 (720p, from /camera/video) and <name>-poster.jpg into the build folder.
Everything is put into the World frame (World->map from /mocap/tf_static, World->odom from /tf_static).
The time 0 is the first camera frame.
"""
import bisect, json, math, os, subprocess, sys, tempfile
from mcap.reader import make_reader
from mcap_ros2.decoder import DecoderFactory

bag, outdir = sys.argv[1], sys.argv[2]
name = sys.argv[3] if len(sys.argv) > 3 else "drive"
poster_s = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0  # poster = frame at the start, where the replay begins
DT, FPS = 0.05, 25


def yaw(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def qrot(q, v):
    vx, vy, vz = v
    tx, ty, tz = 2 * (q.y * vz - q.z * vy), 2 * (q.z * vx - q.x * vz), 2 * (q.x * vy - q.y * vx)
    return (vx + q.w * tx + (q.y * tz - q.z * ty), vy + q.w * ty + (q.z * tx - q.x * tz), vz + q.w * tz + (q.x * ty - q.y * tx))


cam, vic, loc, cmd, cur, wp, tfs = [], [], [], [], [], [], {}
h264 = tempfile.NamedTemporaryFile(suffix=".h264", delete=False)
topics = ["/camera/video", "/vicon/athena/athena", "/localization/odom", "/ackermann_cmd",
          "/debug/waypoints", "/debug/current_waypoint", "/mocap/tf_static", "/tf_static"]
with open(bag, "rb") as f:
    for _, ch, m, d in make_reader(f, decoder_factories=[DecoderFactory()]).iter_decoded_messages(topics=topics):
        t, tp = m.log_time, ch.topic
        if tp == "/camera/video":
            h264.write(bytes(d.data)); cam.append(t)
        elif tp == "/vicon/athena/athena":
            st = d.header.stamp.sec * 10**9 + d.header.stamp.nanosec  # Vicon's own stamp: less jitter than log time
            vic.append((t, d.pose.position.x, d.pose.position.y, qrot(d.pose.orientation, (1, 0, 0)), st))
        elif tp == "/localization/odom":
            p = d.pose.pose.position; loc.append((t, p.x, p.y, d.twist.twist.linear.x))
        elif tp == "/ackermann_cmd":
            cmd.append((t, d.drive.speed, d.drive.steering_angle))
        elif tp == "/debug/waypoints":
            wp = [(p.x, p.y) for p in d.points]
        elif tp == "/debug/current_waypoint":
            cur.append((t, d.points[0].x, d.points[0].y))
        else:
            for tr in d.transforms:
                tfs[(tr.header.frame_id, tr.child_frame_id)] = tr.transform
h264.close()

t0 = cam[0]
T = lambda t: (t - t0) / 1e9


def planar(key):
    tr = tfs[key]; return 2 * math.atan2(tr.rotation.z, tr.rotation.w), (tr.translation.x, tr.translation.y)


def apply(a, o, x, y):
    c, s = math.cos(a), math.sin(a); return o[0] + c * x - s * y, o[1] + s * x + c * y


a_m, o_m = planar(("World", "map"))
a_o, o_o = planar(("World", "odom"))
# Vicon glitches: drop samples that would need more than 3 m/s from the last good one (a few cm of slack,
# at most 10 cm); after 0.3 s of rejects, trust the new position again.
good, dropped, resets = [vic[0]], 0, []
for p in vic[1:]:
    q_ = good[-1]; dt = (p[4] - q_[4]) / 1e9
    if math.hypot(p[1] - q_[1], p[2] - q_[2]) <= min(0.02 + 3.0 * dt, 0.1):
        good.append(p)
    elif dt > 0.3:
        resets.append(len(good)); good.append(p)  # position jumped and stayed: no speed across this point
    else:
        dropped += 1
vic = good
print("Vicon samples dropped as glitches:", dropped, "- jumps kept:", len(resets))
off = sorted(t - st for t, *_, st in vic)[len(vic) // 2]  # median offset: Vicon stamps on the log clock
V = [(T(st + off), *apply(a_m, o_m, x, y), math.atan2(ax[1], ax[0]) + a_m) for t, x, y, ax, st in vic]
L = [(T(t), *apply(a_o, o_o, x, y), v) for t, x, y, v in loc]
CM = [(T(t), s, st) for t, s, st in cmd]
CU = [(T(t), x, y) for t, x, y in cur]

vt = [p[0] for p in V]


def vspeed(i):  # ground-truth speed from Vicon, central difference over 0.2 s
    j0 = max(0, bisect.bisect_left(vt, vt[i] - 0.1)); j1 = min(len(V) - 1, bisect.bisect_left(vt, vt[i] + 0.1))
    if any(j0 < j <= j1 for j in resets):
        return None
    dt = V[j1][0] - V[j0][0]
    return math.hypot(V[j1][1] - V[j0][1], V[j1][2] - V[j0][2]) / dt if dt > 0 else 0.0


def median9(a, i):
    w = sorted(v for v in a[max(0, i - 4):i + 5] if v is not None)
    return w[len(w) // 2] if w and a[i] is not None else None


sp = [vspeed(i) for i in range(len(V))]
VS = [(V[i][0], median9(sp, i)) for i in range(len(V))]
N = int(T(cam[-1]) / DT) + 1
t_end = CM[-1][0]


def grid(series, stop=None):  # last sample at or before each grid time
    ts = [s[0] for s in series]; out = []
    for k in range(N):
        i = bisect.bisect_right(ts, k * DT) - 1
        out.append(series[i] if i >= 0 and (stop is None or k * DT <= stop) else None)
    return out


r = lambda x, n=3: None if x is None else round(x, n)
col = lambda g, j, f=lambda v: v, n=3: [r(f(p[j]), n) if p else None for p in g]
gV, gL, gC, gU, gS = grid(V), grid(L), grid(CM, t_end + 0.2), grid(CU, t_end + 0.2), grid(VS)

# direction that points up in the camera image, as a World angle (for the top view)
q = tfs[("map", "camera")].rotation
up = qrot(q, (0, -1, 0))

out = {
    "dt": DT, "fps": FPS, "t_mpc": [round(CM[0][0], 2), round(t_end, 2)],
    "up": round(math.atan2(up[1], up[0]) + a_m, 4),
    "frame_t": [round(T(t), 3) for t in cam],
    "ref": [[r(x), r(y)] for x, y in wp[::2]],
    "vx": col(gV, 1), "vy": col(gV, 2), "vh": col(gV, 3),
    "lx": col(gL, 1), "ly": col(gL, 2),
    "v_gt": col(gS, 1), "v_loc": col(gL, 3), "v_cmd": col(gC, 1),
    "steer": col(gC, 2, math.degrees, 2),
    "wx": col(gU, 1), "wy": col(gU, 2),
}
os.makedirs(outdir, exist_ok=True)
with open(os.path.join(outdir, name + ".json"), "w") as f:
    json.dump(out, f, separators=(",", ":"))

mp4 = os.path.join(outdir, name + ".mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-r", str(FPS), "-i", h264.name, "-vf", "scale=1280:-2",
                "-c:v", "libx264", "-preset", "slow", "-crf", "30", "-g", str(2 * FPS),  # keyframe every 2 s: quick seeking
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "-an", mp4], check=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(poster_s), "-i", mp4, "-frames:v", "1", "-q:v", "4",
                os.path.join(outdir, name + "-poster.jpg")], check=True)
os.unlink(h264.name)
print("written", name + ".json/.mp4/-poster.jpg to", outdir)
