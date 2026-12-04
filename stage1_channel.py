#!/usr/bin/env python3
"""Stage 1: neck seat for a 59x8 mm LED puck, cable tunnel out the back."""

import struct
from collections import deque
from pathlib import Path

import manifold3d
import numpy as np
import pymeshfix

BODY_IN = Path("/Volumes/T7/3d_lamp/print/02_body.stl")
SHADE_IN = Path("/Volumes/T7/3d_lamp/print/03_shade.stl")
BODY_OUT = Path("/Volumes/T7/3d_lamp/print/02_body_channel.stl")
SHADE_OUT = Path("/Volumes/T7/3d_lamp/print/03_shade_opening.stl")

# Kit 001 puck is 59.4 mm across and 8 mm tall. The shade mouth opens to 62 mm
# so the puck sits on the neck and the head lowers over it.
SHADE_HOLE_R = 32.2
CHANNEL_R = 1.6  # 3.2 mm. The hips are too narrow for a thicker tunnel.


def load_tris(path):
    data = path.read_bytes()
    n = struct.unpack_from("<I", data, 80)[0]
    dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(data, dtype=dt, count=n, offset=84)["v"].astype(np.float64)


def weld(tris):
    v = np.ascontiguousarray(tris.reshape(-1, 3), np.float32)
    key = v.view(np.dtype((np.void, 12))).ravel()
    uniq, inv = np.unique(key, return_inverse=True)
    verts = uniq.view(np.float32).reshape(-1, 3)
    faces = inv.reshape(-1, 3).astype(np.uint32)
    return verts, faces


def write_stl(path, verts, faces):
    v = np.asarray(verts, np.float64)
    f = np.asarray(faces, np.int32)
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(n, axis=1)
    length[length == 0] = 1
    n = (n / length[:, None]).astype(np.float32)
    floats = np.concatenate((n, tri.reshape(len(f), 9).astype(np.float32)), axis=1)
    dtype = np.dtype(
        {"names": ["f", "a"], "formats": [("<f4", 12), "<u2"], "offsets": [0, 48], "itemsize": 50}
    )
    rec = np.empty(len(f), dtype=dtype)
    rec["f"] = np.ascontiguousarray(floats)
    rec["a"] = 0
    with open(path, "wb") as handle:
        handle.write(b"stage1 channel".ljust(80, b"\0"))
        handle.write(struct.pack("<I", len(f)))
        rec.tofile(handle)


def segments_at(tris, z0):
    z = tris[:, :, 2]
    above = z >= z0
    n = above.sum(1)
    sel = (n > 0) & (n < 3)
    T = tris[sel]
    A = above[sel]
    segs = []
    for ti in range(len(T)):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if bool(A[ti, a]) == bool(A[ti, b]):
                continue
            za, zb = T[ti, a, 2], T[ti, b, 2]
            t = (z0 - za) / (zb - za + 1e-9)
            pts.append((T[ti, a] * (1 - t) + T[ti, b] * t)[:2])
        if len(pts) == 2:
            segs.append(pts)
    return np.asarray(segs) if segs else np.zeros((0, 2, 2))


def inside_point(tris, origin):
    y0, z0 = float(origin[1]), float(origin[2])
    y = tris[:, :, 1]
    z = tris[:, :, 2]
    hit = (
        (y.min(1) <= y0)
        & (y.max(1) >= y0)
        & (z.min(1) <= z0)
        & (z.max(1) >= z0)
        & (tris[:, :, 0].max(1) >= origin[0] - 1)
    )
    T = tris[hit]
    if len(T) == 0:
        return False
    p0, p1, p2 = T[:, 0], T[:, 1], T[:, 2]
    e1 = p1 - p0
    e2 = p2 - p0
    pvec = np.cross(np.array([1.0, 0.0, 0.0]), e2)
    det = np.einsum("ij,ij->i", e1, pvec)
    ok = np.abs(det) > 1e-9
    inv = np.zeros_like(det)
    inv[ok] = 1.0 / det[ok]
    tvec = np.asarray(origin, float) - p0
    u = np.einsum("ij,ij->i", tvec, pvec) * inv
    qvec = np.cross(tvec, e1)
    v = qvec[:, 0] * inv
    tt = np.einsum("ij,ij->i", e2, qvec) * inv
    cross = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (tt > 0.15)
    return int(cross.sum()) % 2 == 1


def clear_of_wall(tris, point, radius):
    if not inside_point(tris, point):
        return False
    offsets = [
        (radius, 0, 0),
        (-radius, 0, 0),
        (0, radius, 0),
        (0, -radius, 0),
        (0, 0, radius),
        (0, 0, -radius),
    ]
    return all(inside_point(tris, np.asarray(point) + np.array(o)) for o in offsets)


