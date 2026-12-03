"""Gizmo as a posable 3D-pixel model. `render(pose, view)` -> 48x48 palette grid.

A pose is a dict (see `base_pose`). Everything is in cat space:
x forward, y up, z = cat's right, art-pixel units, origin on the ground.
"""
import math

from . import rig
from .rig import (Buffer, Ellipsoid, Tri, Tube, add, dot, from_frame, mul, norm, rot_matrix,
                  sub, to_frame)
from .pixelart import stamp, W, H

HEAD_R = (6.8, 6.8, 8.3)
BODY_R = (9.6, 5.0, 6.4)
LEG_R = 1.65

HIPS = {  # body-local hip offsets
    'fr': (5.6, -0.6, 2.6), 'fl': (5.6, -0.6, -2.6),
    'br': (-6.2, -1.0, 3.0), 'bl': (-6.2, -1.0, -3.0),
}
SOCK = {'fr': 3.4, 'fl': 3.4, 'br': 3.0, 'bl': 3.0}


def base_pose():
    """Standing kitten, matches the approved v2 art."""
    return {
        'body': (-2.6, 8.2, 0.0), 'body_r': BODY_R, 'body_rot': (0.0, 0.0, 0.0),
        'head': (8.4, 17.4, 0.0), 'head_rot': (0.0, 0.0, 0.0),
        'paws': {'fr': (3.4, 1.95, 2.6), 'fl': (3.4, 1.95, -2.6),
                 'br': (-8.8, 1.95, 3.0), 'bl': (-8.8, 1.95, -3.0)},
        'knees': {},          # optional extra joint per leg (cat space)
        'hidden_legs': (),
        'thighs': 1.0,        # back-thigh size multiplier (0 = none)
        'tail': [(-11.6, 10.2, 0.0), (-15.8, 10.6, 0.6), (-17.4, 14.8, 2.6), (-15.4, 18.4, 3.6)],
        'tail_r': (1.8, 1.35), 'puff': 1.0,
        'ears': (0.0, 0.0),   # flatten amount (cat's right, left) 0..1
        'eyes': 'open', 'look': (0.0, 0.0), 'mouth': None, 'blush': True,
        'tongue': False, 'beans': None,
        'shift': (0.0, 0.0),  # whole-sprite screen shift (art px)
    }


def _frac(v):
    return v - math.floor(v)


# ----------------------------------------------------------------- materials
def _body_mat(p, q):
    x, y, z = q
    if y < -0.42:
        return 'W'
    if x > 0.5 and y < 0.5 and abs(z) < 0.38:
        return 'W'
    if y > -0.15 and x < 0.4 and _frac((x + 1) * 2.4) < 0.2:
        return 'ST'
    return 'O'


def _thigh_mat(p, q):
    if p[1] < 3.0:
        return 'W'
    if q[0] < 0.1 and q[1] > -0.3 and _frac((q[1] + 1) * 1.6) < 0.22:
        return 'ST'
    return 'O'


def _leg_mat(leg, paw):
    sock = SOCK[leg]

    def m(p, t):
        if p[1] < sock:
            if leg == 'fl' and 2.0 < p[1] < 3.0 and p[0] > paw[0] + 0.5:
                return 'O'     # orange toe spot on the cat's left front sock
            return 'W'
        return 'O'
    return m


def _tail_mat(p, t):
    if t > 0.85:
        return 'O'
    return 'ST' if _frac(t * 3.6) > 0.6 else 'O'


def _head_mat(axes, hc):
    def m(p, q):
        h = from_frame(axes, hc, p)
        nx, ny, nz = h[0] / HEAD_R[0], h[1] / HEAD_R[1], h[2] / HEAD_R[2]
        if nx > 0.55 and ny < -0.14:
            return 'W'
        if ny < -0.62 and nx > -0.1:
            return 'W'
        if nx > 0.62 and -0.14 < ny < 0.42 and -0.1 < nz < 0.17:
            return 'W'                                   # blaze, leaning to the cat's right
        if 0.52 < ny < 0.86 and nx > 0.0 and (abs(nz) < 0.055 or abs(abs(nz) - 0.27) < 0.05):
            return 'ST'                                  # forehead "M"
        if nx < -0.15 and ny > 0.25 and (abs(nz) < 0.05 or abs(abs(nz) - 0.28) < 0.045):
            return 'ST'                                  # back of head
        return 'O'
    return m


