#!/usr/bin/env python3
"""Split the Meshy lamp into base, body, and shade without changing the outer shape."""

import struct
import zipfile
import zlib
from pathlib import Path

import numpy as np

SRC = Path("/Users/oluwaseun/Downloads/Meshy_AI_Luminous_Muse_20261204_generate.3mf")
NPZ = Path("/tmp/muse_mesh.npz")
OUT = Path("/Volumes/T7/3d_lamp/print")

# Cuts sit in the original millimeter mesh, in the gaps between parts.
BASE_CUT = 3.95   # just above the disk, through the two leg roots
SHADE_CUT = 33.90  # in the neck, just under the shade
SCALE = 220.0 / 50.0  # original height is 50 mm; print height is 220 mm
# Wall of the hollow shade, in final millimeters. Outer surface is not moved.
SHADE_WALL_MM = 1.6


def load_mesh():
    if NPZ.exists():
        data = np.load(NPZ)
        return data["v"].astype(np.float64), data["f"].astype(np.int32)
    import re
    raw = zipfile.ZipFile(SRC).read("3D/Objects/object_1.model")
    verts = re.findall(br'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>', raw)
    faces = re.findall(br'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>', raw)
    return np.array(verts, np.float64), np.array(faces, np.int32)


def compact(v, f):
    used = np.unique(f.reshape(-1))
    remap = np.full(len(v), -1, np.int32)
    remap[used] = np.arange(len(used), dtype=np.int32)
    return np.ascontiguousarray(v[used]), np.ascontiguousarray(remap[f])


def drop_degenerate(v, f, eps=1e-12):
    a = v[f[:, 1]] - v[f[:, 0]]
    b = v[f[:, 2]] - v[f[:, 0]]
    cross = np.cross(a, b)
    keep = np.einsum("ij,ij->i", cross, cross) > eps
    return f[keep]