def guided_path(tris, neck):
    """Stay inside the torso, then bend out the rear surface."""
    path = [np.array([neck[0], neck[1], 136.0])]
    z = 128.0
    while z >= 52:
        path.append(np.array([neck[0], neck[1], z]))
        z -= 8.0
    cur = path[-1].copy()
    target = np.array([neck[0], -52.0, 31.0])
    for _ in range(50):
        if np.linalg.norm(target - cur) < 5:
            break
        direction = target - cur
        direction /= np.linalg.norm(direction)
        moved = False
        for scale, nudge in (
            (4.0, (0, 0, 0)),
            (3.0, (0, 0, 4)),
            (3.0, (0, 0, -3)),
            (3.0, (4, 0, 0)),
            (3.0, (-4, 0, 0)),
            (2.0, (0, 3, 2)),
        ):
            nxt = cur + direction * scale + np.array(nudge, float)
            if clear_of_wall(tris, nxt, CHANNEL_R):
                cur = nxt
                path.append(cur.copy())
                moved = True
                break
        if not moved:
            break
    out = cur.copy()
    out[1] -= 10
    path.append(out)
    return path


def interior_path(tris, neck_xy):
    """Voxel path from the neck down and out the rear surface."""
    res = 2.5
    xs = np.arange(-18, 28, res)
    ys = np.arange(-56, 24, res)
    zs = np.arange(24, 132, 3.0)
    inside = np.zeros((len(zs), len(ys), len(xs)), np.uint8)
    for iz, z0 in enumerate(zs):
        S = segments_at(tris, z0)
        if len(S) == 0:
            continue
        for iy, y in enumerate(ys):
            y1, y2 = S[:, 0, 1], S[:, 1, 1]
            hit = ((y1 <= y) & (y2 > y)) | ((y2 <= y) & (y1 > y))
            if not np.any(hit):
                continue
            ss = S[hit]
            t = (y - ss[:, 0, 1]) / (ss[:, 1, 1] - ss[:, 0, 1] + 1e-12)
            x = np.sort(ss[:, 0, 0] + t * (ss[:, 1, 0] - ss[:, 0, 0]))
            col = np.zeros(len(xs), np.uint8)
            for k in range(0, len(x) - 1, 2):
                ia = np.searchsorted(xs, x[k])
                ib = np.searchsorted(xs, x[k + 1])
                col[ia:ib] = 1
            inside[iz, iy] = col
    nx = int(np.argmin(np.abs(xs - neck_xy[0])))
    ny = int(np.argmin(np.abs(ys - neck_xy[1])))
    nz = int(np.argmin(np.abs(zs - 126)))
    if not inside[nz, ny, nx]:
        raise RuntimeError("neck voxel is not inside the body")
    parent = np.full(inside.shape + (3,), -1, np.int16)
    dist = np.full(inside.shape, 10**9, np.int32)
    q = deque([(nz, ny, nx)])
    dist[nz, ny, nx] = 0
    while q:
        z, y, x = q.popleft()
        for dz, dy, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            zz, yy, xx = z + dz, y + dy, x + dx
            if (
                0 <= zz < len(zs)
                and 0 <= yy < len(ys)
                and 0 <= xx < len(xs)
                and inside[zz, yy, xx]
                and dist[zz, yy, xx] > dist[z, y, x] + 1
            ):
                dist[zz, yy, xx] = dist[z, y, x] + 1
                parent[zz, yy, xx] = (z, y, x)
                q.append((zz, yy, xx))
    # Rear exit: furthest-back reachable voxel on the seat of the figure.
    best = None
    for z in range(len(zs)):
        if not (28 <= zs[z] <= 40):
            continue
        for y in range(len(ys)):
            for x in range(len(xs)):
                if dist[z, y, x] >= 10**9:
                    continue
                if abs(xs[x] - neck_xy[0]) > 8:
                    continue
                if y == 0 or inside[z, y - 1, x]:
                    continue
                if ys[y] > -30:
                    continue
                score = (ys[y], abs(zs[z] - 34), dist[z, y, x])
                if best is None or score < best[0]:
                    best = (score, (z, y, x))
    if best is None:
        raise RuntimeError("no rear exit found")
    z, y, x = best[1]
    print(f"exit voxel {xs[x]:.1f} {ys[y]:.1f} {zs[z]:.1f}")
    path = []
    while True:
        path.append(np.array([xs[x], ys[y], zs[z]], float))
        pz, py, px = parent[z, y, x]
        if pz < 0:
            break
        z, y, x = int(pz), int(py), int(px)
    path.reverse()
    # Step past the surface so the hole actually breaks out the back.
    exit_pt = path[-1].copy()
    exit_pt[1] -= 8.0
    path.append(exit_pt)
    # And start above the neck cap so the hole breaks out the top.
    start = path[0].copy()
    start[2] = 136.0
    path.insert(0, start)
    return path


