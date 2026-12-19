"""Athena's CAD model (GLB, Draco-compressed, as on the vehicle page) as one coloured mesh for Rerun.

Used by make-rerun.py in mpc-test/ and ViL-testing/. Needs numpy, DracoPy and fast-simplification.
"""
import json, math, struct
import numpy as np
import DracoPy, fast_simplification


# GLB (glTF Y-up, +Z forward) -> one coloured mesh in the car frame (+X forward, +Z up)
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
