"""Props that can appear inside a sprite next to Gizmo (box, bed, toys, treats).

A pose lists them as pose['props'] = [{'kind': ..., 'pos': (x, y, z), ...}].
Coordinates are cat space (x forward, y up, z cat's right).
"""
import math

from .rig import Ellipsoid, Tri, Tube, rot_matrix, to_frame


def _frac(v):
    return v - math.floor(v)


def _quad(part, a, b, c, d, matf):
    return [Tri(part, a, b, c, matf), Tri(part, a, c, d, matf)]


def box(pos, size=(16.0, 9.0, 14.0), **_):
    """Open-top cardboard box sitting on the ground, centred on pos (x, z)."""
    cx, _, cz = pos
    w, h, d = size[0] / 2, size[1], size[2] / 2

    def wall(bary, front):
        return 'CB'

    def rim_mat(p_y):
        return lambda bary, front: 'CBL'
    x0, x1, z0, z1 = cx - w, cx + w, cz - d, cz + d
    P = lambda x, y, z: (x, y, z)
    prims = []
    for part, (a, b, c, e) in {
        'box_front': (P(x0, 0, z1), P(x1, 0, z1), P(x1, h, z1), P(x0, h, z1)),
        'box_back': (P(x0, 0, z0), P(x1, 0, z0), P(x1, h, z0), P(x0, h, z0)),
        'box_left': (P(x0, 0, z0), P(x0, 0, z1), P(x0, h, z1), P(x0, h, z0)),
        'box_right': (P(x1, 0, z0), P(x1, 0, z1), P(x1, h, z1), P(x1, h, z0)),
    }.items():
        prims += _quad(part, a, b, c, e, wall)
    # rim strips just below the top edge read as the box's lip; tape seam on front/back
    for z in (z0, z1):
        prims += _quad('box_rim', P(x0, h - 0.9, z), P(x1, h - 0.9, z), P(x1, h, z), P(x0, h, z), rim_mat(h))
        prims += _quad('box_tape', P(cx - 1.0, 0.6, z), P(cx + 1.0, 0.6, z), P(cx + 1.0, h - 1.0, z),
                       P(cx - 1.0, h - 1.0, z), lambda b, f: 'CBS')
    for x in (x0, x1):
        prims += _quad('box_rim', P(x, h - 0.9, z0), P(x, h - 0.9, z1), P(x, h, z1), P(x, h, z0), rim_mat(h))
    # little open flaps leaning outward
    prims += _quad('box_flap', P(x0, h, z1), P(x1, h, z1), P(x1, h + 2.2, z1 + 2.6), P(x0, h + 2.2, z1 + 2.6),
                   lambda b, f: 'CBL')
    prims += _quad('box_flap', P(x0, h, z0), P(x1, h, z0), P(x1, h + 2.2, z0 - 2.6), P(x0, h + 2.2, z0 - 2.6),
                   lambda b, f: 'CBL')
    for p in prims:
        p.group = 'prop'
    return prims


def bed(pos, **_):
    cx, _, cz = pos
    ident = rot_matrix()
    prims = [Ellipsoid('bed', (cx, 1.0, cz), (13.0, 1.4, 9.5), ident, lambda p, q: 'CU', group='prop')]
    ring = [(cx + 12.4 * math.cos(a), 2.2, cz + 8.8 * math.sin(a)) for a in
            [i * 2 * math.pi / 28 for i in range(29)]]
    prims.append(Tube('bed_rim', ring, 2.2, 2.2, lambda p, t: 'CUL' if _frac(t * 14) < 0.12 else 'CU',
                      group='prop', step=0.6))
    return prims


def toy_mouse(pos, yaw=0.0, **_):
    ax = rot_matrix(yaw, 0.0, 0.0)
    prims = [Ellipsoid('mouse', pos, (2.6, 1.7, 1.7), ax, lambda p, q: 'GRL' if q[0] > 0.7 else 'GR', group='prop')]
    for s in (1, -1):
        prims.append(Ellipsoid('mouse_ear', to_frame(ax, pos, (1.0, 1.4, 0.9 * s)), (0.7, 0.8, 0.5), ax,
                               lambda p, q: 'IE', group='prop'))
    tail = [to_frame(ax, pos, v) for v in ((-2.4, 0.0, 0.0), (-4.0, 0.6, 0.6), (-5.4, -0.4, 1.0))]
    prims.append(Tube('mouse_tail', tail, 0.45, 0.4, lambda p, t: 'IE', group='prop'))
    return prims


def yarn(pos, r=3.2, spin=0.0, strand=True, **_):
    def m(p, q):
        return 'YNS' if _frac((q[0] * 1.4 + q[1] * 0.9) * 2.2 + spin) < 0.22 else 'YN'
    prims = [Ellipsoid('yarn', pos, (r, r, r), rot_matrix(spin, 0.0, 0.0), m, group='prop')]
    if strand:
        x, y, z = pos
        prims.append(Tube('yarn_strand', [(x - r * 0.6, y - r * 0.7, z + 1), (x - r * 1.6, 0.6, z + 2.0),
                                          (x - r * 2.6, 0.5, z + 1.2)], 0.45, 0.45, lambda p, t: 'YN', group='prop'))
    return prims