def _ear_mat(white_tip):
    def m(bary, front_face_visible, face):
        a = bary[0]
        if white_tip and a > 0.7:
            return 'W'
        if face == 'front' and front_face_visible and min(bary) > 0.17:
            return 'W' if (bary[1] > 0.45 and bary[0] < 0.4) else 'IE'
        return 'O'
    return m


# -------------------------------------------------------------------- build
def _ear_tris(side, flat, axes, hc, white_tip, T=None):
    s = 1 if side == 'r' else -1
    A = (-0.6, 11.4, 6.0 * s)
    F1 = (3.0, 5.4, 2.4 * s)
    F2 = (1.2, 2.8, 8.6 * s)
    B = (-4.8, 5.0, 5.2 * s)
    if T is not None:
        # cartoon cheat: the ear nearer the viewer slides forward, the far one back
        k = 0.9 * dot(axes[2], T) * s
        A, F1, F2, B = ((v[0] + k, v[1], v[2]) for v in (A, F1, F2, B))
    if flat:
        Af = (-5.0, 6.8, 10.0 * s)
        A = tuple(a + (b - a) * flat for a, b in zip(A, Af))
    A, F1, F2, B = (to_frame(axes, hc, v) for v in (A, F1, F2, B))
    em = _ear_mat(white_tip)
    part = 'ear_' + side
    return [Tri(part, A, F1, F2, lambda b, f: em(b, f, 'front'), outward=axes[0]),
            Tri(part, A, F1, B, lambda b, f: em(b, f, 'side')),
            Tri(part, A, F2, B, lambda b, f: em(b, f, 'side'))]


def build(pose, T=None):
    prims = []
    bx = rot_matrix(*pose['body_rot'])
    bc = pose['body']
    prims.append(Ellipsoid('body', bc, pose['body_r'], bx, _body_mat))
    if pose['thighs'] > 0:
        k = pose['thighs']
        for leg, s in (('br', 1), ('bl', -1)):
            if leg in pose['hidden_legs']:
                continue
            c = to_frame(bx, bc, (-5.6, -0.4, 3.2 * s))
            prims.append(Ellipsoid('thigh_' + leg, c, (3.8 * k, 4.0 * k, 2.4 * k), bx, _thigh_mat))
    for leg in ('fr', 'fl', 'br', 'bl'):
        if leg in pose['hidden_legs']:
            continue
        hip = pose.get('hips', {}).get(leg) or to_frame(bx, bc, HIPS[leg])
        paw = pose['paws'][leg]
        pts = [hip, pose['knees'][leg], paw] if leg in pose['knees'] else [hip, paw]
        prims.append(Tube('leg_' + leg, pts, LEG_R, LEG_R + 0.15, _leg_mat(leg, paw)))
    tr = pose['tail_r']
    prims.append(Tube('tail', pose['tail'], tr[0] * pose['puff'], tr[1] * pose['puff'], _tail_mat))

    hx = rot_matrix(*pose['head_rot'])
    hc = pose['head']
    hm = _head_mat(hx, hc)
    prims.append(Ellipsoid('head', hc, HEAD_R, hx, hm))
    prims.append(Ellipsoid('muzzle', to_frame(hx, hc, (5.2, -3.3, 0.0)), (2.7, 2.4, 3.9), hx, hm, group='head'))
    prims.append(Ellipsoid('cheeks', to_frame(hx, hc, (-0.4, -3.6, 0.0)), (5.0, 3.6, 9.4), hx, hm, group='head'))
    fr, fl = pose['ears']
    prims += _ear_tris('r', fr, hx, hc, True, T)
    prims += _ear_tris('l', fl, hx, hc, False, T)
    from .props import build_props
    prims += build_props(pose.get('props'))
    return prims, hx, hc, bx, bc