def boundary_loops(v, f, z0, tol=2e-3):
    """Closed loops of the cut. A vertex may be shared by two loops."""
    edges = np.vstack((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges = edges[order]
    uniq, counts = np.unique(edges, axis=0, return_counts=True)
    once = uniq[counts == 1]
    on = (np.abs(v[once[:, 0], 2] - z0) < tol) & (np.abs(v[once[:, 1], 2] - z0) < tol)
    once = once[on]
    outgoing = {}
    for a, b in once:
        outgoing.setdefault(int(a), []).append(int(b))
    unused = {(int(a), int(b)) for a, b in once}
    loops = []
    while unused:
        a, b = unused.pop()
        loop = [a]
        prev, cur = a, b
        while True:
            loop.append(cur)
            if cur == a:
                break
            cands = [n for n in outgoing.get(cur, []) if (cur, n) in unused]
            if not cands:
                break
            if len(cands) == 1 or prev == a and cur == b:
                nxt = cands[0]
            else:
                incoming = v[cur] - v[prev]
                incoming = incoming / (np.linalg.norm(incoming) + 1e-15)
                best, best_dot = cands[0], -2.0
                for n in cands:
                    direction = v[n] - v[cur]
                    direction = direction / (np.linalg.norm(direction) + 1e-15)
                    dot = float(np.dot(incoming, direction))
                    if dot > best_dot:
                        best, best_dot = n, dot
                nxt = best
            unused.remove((cur, nxt))
            prev, cur = cur, nxt
        if loop[-1] == loop[0]:
            loop = loop[:-1]
        if len(loop) >= 3:
            loops.append(loop)
    return loops


def triangulate_ring(pts):
    """Triangulate one ring. pts is CCW, shape (n, 2). Returns index triples."""
    import mapbox_earcut

    ring = np.ascontiguousarray(pts, np.float32)
    # Drop consecutive duplicates, which make the cutter return a short result.
    keep = np.ones(len(ring), dtype=bool)
    delta = np.linalg.norm(np.roll(ring, -1, axis=0) - ring, axis=1)
    # Mark a point for removal when it sits on top of the next one.
    keep[np.roll(delta < 1e-6, 1)] = False
    if keep.sum() >= 3 and keep.sum() != len(ring):
        remap = np.where(keep)[0]
        ring = ring[keep]
    else:
        remap = np.arange(len(ring))
    idx = mapbox_earcut.triangulate_float32(ring, np.array([len(ring)], np.uint32))
    if len(idx) == 0:
        # A reversed or spiked ring still has a usable interior. Flip once.
        idx = mapbox_earcut.triangulate_float32(ring[::-1].copy(), np.array([len(ring)], np.uint32))
        if len(idx):
            idx = (len(ring) - 1) - idx
    if len(idx) % 3 != 0 or len(idx) == 0:
        span = ring.max(0) - ring.min(0)
        area = 0.5 * abs(np.dot(ring[:, 0], np.roll(ring[:, 1], -1)) - np.dot(ring[:, 1], np.roll(ring[:, 0], -1)))
        if area < 0.05 or max(span) < 0.2:
            return []
        raise RuntimeError(
            f"cap failed for a ring of {len(pts)} points, span {span}, area {area:.4f}"
        )
    idx = remap[idx.reshape(-1, 3)]
    return [tuple(int(i) for i in tri) for tri in idx]


def cap_mesh(v, f, z0, outward):
    """Close cut loops. outward +1 means the cap faces +Z."""
    loops = boundary_loops(v, f, z0)
    caps = []
    for loop in loops:
        pts = v[np.array(loop), :2]
        x, y = pts[:, 0], pts[:, 1]
        area = 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
        seq = loop if area >= 0 else list(reversed(loop))
        pts = v[np.array(seq), :2]
        tris = triangulate_ring(pts)
        if outward < 0:
            tris = [(a, c, b) for a, b, c in tris]
        for a, b, c in tris:
            caps.append((seq[a], seq[b], seq[c]))
    if caps:
        f = np.vstack((f, np.array(caps, np.int32)))
    return f, loops


def split_by_z(v, f, z0, cap_lower=True, cap_upper=True):
    above = v[:, 2] >= z0
    fa = above[f]
    n_up = fa.sum(axis=1)
    extra = []
    cache = {}

    def ix(i, j):
        a, b = (i, j) if i < j else (j, i)
        key = (int(a), int(b))
        hit = cache.get(key)
        if hit is not None:
            return hit
        za = float(v[i, 2])
        zb = float(v[j, 2])
        dz = zb - za
        t = 0.0 if abs(dz) < 1e-15 else (z0 - za) / dz
        if t <= 1e-8:
            cache[key] = int(i)
            return int(i)
        if t >= 1.0 - 1e-8:
            cache[key] = int(j)
            return int(j)
        p = (1.0 - t) * v[i] + t * v[j]
        p = p.copy()
        p[2] = z0
        cache[key] = len(v) + len(extra)
        extra.append(p)
        return cache[key]

    lower = []
    upper = []

    def take(poly, bucket):
        if len(poly) == 3:
            bucket.append(poly)
        elif len(poly) == 4:
            bucket.append([poly[0], poly[1], poly[2]])
            bucket.append([poly[0], poly[2], poly[3]])

    whole_lower = f[n_up == 0]
    whole_upper = f[n_up == 3]
    cross_id = np.where((n_up > 0) & (n_up < 3))[0]
    for ti in cross_id:
        tri = (int(f[ti, 0]), int(f[ti, 1]), int(f[ti, 2]))
        up_poly = []
        dn_poly = []
        for k in range(3):
            i = tri[k]
            j = tri[(k + 1) % 3]
            ai = bool(above[i])
            aj = bool(above[j])
            if ai:
                up_poly.append(i)
            else:
                dn_poly.append(i)
            if ai != aj:
                p = ix(i, j)
                up_poly.append(p)
                dn_poly.append(p)
        take(up_poly, upper)
        take(dn_poly, lower)

    vv = v if not extra else np.vstack((v, np.array(extra, np.float64)))
    parts = []
    for whole, split_faces, do_cap, outward in (
        (whole_lower, lower, cap_lower, +1),
        (whole_upper, upper, cap_upper, -1),
    ):
        blocks = []
        if len(whole):
            blocks.append(whole)
        if split_faces:
            blocks.append(np.array(split_faces, np.int32))
        faces = blocks[0] if len(blocks) == 1 else np.vstack(blocks)
        faces = drop_degenerate(vv, faces)
        pv, pf = compact(vv, faces)
        if do_cap:
            pf, loops = cap_mesh(pv, pf, z0, outward)
            pf = drop_degenerate(pv, pf)
            pv, pf = compact(pv, pf)
        else:
            loops = boundary_loops(pv, pf, z0)
        parts.append((pv, pf, loops))
    lower_part, upper_part = parts
    return lower_part, upper_part


def solidify(v, f, thickness):
    """Hollow shade. The outer surface is unchanged and the neck stays open."""
    loops = boundary_loops(v, f, float(v[:, 2].min()), tol=0.05)
    if not loops:
        raise RuntimeError("shade has no open rim")
    loops = sorted(loops, key=len, reverse=True)
    rim = loops[0]
    # Close microscopic cracks so the only opening is the neck.
    extra = []
    for loop in loops[1:]:
        seq = list(reversed(loop))
        for a, b, c in triangulate_ring(v[np.array(seq), :2]):
            extra.append((seq[a], seq[b], seq[c]))
    if extra:
        f = np.vstack((f, np.asarray(extra, np.int32)))
        f = drop_degenerate(v, f)

    a = v[f[:, 1]] - v[f[:, 0]]
    b = v[f[:, 2]] - v[f[:, 0]]
    fn = np.cross(a, b)
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, f[:, k], fn)
    length = np.linalg.norm(vn, axis=1)
    length[length == 0] = 1.0
    vn /= length[:, None]
    radial = np.hypot(v[:, 0], v[:, 1])
    probe = int(np.argmax(radial))
    if np.dot(vn[probe, :2], v[probe, :2]) < 0:
        vn *= -1.0

    inner = v - vn * thickness
    # Keep the inner shell from poking out past the original shade.
    inner[:, 2] = np.clip(inner[:, 2], v[:, 2].min(), v[:, 2].max())
    rim_pts = v[np.array(rim)]
    center = rim_pts.mean(axis=0)
    for i in rim:
        direction = v[i] - center
        direction[2] = 0.0
        norm = np.linalg.norm(direction)
        if norm < 1e-8:
            continue
        inner[i] = v[i]
        inner[i, :2] -= direction[:2] / norm * thickness

    n = len(v)
    vv = np.vstack((v, inner))
    inner_faces = f[:, ::-1] + n
    rim_edges = list(zip(rim, rim[1:] + rim[:1]))
    stitch = [(a, b, b + n) for a, b in rim_edges] + [(a, b + n, a + n) for a, b in rim_edges]
    stitch = np.asarray(stitch, np.int32)
    # The lip faces out through the opening, which is downward before the shade is flipped.
    sn = np.cross(vv[stitch[:, 1]] - vv[stitch[:, 0]], vv[stitch[:, 2]] - vv[stitch[:, 0]])
    if sn[:, 2].mean() > 0:
        stitch = stitch[:, ::-1]
    faces = np.vstack((f, inner_faces, stitch))
    faces = drop_degenerate(vv, faces)
    return compact(vv, faces)


def write_stl(path, v, f):
    f = np.ascontiguousarray(f, np.int32)
    v = np.ascontiguousarray(v, np.float64)
    ntri = len(f)
    tris = v[f]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    length = np.linalg.norm(n, axis=1)
    length[length == 0] = 1.0
    n = (n / length[:, None]).astype(np.float32)
    floats = np.concatenate((n, tris.reshape(ntri, 9).astype(np.float32)), axis=1)
    dtype = np.dtype(
        {"names": ["f", "a"], "formats": [("<f4", 12), "<u2"], "offsets": [0, 48], "itemsize": 50}
    )
    rec = np.empty(ntri, dtype=dtype)
    rec["f"] = np.ascontiguousarray(floats)
    rec["a"] = 0
    with open(path, "wb") as handle:
        handle.write(b"luminous muse".ljust(80, b"\0"))
        handle.write(struct.pack("<I", ntri))
        rec.tofile(handle)


def write_3mf(path, objects):
    """objects: list of (name, vertices, faces) already placed on the bed."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
        " <metadata name=\"Application\">3d_lamp separate</metadata>",
        " <resources>",
    ]
    for i, (name, v, f) in enumerate(objects, start=1):
        lines.append(f'  <object id="{i}" type="model" name="{name}">')
        lines.append("   <mesh>")
        lines.append("    <vertices>")
        for x, y, z in v:
            lines.append(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>')
        lines.append("    </vertices>")
        lines.append("    <triangles>")
        for a, b, c in f:
            lines.append(f'     <triangle v1="{int(a)}" v2="{int(b)}" v3="{int(c)}"/>')
        lines.append("    </triangles>")
        lines.append("   </mesh>")
        lines.append("  </object>")
    lines.append(" </resources>")
    lines.append(" <build>")
    for i in range(1, len(objects) + 1):
        lines.append(f'  <item objectid="{i}"/>')
    lines.append(" </build>")
    lines.append("</model>")
    payload = "\n".join(lines).encode("utf-8")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>""",
        )
        zf.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>""",
        )
        zf.writestr("3D/3dmodel.model", payload)


def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


def raster(parts, path):
    """Side and front splats so the cuts can be checked."""
    width, height = 1100, 780
    img = np.full((height, width, 3), 244, np.uint8)
    colors = {
        "base": np.array([196, 168, 140], np.uint8),
        "body": np.array([232, 214, 196], np.uint8),
        "shade": np.array([240, 196, 120], np.uint8),
    }
    all_v = np.vstack([v for _, v, _ in parts])
    span = max(all_v[:, 0].max() - all_v[:, 0].min(), all_v[:, 2].max() - all_v[:, 2].min())
    span = max(span, 1.0)

    def paint(panel, axis):
        x0, x1 = 40 + panel * 520, 40 + panel * 520 + 480
        y0, y1 = 40, 740
        for name, v, _ in parts:
            sample = v if len(v) < 180000 else v[np.random.default_rng(1).choice(len(v), 180000, replace=False)]
            px = sample[:, axis]
            py = sample[:, 2]
            sx = (px - all_v[:, axis].min()) / span
            sy = (py - all_v[:, 2].min()) / span
            ix = np.clip((x0 + sx * (x1 - x0)).astype(np.int32), 0, width - 1)
            iy = np.clip((y1 - sy * (y1 - y0)).astype(np.int32), 0, height - 1)
            img[iy, ix] = colors[name]

    paint(0, 0)
    paint(1, 1)
    write_png(path, img)


def fill_small_holes(v, f, max_edges=30):
    """Close tiny cracks left on the cut. Real openings are much larger."""
    edges = np.vstack((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    order = np.lexsort((edges[:, 1], edges[:, 0]))
    edges = edges[order]
    uniq, counts = np.unique(edges, axis=0, return_counts=True)
    once = uniq[counts == 1]
    outgoing = {}
    for a, b in once:
        outgoing.setdefault(int(a), []).append(int(b))
    unused = {(int(a), int(b)) for a, b in once}
    caps = []
    while unused:
        a, b = unused.pop()
        loop = [a]
        prev, cur = a, b
        while cur != a:
            loop.append(cur)
            cands = [n for n in outgoing.get(cur, []) if (cur, n) in unused]
            if not cands:
                break
            nxt = cands[0]
            unused.remove((cur, nxt))
            prev, cur = cur, nxt
        if loop[-1] != a or len(loop) < 3 or len(loop) > max_edges:
            continue
        loop = loop[:-1]
        seq = list(reversed(loop))
        tris = triangulate_ring(v[np.array(seq), :2])
        if not tris:
            tris = [(0, i, i + 1) for i in range(1, len(seq) - 1)]
        for i, j, k in tris:
            caps.append((seq[i], seq[j], seq[k]))
    if not caps:
        return f
    faces = np.vstack((f, np.asarray(caps, np.int32)))
    return drop_degenerate(v, faces)


def dedupe_faces(f):
    keyed = np.sort(f, axis=1)
    _, keep = np.unique(keyed, axis=0, return_index=True)
    return f[np.sort(keep)]


def open_edges(f):
    edges = np.vstack((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    edges = np.sort(edges, axis=1)
    key = edges[:, 0].astype(np.int64) << 32 | edges[:, 1].astype(np.int64)
    _, counts = np.unique(key, return_counts=True)
    return int((counts == 1).sum()), int((counts > 2).sum())


def cavity_is_open(v, f, origin):
    """Even-odd ray along +X. True when origin is not inside the plastic."""
    tri = v[f]
    y0, z0 = origin[1], origin[2]
    # Reject triangles whose YZ box misses the ray.
    y = tri[:, :, 1]
    z = tri[:, :, 2]
    hit = (y.min(1) <= y0) & (y.max(1) >= y0) & (z.min(1) <= z0) & (z.max(1) >= z0) & (tri[:, :, 0].max(1) >= origin[0])
    tri = tri[hit]
    if len(tri) == 0:
        return True
    # Barycentric intersection in the YZ plane, then keep crossings in front of origin.
    p0, p1, p2 = tri[:, 0], tri[:, 1], tri[:, 2]
    e1 = p1 - p0
    e2 = p2 - p0
    # ray dir (1,0,0), origin o
    # Solve o + t d = p0 + u e1 + v e2
    o = origin
    dir_x = np.array([1.0, 0.0, 0.0])
    pvec = np.cross(dir_x, e2)
    det = np.einsum("ij,ij->i", e1, pvec)
    ok = np.abs(det) > 1e-12
    inv = np.zeros_like(det)
    inv[ok] = 1.0 / det[ok]
    tvec = o - p0
    u = np.einsum("ij,ij->i", tvec, pvec) * inv
    qvec = np.cross(tvec, e1)
    vv = np.einsum("j,ij->i", dir_x, qvec) * inv
    tt = np.einsum("ij,ij->i", e2, qvec) * inv
    cross = ok & (u >= 0) & (vv >= 0) & (u + vv <= 1) & (tt > 1e-6)
    return int(cross.sum()) % 2 == 0


def report(name, v, f):
    size = v.max(0) - v.min(0)
    boundary, nonmanifold = open_edges(f)
    print(
        f"{name:8} verts {len(v):8d}  tris {len(f):8d}  "
        f"mm {size[0]:6.1f} x {size[1]:6.1f} x {size[2]:6.1f}  "
        f"open {boundary} nonmanifold {nonmanifold}"
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v, f = load_mesh()
    print(f"source verts {len(v)} tris {len(f)} size {(v.max(0)-v.min(0)).round(2)}")

    (base_v, base_f, base_loops), (upper_v, upper_f, _) = split_by_z(v, f, BASE_CUT)
    print(f"base cut loops {len(base_loops)} sizes {[len(L) for L in base_loops]}")
    (body_v, body_f, body_loops), (shade_v, shade_f, shade_loops) = split_by_z(
        upper_v, upper_f, SHADE_CUT, cap_lower=True, cap_upper=False
    )
    print(f"neck loops body {len(body_loops)} shade {len(shade_loops)} sizes {[len(L) for L in shade_loops]}")

    wall = SHADE_WALL_MM / SCALE
    shade_v, shade_f = solidify(shade_v, shade_f, wall)
    base_v, base_f = compact(base_v, base_f)
    body_v, body_f = compact(body_v, body_f)
    shade_v, shade_f = compact(shade_v, shade_f)
    mouth = np.array([0.81, 0.76, 40.0])
    print(
        f"shade hollowed, wall {SHADE_WALL_MM} mm at print scale, "
        f"cavity open={cavity_is_open(shade_v, shade_f, mouth)}"
    )

    # Assembled check uses the original pose. Print files sit on the bed.
    assembled = [
        ("base", base_v * SCALE, base_f),
        ("body", body_v * SCALE, body_f),
        ("shade", shade_v * SCALE, shade_f),
    ]
    raster(assembled, OUT / "separation_preview.png")

    def bed(v):
        out = v * SCALE
        out[:, 2] -= out[:, 2].min()
        return out

    base_p, body_p = bed(base_v), bed(body_v)
    shade_p = shade_v * SCALE
    # Crown on the bed, LED opening facing up, so the wide shade is supported as it prints.
    shade_p[:, 2] = shade_p[:, 2].max() - shade_p[:, 2]

    write_stl(OUT / "01_base.stl", base_p, base_f)
    write_stl(OUT / "02_body.stl", body_p, body_f)
    write_stl(OUT / "03_shade.stl", shade_p, shade_f)
    report("base", base_p, base_f)
    report("body", body_p, body_f)
    report("shade", shade_p, shade_f)

    def place(v, x, y):
        out = v.copy()
        out[:, 0] += x - (out[:, 0].min() + out[:, 0].max()) / 2
        out[:, 1] += y - (out[:, 1].min() + out[:, 1].max()) / 2
        return out

    # Two fit across a 256 mm X1C plate. Body is the third footprint, so it
    # sits centered and the other two share the front of the plate.
    plate = [
        ("base", place(base_p, 68, 68), base_f),
        ("shade", place(shade_p, 188, 68), shade_f),
        ("body", place(body_p, 128, 190), body_f),
    ]
    for name, pv, pf in plate:
        print(
            f"plate {name:5} x {pv[:,0].min():6.1f}..{pv[:,0].max():6.1f}  "
            f"y {pv[:,1].min():6.1f}..{pv[:,1].max():6.1f}  "
            f"z {pv[:,2].min():5.1f}..{pv[:,2].max():6.1f}"
        )
    write_3mf(OUT / "luminous_muse_parts.3mf", [(n, pv, pf) for n, pv, pf in plate])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
