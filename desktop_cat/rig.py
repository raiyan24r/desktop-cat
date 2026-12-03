"""Gizmo's 3D pixel rig.

The kitten is a handful of 3D shapes (ellipsoids, sphere-chain tubes for legs
and tail, triangle cones for ears) in cat-local space:
    x = forward, y = up, z = the cat's right side, units = art pixels,
    origin on the ground under the body.
For each of the 6 views the shapes are ray-cast orthographically onto the
48x48 grid, coloured from markings defined on the body itself (so socks,
stripes and asymmetric marks stay put from every angle), cel-shaded from the
surface normal, outlined, then finished with the approved face stamps.
"""
import math

from .pixelart import W, H

CX, GROUND = 24.0, 46.0


# ------------------------------------------------------------------ vectors
def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    L = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / L, a[1] / L, a[2] / L)


def lerp3(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def rot_matrix(yaw=0.0, pitch=0.0, roll=0.0):
    """Axes (ax, ay, az) of a frame rotated by yaw (about y, +turns toward the
    cat's left... i.e. +x toward -z), pitch (about z, + raises the front) and
    roll (about x, + tips the top toward the cat's right)."""
    def apply(v):
        x, y, z = v
        # roll about x
        c, s = math.cos(roll), math.sin(roll)
        y, z = y * c - z * s, y * s + z * c
        # pitch about z
        c, s = math.cos(pitch), math.sin(pitch)
        x, y = x * c - y * s, x * s + y * c
        # yaw about y
        c, s = math.cos(yaw), math.sin(yaw)
        x, z = x * c + z * s, -x * s + z * c
        return (x, y, z)
    return (apply((1, 0, 0)), apply((0, 1, 0)), apply((0, 0, 1)))


def to_frame(axes, origin, v):
    """Local coordinates (in `axes` frame at `origin`) -> cat space."""
    ax, ay, az = axes
    return add(origin, add(add(mul(ax, v[0]), mul(ay, v[1])), mul(az, v[2])))


def from_frame(axes, origin, p):
    d = sub(p, origin)
    return (dot(d, axes[0]), dot(d, axes[1]), dot(d, axes[2]))


_S2 = 1 / math.sqrt(2)
VIEWS = {
    #             screen-right R        toward-viewer T
    'right':       ((1, 0, 0),          (0, 0, 1)),
    'front_right': ((_S2, 0, -_S2),     (_S2, 0, _S2)),
    'front':       ((0, 0, -1),         (1, 0, 0)),
    'front_left':  ((-_S2, 0, -_S2),    (_S2, 0, -_S2)),
    'left':        ((-1, 0, 0),         (0, 0, -1)),
    'back':        ((0, 0, 1),          (-1, 0, 0)),
}
UP = (0, 1, 0)
LIGHT = norm((-0.55, 0.75, 0.55))     # camera space: from upper-left, slightly in front


# --------------------------------------------------------------- primitives
class Ellipsoid:
    def __init__(self, part, center, radii, axes, matf, group=None, far=False):
        self.part, self.c, self.r, self.axes, self.matf = part, center, radii, axes, matf
        self.group = group or part
        self.far = far

    def raster(self, buf, R, T):
        c = self.c
        cu, cv = dot(c, R), dot(c, UP)
        rmax = max(self.r)
        qd = [dot(T, a) / r for a, r in zip(self.axes, self.r)]
        A = qd[0] ** 2 + qd[1] ** 2 + qd[2] ** 2
        for py in range(max(0, int(GROUND - cv - rmax) - 1), min(H, int(GROUND - cv + rmax) + 2)):
            v = GROUND - (py + 0.5)
            for px in range(max(0, int(CX + cu - rmax) - 1), min(W, int(CX + cu + rmax) + 2)):
                u = px + 0.5 - CX
                P0 = sub(add(mul(R, u), mul(UP, v)), c)
                q0 = [dot(P0, a) / r for a, r in zip(self.axes, self.r)]
                B = 2 * (q0[0] * qd[0] + q0[1] * qd[1] + q0[2] * qd[2])
                C = q0[0] ** 2 + q0[1] ** 2 + q0[2] ** 2 - 1
                disc = B * B - 4 * A * C
                if disc < 0:
                    continue
                d = (-B + math.sqrt(disc)) / (2 * A)
                if d <= buf.depth[py][px]:
                    continue
                q = (q0[0] + d * qd[0], q0[1] + d * qd[1], q0[2] + d * qd[2])
                n = norm(add(add(mul(self.axes[0], q[0] / self.r[0]), mul(self.axes[1], q[1] / self.r[1])),
                             mul(self.axes[2], q[2] / self.r[2])))
                p = add(add(mul(R, u), mul(UP, v)), mul(T, d))
                buf.write(px, py, d, self, self.matf(p, q), n)


class Tube:
    """A chain of spheres along a polyline/bezier: legs and tail."""

    def __init__(self, part, pts, r0, r1, matf, group=None, far=False, step=0.45):
        self.part, self.matf = part, matf
        self.group = group or part
        self.far = far
        L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        n = max(2, int(L / step))
        self.spheres = []
        for i in range(n + 1):
            t = i / n
            self.spheres.append((_path(pts, t), r0 + (r1 - r0) * t, t))

    def raster(self, buf, R, T):
        for s, r, t in self.spheres:
            su, sv, sd = dot(s, R), dot(s, UP), dot(s, T)
            for py in range(max(0, int(GROUND - sv - r) - 1), min(H, int(GROUND - sv + r) + 2)):
                v = GROUND - (py + 0.5)
                dv = v - sv
                for px in range(max(0, int(CX + su - r) - 1), min(W, int(CX + su + r) + 2)):
                    du = px + 0.5 - CX - su
                    k = r * r - du * du - dv * dv
                    if k < 0:
                        continue
                    dz = math.sqrt(k)
                    d = sd + dz
                    if d <= buf.depth[py][px]:
                        continue
                    n = add(add(mul(R, du / r), mul(UP, dv / r)), mul(T, dz / r))
                    p = add(add(mul(R, px + 0.5 - CX), mul(UP, v)), mul(T, d))
                    buf.write(px, py, d, self, self.matf(p, t), n)


class Tri:
    def __init__(self, part, a, b, c, matf, group=None, far=False, outward=None):
        self.part, self.v, self.matf = part, (a, b, c), matf
        self.group = group or part
        self.far = far
        self.n = norm(_cross(sub(b, a), sub(c, a)))
        if outward is not None and dot(self.n, outward) < 0:
            self.n = mul(self.n, -1)          # make the normal point out of the 'front' side

    def raster(self, buf, R, T):
        P = [(dot(p, R), dot(p, UP), dot(p, T)) for p in self.v]
        (x1, y1, d1), (x2, y2, d2), (x3, y3, d3) = P
        den = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(den) < 1e-6:
            return
        n = self.n if dot(self.n, T) >= 0 else mul(self.n, -1)
        front = dot(self.n, T) >= 0
        us = [p[0] for p in P]
        vs = [p[1] for p in P]
        for py in range(max(0, int(GROUND - max(vs)) - 1), min(H, int(GROUND - min(vs)) + 2)):
            v = GROUND - (py + 0.5)
            for px in range(max(0, int(CX + min(us)) - 1), min(W, int(CX + max(us)) + 2)):
                u = px + 0.5 - CX
                a = ((y2 - y3) * (u - x3) + (x3 - x2) * (v - y3)) / den
                b = ((y3 - y1) * (u - x3) + (x1 - x3) * (v - y3)) / den
                c = 1 - a - b
                if a < 0 or b < 0 or c < 0:
                    continue
                d = a * d1 + b * d2 + c * d3 + 0.01
                if d <= buf.depth[py][px]:
                    continue
                buf.write(px, py, d, self, self.matf((a, b, c), front), n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _path(pts, t):
    if len(pts) == 4:
        u = 1 - t
        return add(add(mul(pts[0], u ** 3), mul(pts[1], 3 * u * u * t)),
                   add(mul(pts[2], 3 * u * t * t), mul(pts[3], t ** 3)))
    seg = t * (len(pts) - 1)
    i = min(int(seg), len(pts) - 2)
    return lerp3(pts[i], pts[i + 1], seg - i)


# ------------------------------------------------------------------- buffer
SHADE = {'O': 'OS', 'OL': 'O', 'OS': 'OSS', 'W': 'WS', 'WS': 'WSS', 'ST': 'ST2', 'IE': 'IES'}
LIGHTEN = {'O': 'OL'}
for _k in ('CB', 'CU', 'GR', 'YN', 'TR', 'CR', 'FE', 'JB'):
    SHADE.update({_k: _k + 'S', _k + 'S': _k + 'SS', _k + 'L': _k})
    LIGHTEN[_k] = _k + 'L'


class Buffer:
    def __init__(self):
        self.depth = [[-1e9] * W for _ in range(H)]
        self.prim = [[None] * W for _ in range(H)]
        self.mat = [[None] * W for _ in range(H)]
        self.n = [[None] * W for _ in range(H)]

    def write(self, px, py, d, prim, mat, n):
        if mat is None:
            return
        self.depth[py][px] = d
        self.prim[py][px] = prim
        self.mat[py][px] = mat
        self.n[py][px] = n

    def finish(self, R, T, body_depth):
        out = [[None] * W for _ in range(H)]
        for y in range(H):
            for x in range(W):
                pr = self.prim[y][x]
                if pr is None:
                    continue
                m = self.mat[y][x]
                if m in ('PK', 'BE', 'K', 'L'):
                    out[y][x] = m
                    continue
                n = self.n[y][x]
                nc = (dot(n, R), dot(n, UP), dot(n, T))
                lam = dot(nc, LIGHT)
                if pr.far:
                    m = SHADE.get(m, m)
                    if lam < 0.1:
                        m = SHADE.get(m, m)
                elif lam < 0.12:
                    m = SHADE.get(m, m)
                elif lam > 0.83 and m in LIGHTEN:
                    m = LIGHTEN[m]
                out[y][x] = m
        # inner lines: a nearer, different group (or a big depth jump) next door
        for y in range(H):
            for x in range(W):
                pr = self.prim[y][x]
                if pr is None:
                    continue
                d = self.depth[y][x]
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if 0 <= nx < W and 0 <= ny < H:
                        q = self.prim[ny][nx]
                        if q is None:
                            continue
                        dd = self.depth[ny][nx] - d
                        if (q.group != pr.group and dd > 1.3) or dd > 4.0:
                            out[y][x] = 'L'
                            break
        res = [row[:] for row in out]
        for y in range(H):
            for x in range(W):
                if out[y][x] is None:
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < W and 0 <= ny < H and out[ny][nx] is not None:
                            res[y][x] = 'K'
                            break
        return res


def project(p, R):
    return CX + dot(p, R), GROUND - p[1]