# ---------------------------------------------------------------- features
EYES = {
    # S/G = shines, P = pupil, I = iris, J = dark iris
    'open': {5: ['.KKK.', 'KSSPK', 'KSPPK', 'KIPPK', 'KJIGK', '.KKK.'],
             4: ['.KK.', 'KSPK', 'KSPK', 'KIPK', 'KJGK', '.KK.'],
             'p': ['.KK.', 'KSIK', 'KSPK', 'KPPK', 'KJIK', '.KK.']},
    'wide': {5: ['.KKK.', 'KSPPK', 'KSPPK', 'KPPPK', 'KPPGK', '.KKK.'],
             4: ['.KK.', 'KSPK', 'KPPK', 'KPPK', 'KPGK', '.KK.'],
             'p': ['.KK.', 'KSPK', 'KPPK', 'KPPK', 'KPPK', '.KK.']},
    'half': {5: ['.....', '.....', 'KKKKK', 'KSPPK', 'KJIGK', '.KKK.'],
             4: ['....', '....', 'KKKK', 'KSPK', 'KJGK', '.KK.'],
             'p': ['....', '....', 'KKK.', 'KSPK', 'KJIK', '.KK.']},
    'happy': {5: ['.....', '.....', '.KKK.', 'K...K', '.....', '.....'],
              4: ['....', '....', '.KK.', 'K..K', '....', '....'],
              'p': ['....', '....', '.KK.', 'K..K', '....', '....']},
    'closed': {5: ['.....', '.....', '.....', 'K...K', '.KKK.', '.....'],
               4: ['....', '....', '....', 'K..K', '.KK.', '....'],
               'p': ['....', '....', '....', 'K..K', '.KK.', '....']},
    'angry': {5: ['.....', 'KK...', 'KKKKK', 'KSPPK', 'KJIGK', '.KKK.'],
              4: ['....', 'KK..', 'KKKK', 'KSPK', 'KJGK', '.KK.'],
              'p': ['....', 'K...', 'KKKK', 'KSPK', 'KJIK', '.KK.']},
}
EYE_KEYS = {'S': 'SH', 'G': 'SH', 'P': 'PU', 'I': 'IR', 'J': 'IRS', 'M': 'MO', 'T': 'TO',
            'B': 'BL', 'N': 'PK', 'E': 'IE', 'D': 'WSS'}
OPEN_EYES = ('open', 'wide', 'half', 'angry')


def _surface(v, radii=HEAD_R):
    s = math.sqrt(sum((a / r) ** 2 for a, r in zip(v, radii))) or 1.0
    p = tuple(a / s for a in v)
    n = norm(tuple(a / (r * r) for a, r in zip(p, radii)))
    return p, n


def _visible(buf, px, py, depth, groups=('head',)):
    if not (0 <= px < W and 0 <= py < H):
        return False
    pr = buf.prim[py][px]
    return pr is not None and pr.group in groups and buf.depth[py][px] <= depth + 1.2


def _put(grid, x, y, k, only=None):
    if 0 <= x < W and 0 <= y < H and (only is None or grid[y][x] in only):
        grid[y][x] = k


FUR = ('O', 'OS', 'OL', 'OSS', 'ST', 'ST2', 'W', 'WS', 'WSS')