def smooth(path):
    pts = [path[0]]
    for p in path[1:]:
        if np.linalg.norm(p - pts[-1]) > 6:
            pts.append(p)
    pts.append(path[-1])
    return pts


def cylinder_between(a, b, radius):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    h = float(np.linalg.norm(d))
    if h < 0.4:
        return None
    direction = d / h
    helper = np.array([1.0, 0.0, 0.0]) if abs(direction[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    x = np.cross(helper, direction)
    x /= np.linalg.norm(x)
    y = np.cross(direction, x)
    mat = np.zeros((3, 4))
    mat[:, 0] = x
    mat[:, 1] = y
    mat[:, 2] = direction
    mat[:, 3] = a
    return manifold3d.Manifold.cylinder(h, radius, circular_segments=16).transform(mat)


def tool_from_path(path, radius):
    parts = []
    for a, b in zip(path, path[1:]):
        piece = cylinder_between(a, b, radius)
        if piece is not None and piece.status() == manifold3d.Error.NoError:
            parts.append(piece)
    # Groove across the neck top so the cable can drop into the hole.
    groove = cylinder_between(
        np.array([4.55, 6.0, 129.4]),
        np.array([4.55, -8.0, 129.4]),
        2.2,
    )
    if groove is not None:
        parts.append(groove)
    tool = parts[0]
    for piece in parts[1:]:
        tool = tool + piece
    return tool


def repair(verts, faces):
    fixer = pymeshfix.MeshFix(np.asarray(verts, np.float64), np.asarray(faces, np.int32))
    fixer.repair(joincomp=True, remove_smallest_components=False)
    return np.asarray(fixer.points, np.float32), np.asarray(fixer.faces, np.uint32)


def to_manifold(verts, faces):
    mesh = manifold3d.Mesh(
        np.ascontiguousarray(np.array(verts), np.float32),
        np.ascontiguousarray(np.array(faces), np.uint32),
    )
    return manifold3d.Manifold(mesh)


def main():
    print("loading body")
    body_tris = load_tris(BODY_IN)
    top = body_tris.reshape(-1, 3)
    top = top[top[:, 2] > top[:, 2].max() - 0.6]
    neck = top.mean(0)
    print(f"neck seat {neck[0]:.2f} {neck[1]:.2f} {neck[2]:.2f}")
    path = [
        np.array(p, float)
        for p in (
            (4.55, 3.20, 136.0),
            (4.55, 3.20, 90.0),
            (4.55, 3.20, 56.0),
            (2.5, 0.5, 48.0),
            (0.0, -4.0, 47.0),
            (-4.0, -8.0, 46.0),
            (-8.0, -10.0, 48.0),
            (-12.0, -14.0, 48.0),
            (-14.0, -16.0, 47.0),
            (-12.0, -18.0, 46.0),
            (-12.0, -20.0, 45.0),
            (-8.0, -26.0, 42.0),
            (-7.2, -28.5, 41.0),
            (-1.0, -48.0, 33.0),
        )
    ]
    print("path")
    for p in path:
        print(f"  {p[0]:6.1f} {p[1]:6.1f} {p[2]:6.1f}")

    print("building cable tool")
    tool = tool_from_path(path, CHANNEL_R)
    print("tool", tool.status(), "tris", tool.num_tri())

    print("repairing body")
    verts, faces = repair(*weld(body_tris))
    print("repaired", len(verts), len(faces))
    print("boolean body")
    body = to_manifold(verts, faces)
    print("body", body.status(), "tris", body.num_tri())
    cut = body - tool
    print("cut", cut.status(), "tris", cut.num_tri())
    if cut.status() != manifold3d.Error.NoError or cut.num_tri() < 1000:
        raise RuntimeError(f"body boolean failed: {cut.status()}")
    out = cut.to_mesh()
    write_stl(BODY_OUT, out.vert_properties, out.tri_verts)
    print("wrote", BODY_OUT)

    print("opening the shade")
    shade_tris = load_tris(SHADE_IN)
    sv, sf = repair(*weld(shade_tris))
    shade = to_manifold(sv, sf)
    print("shade", shade.status(), "tris", shade.num_tri())
    cutter = cylinder_between(
        np.array([neck[0], neck[1], 63.5]),
        np.array([neck[0], neck[1], 76.0]),
        SHADE_HOLE_R,
    )
    opened = shade - cutter
    print("opened", opened.status(), "tris", opened.num_tri())
    if opened.status() != manifold3d.Error.NoError or opened.num_tri() < 1000:
        raise RuntimeError(f"shade boolean failed: {opened.status()}")
    om = opened.to_mesh()
    write_stl(SHADE_OUT, om.vert_properties, om.tri_verts)
    print("wrote", SHADE_OUT)


if __name__ == "__main__":
    main()