def tangle(pos, **_):
    """Loose yarn loops wrapped around the kitten."""
    x, y, z = pos
    loops = []
    for i, (cy, tilt) in enumerate(((y + 1.0, 0.4), (y + 4.0, -0.5), (y + 7.0, 0.3))):
        pts = [(x + 5.0 * math.cos(a) + 1.0 * i, cy + tilt * math.cos(a) * 3.0, z + 7.2 * math.sin(a))
               for a in [k * 2 * math.pi / 20 for k in range(21)]]
        loops.append(Tube('tangle', pts, 0.45, 0.45, lambda p, t: 'YN', group='prop', step=0.5))
    return loops + yarn((x + 7.0, 3.2, z + 5.0), strand=False)


def treat(pos, **_):
    return [Ellipsoid('treat', pos, (2.3, 1.4, 1.4), rot_matrix(), lambda p, q: 'TRL' if q[1] > 0.4 else 'TR',
                      group='prop')]


def kibble(pos, n=5, spread=3.0, seed=1, **_):
    import random
    rnd = random.Random(seed)
    x, y, z = pos
    return [Ellipsoid('kibble', (x + rnd.uniform(-spread, spread), y, z + rnd.uniform(-spread, spread)),
                      (1.1, 0.9, 1.1), rot_matrix(), lambda p, q: 'TRL' if q[1] > 0.3 else 'TR', group='prop')
            for _ in range(n)]


def creamy(pos, angle=0.4, **_):
    x, y, z = pos
    end = (x + 5.5 * math.cos(angle), y + 5.5 * math.sin(angle), z)
    return [Tube('creamy', [(x, y, z), end], 0.95, 1.05, lambda p, t: 'CRL' if t < 0.12 else 'CR', group='prop')]


def feather(pos, **_):
    x, y, z = pos
    stick = Tube('wand', [(x, y, z), (x + 3.0, y + 9.0, z)], 0.35, 0.35, lambda p, t: 'TRS', group='prop')
    f = Ellipsoid('feather', (x - 0.6, y - 1.6, z), (1.0, 2.4, 0.6), rot_matrix(0.0, 0.3, 0.0),
                  lambda p, q: 'FEL' if q[0] > 0.3 else 'FE', group='prop')
    return [stick, f]


def jingle(pos, **_):
    return [Ellipsoid('jingle', pos, (2.0, 2.0, 2.0), rot_matrix(),
                      lambda p, q: 'K' if abs(q[1]) < 0.12 and q[0] > 0 else 'JB', group='prop')]


BUILDERS = dict(box=box, bed=bed, mouse=toy_mouse, yarn=yarn, tangle=tangle, treat=treat,
                kibble=kibble, creamy=creamy, feather=feather, jingle=jingle)


def build_props(specs):
    prims = []
    for spec in specs or ():
        spec = dict(spec)
        prims += BUILDERS[spec.pop('kind')](**spec)
    return prims


def bowl(pos, fill=1.0, tipped=False, **_):
    """Food bowl. fill 0..1; tipped = knocked on its side with kibble scattered."""
    x, y, z = pos
    ident = rot_matrix()
    if tipped:
        ax = rot_matrix(0.0, 0.0, 1.2)
        prims = [Ellipsoid('bowl', (x, 3.2, z - 1.0), (5.6, 2.6, 5.6), ax, lambda p, q: 'CUS' if q[1] > 0.6 else 'CU',
                           group='prop')]
        prims += kibble((x + 1.0, 0.9, z + 5.0), n=7, spread=4.5, seed=11)
        return prims
    prims = [Ellipsoid('bowl', (x, 1.9, z), (6.4, 2.2, 6.4), ident,
                       lambda p, q: 'CUL' if q[1] > 0.55 else 'CU', group='prop')]
    ring = [(x + 5.8 * math.cos(a), 3.4, z + 5.8 * math.sin(a)) for a in [i * 2 * math.pi / 24 for i in range(25)]]
    prims.append(Tube('bowl_rim', ring, 0.9, 0.9, lambda p, t: 'CUL', group='prop', step=0.5))
    if fill > 0.02:
        prims.append(Ellipsoid('food', (x, 3.4, z), (4.8, 1.0 + 1.6 * fill, 4.8), ident,
                               lambda p, q: 'TRL' if (int((q[0] + 2) * 4) + int((q[2] + 2) * 4)) % 3 == 0 else 'TR',
                               group='prop'))
    return prims


def chicken(pos, **_):
    return [Ellipsoid('chicken', pos, (1.8, 1.6, 1.6), rot_matrix(0.3, 0.2, 0.0),
                      lambda p, q: 'WS' if q[1] > 0.3 else 'TRL', group='prop')]


def catnip(pos, **_):
    return [Ellipsoid('catnip', pos, (2.0, 1.0, 2.0), rot_matrix(),
                      lambda p, q: 'FEL' if (int((q[0] + 1) * 3) + int((q[2] + 1) * 3)) % 2 else 'FE', group='prop')]


BUILDERS.update(bowl=bowl, chicken=chicken, catnip=catnip)


def render_props(specs, view='front_right'):
    """Render props alone into a 48x48 palette grid (for the prop windows)."""
    from .rig import Buffer, VIEWS
    R, T = VIEWS[view]
    buf = Buffer()
    for p in build_props(specs):
        p.raster(buf, R, T)
    return buf.finish(R, T, 0.0)