def _yaw(v, d):
    c, s = math.cos(d), math.sin(d)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def _features(grid, buf, pose, hx, hc, R, T, bx, bc):
    fwd = hx[0]
    side_amt = dot(fwd, R)                 # +1 facing screen-right, -1 screen-left
    mirror = side_amt < -0.15
    profile = abs(side_amt) > 0.85
    ekind = pose['eyes']
    tz = dot(hx[2], T)                     # how much the head's side faces us
    # cartoon cheat for true profile only: slide the eye back onto the cheek
    slide = 15.0 * (1 if tz > 0 else -1) * max(0.0, (abs(tz) - 0.8) / 0.2)
    # cartoon 3/4: features sit as if the head were turned ~25 deg instead of 45
    fy = -0.34 * tz if not profile else 0.0
    eyes = []                              # (center x, center y, width)
    for s in (1, -1):
        p, n = _surface((5.0, -0.5, 4.0 * s))
        cn = norm(add(add(mul(hx[0], n[0]), mul(hx[1], n[1])), mul(hx[2], n[2])))
        f = dot(cn, T)
        if f < 0.12:
            continue
        p, n2 = _surface(_yaw((5.0, -0.5, 4.0 * s + slide), fy))
        if fy:
            f = dot(norm(add(add(mul(hx[0], n2[0]), mul(hx[1], n2[1])), mul(hx[2], n2[2]))), T)
        cp = to_frame(hx, hc, p)
        u, v = rig.project(cp, R)
        px, py = int(u), int(v)
        if not _visible(buf, px, py, dot(cp, T)):
            continue
        st = EYES[ekind]
        if f > 0.78:
            rows, x0, w = st[5], px - 2, 5
        elif f > 0.45:
            rows, x0, w = st[4], px - 2 + (1 if mirror else 0), 4
        else:
            rows, x0, w = st['p'], px - 2 + (1 if mirror else 0), 4
        rows = [r[::-1] for r in rows] if mirror else rows
        stamp(grid, x0, py - 3, rows, False, EYE_KEYS)
        eyes.append((x0, py, w))

    eyes.sort()
    # lash flicks + eyebrow whisker dots on the outer side of each eye
    if ekind in OPEN_EYES:
        for i, (x0, py, w) in enumerate(eyes):
            if len(eyes) == 2:
                outer = -1 if i == 0 else 1
            else:
                outer = 1 if mirror else -1          # profile: back of the eye
            ox = x0 - 1 if outer < 0 else x0 + w
            _put(grid, ox, py - 3, 'K', FUR)
            bx_ = x0 + (0 if outer < 0 else w - 1)
            _put(grid, bx_, py - 5, 'L', FUR)

    # blush
    if pose['blush'] and ekind not in ('angry',):
        for s in (1, -1):
            p, n = _surface(_yaw((5.0, -3.0, 6.2 * s), fy))
            cp = to_frame(hx, hc, p)
            cn = norm(add(add(mul(hx[0], n[0]), mul(hx[1], n[1])), mul(hx[2], n[2])))
            if dot(cn, T) < 0.35:
                continue
            u, v = rig.project(cp, R)
            px, py = int(u), int(v)
            if _visible(buf, px, py, dot(cp, T)) and grid[py][px] not in ('K', 'L'):
                grid[py][px] = 'BL'
                if dot(cn, T) > 0.7 and px + 1 < W and grid[py][px + 1] in ('O', 'OS', 'OL', 'W', 'WS'):
                    grid[py][px + 1] = 'BL'

    # nose + mouth
    if dot(fwd, T) < -0.05:
        return _whiskers(grid, buf, pose, hx, hc, R, T, mirror, profile, fy)
    m = pose['mouth']
    nose3d = to_frame(hx, hc, _yaw((8.0, -2.4, 0.0), fy))
    if profile:
        u, v = rig.project(nose3d, R)
        py = int(v)
        px = None
        if 0 <= py < H:
            xs = range(W - 1, -1, -1) if not mirror else range(W)
            for x in xs:
                pr = buf.prim[py][x]
                if pr is not None and pr.group == 'head':
                    px = x
                    break
        if px is not None:
            d = -1 if mirror else 1               # toward the face
            _put(grid, px, py, 'PK')                # small nose on the muzzle edge
            mx = px - d
            if m in ('open', 'yawn', 'hiss'):
                rows = ['K', 'M', 'K'] if m != 'yawn' else ['K', 'M', 'M', 'K']
                stamp(grid, mx, py + 2, rows, False, EYE_KEYS)
            else:
                _put(grid, mx, py + 2, 'L')
                _put(grid, mx - d, py + 3, 'L', FUR)
                tg = 'out' if pose['tongue'] is True else pose['tongue']
                if tg == 'out':          # tongue poking forward out of the mouth
                    for x, y, k in ((px, py + 2, 'TO'), (px + d, py + 2, 'TO'), (px + d, py + 3, 'K'),
                                    (px, py + 3, 'K'), (px + 2 * d, py + 2, 'K')):
                        _put(grid, x, y, k)
                elif tg == 'lick':       # curling up over the lip toward the nose
                    for x, y, k in ((px + d, py + 1, 'TO'), (px + d, py + 2, 'TO'), (px + 2 * d, py + 1, 'K'),
                                    (px + 2 * d, py + 2, 'K'), (px + d, py, 'K'), (px + d, py + 3, 'K')):
                        _put(grid, x, y, k, (None, 'K', 'L'))
                    _put(grid, px, py + 2, 'TO')
    else:
        # on the face's centre line, so it follows head pitch/roll
        u, v = rig.project(to_frame(hx, hc, _yaw((7.0, -2.8, 0.0), fy)), R)
        nx, ny = int(u), int(v)
        stamp(grid, nx - 1, ny, ['ENN', '.N.'], False, EYE_KEYS)
        if m == 'open':
            stamp(grid, nx - 1, ny + 2, ['KMK', '.K.'], False, EYE_KEYS)
        elif m == 'yawn':
            stamp(grid, nx - 1, ny + 2, ['KMK', 'KTK', '.K.'], False, EYE_KEYS)
        elif m == 'hiss':
            stamp(grid, nx - 2, ny + 2, ['KMMMK', '.KKK.'], False, EYE_KEYS)
        else:
            tg = 'out' if pose['tongue'] is True else pose['tongue']
            if tg == 'out':
                stamp(grid, nx - 2, ny + 2, ['.LKL.', '.KTK.', '.KTK.', '..K..'], False, EYE_KEYS)
            elif tg == 'lick':
                # tongue sweeping up over the lip on the side the head faces
                rows = ['...KK', '.LTTK', '..LK.'] if side_amt >= 0 else ['KK...', 'KTTL.', '.KL..']
                stamp(grid, nx - 2, ny + 1, rows, False, EYE_KEYS)
            else:
                stamp(grid, nx - 2, ny + 2, ['..L..', '.L.L.'], False, EYE_KEYS)
        # whisker-pad freckles
        for dx in (-3, 3):
            _put(grid, nx + dx, ny + 2, 'WSS', ('W', 'WS'))
    return _whiskers(grid, buf, pose, hx, hc, R, T, mirror, profile, fy)


def _whiskers(grid, buf, pose, hx, hc, R, T, mirror, profile, fy=0.0):
    fwd = hx[0]
    # whiskers
    if abs(dot(fwd, R)) > 0.7:
        _profile_whiskers(grid, to_frame(hx, hc, (7.4, -3.8, 0.0)), R, mirror)
    else:
        for s in (1, -1):
            root = to_frame(hx, hc, _yaw((6.6, -3.6, 4.4 * s), fy))
            for tip in ((10.0, -2.6, 10.0 * s), (10.2, -4.9, 9.6 * s)):
                a = rig.project(root, R)
                b = rig.project(to_frame(hx, hc, _yaw(tip, fy)), R)
                _line_on_empty(grid, a, b)

    # toe beans when soles face the viewer
    for leg in ('br', 'bl', 'fr', 'fl'):
        if leg in pose['hidden_legs']:
            continue
        paw = pose['paws'][leg]
        sole = norm(pose['beans'][leg]) if pose['beans'] and leg in pose['beans'] else (-1.0, -0.3, 0.0)
        if pose['beans'] is None and leg in ('fr', 'fl'):
            continue
        if dot(sole, T) > 0.6:
            c = add(paw, mul(sole, 1.9))
            u, v = rig.project(c, R)
            px, py = int(u), int(v)
            if 0 <= py < H:
                for dx in (-1, 1):
                    if 0 <= px + dx < W and grid[py][px + dx] in ('W', 'WS', 'WSS'):
                        grid[py][px + dx] = 'BE'


def _profile_whiskers(grid, root, R, mirror):
    """Two clean strands fanning forward from the muzzle edge (same shape every frame)."""
    u, v = rig.project(root, R)
    y = int(v)
    if not 1 <= y < H - 2:
        return
    step = -1 if mirror else 1
    xs = range(W - 1, -1, -1) if not mirror else range(W)
    edge = None
    for x in xs:
        if grid[y][x] is not None:
            edge = x
            break
    if edge is None:
        return
    for dx, dy in ((1, 0), (2, -1), (3, -1), (1, 1), (2, 1), (3, 2)):
        x, yy = edge + dx * step, y + dy
        if 0 <= x < W and 0 <= yy < H and grid[yy][x] is None:
            grid[yy][x] = 'L'


def _line_on_empty(grid, a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    started = False
    for i in range(n + 1):
        t = i / n
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t)
        if not (0 <= x < W and 0 <= y < H):
            continue
        if grid[y][x] is None:
            grid[y][x] = 'L'
            started = True
        elif started and grid[y][x] != 'L':
            break


# ------------------------------------------------------------------- render
def render(pose, view):
    R, T = rig.VIEWS[view]
    shift = pose.get('shift', (0.0, 0.0))
    if shift != (0.0, 0.0):
        # implement as a world translation along screen axes
        pose = dict(pose)
        off = add(mul(R, shift[0]), mul(rig.UP, -shift[1]))
        pose = _translate(pose, off)
    prims, hx, hc, bx, bc = build(pose, T)
    buf = Buffer()
    for p in prims:
        p.raster(buf, R, T)
    grid = buf.finish(R, T, dot(bc, T))
    _features(grid, buf, pose, hx, hc, R, T, bx, bc)
    return grid


def _translate(pose, off):
    p = dict(pose)
    p['body'] = add(pose['body'], off)
    p['head'] = add(pose['head'], off)
    p['paws'] = {k: add(v, off) for k, v in pose['paws'].items()}
    p['knees'] = {k: add(v, off) for k, v in pose['knees'].items()}
    p['tail'] = [add(v, off) for v in pose['tail']]
    if pose.get('hips'):
        p['hips'] = {k: add(v, off) for k, v in pose['hips'].items()}
    if pose.get('props'):
        p['props'] = [dict(s, pos=add(s['pos'], off)) for s in pose['props']]
    return p
