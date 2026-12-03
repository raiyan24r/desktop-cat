"""Pose families for Gizmo (view-independent; the rig renders any of 6 views).

Every function returns a fresh pose dict; animations tweak these per frame.
"""
import math

from .kitten import base_pose

ALL_LEGS = ('fr', 'fl', 'br', 'bl')


def stand():
    return base_pose()


def sit():
    p = base_pose()
    p.update(body=(-3.8, 8.4, 0.0), body_r=(7.8, 4.9, 6.2), body_rot=(0.0, 1.0, 0.0),
             head=(4.0, 20.6, 0.0), thighs=1.3)
    p['paws'] = {'fr': (2.8, 1.95, 2.3), 'fl': (2.8, 1.95, -2.3),
                 'br': (-0.6, 1.95, 3.9), 'bl': (-0.6, 1.95, -3.9)}
    p['hips'] = {'fr': (1.8, 8.8, 2.3), 'fl': (1.8, 8.8, -2.3)}
    p['thighs'] = 1.15
    p['tail'] = [(-9.0, 2.4, 1.0), (-13.2, 2.1, 5.6), (-2.0, 2.1, 9.2), (7.0, 3.0, 6.4)]
    return p


def loaf():
    p = base_pose()
    p.update(body=(-1.6, 5.4, 0.0), body_r=(9.0, 5.0, 7.0), head=(6.4, 11.8, 0.0),
             hidden_legs=('br', 'bl'), thighs=1.0)
    p['paws'] = {'fr': (5.8, 1.5, 2.4), 'fl': (5.8, 1.5, -2.4),
                 'br': (-7.0, 1.6, 3.0), 'bl': (-7.0, 1.6, -3.0)}
    p['tail'] = [(-10.2, 3.0, 0.0), (-13.4, 1.8, 3.4), (-6.0, 1.6, 7.8), (2.2, 1.8, 7.2)]
    return p


def sleep_curled():
    p = base_pose()
    p.update(body=(-0.6, 5.0, 0.0), body_r=(8.6, 5.0, 7.2), body_rot=(0.0, 0.0, 0.08),
             head=(6.4, 7.6, 0.8), head_rot=(0.1, -0.3, 0.18),
             hidden_legs=ALL_LEGS, thighs=0.9, eyes='closed')
    p['tail'] = [(-9.6, 3.0, 0.0), (-13.0, 1.6, 4.2), (-2.0, 1.5, 9.4), (9.4, 2.2, 6.0)]
    return p


def stretch():
    p = base_pose()
    p.update(body=(-2.6, 6.8, 0.0), body_rot=(0.0, -0.35, 0.0), head=(8.6, 9.0, 0.0),
             head_rot=(0.0, 0.25, 0.0), eyes='closed')
    p['paws'].update(fr=(10.4, 1.9, 2.6), fl=(10.4, 1.9, -2.6))
    p['tail'] = [(-10.6, 10.4, 0.0), (-13.0, 14.0, 0.4), (-12.6, 18.0, 1.0), (-10.2, 21.0, 1.6)]
    return p


def crouch():
    p = base_pose()
    p.update(body=(-2.2, 5.2, 0.0), body_r=(8.8, 4.6, 6.6), body_rot=(0.0, -0.05, 0.0),
             head=(7.2, 10.8, 0.0), thighs=1.2, eyes='wide', ears=(0.15, 0.15))
    p['paws'] = {'fr': (5.6, 1.95, 2.6), 'fl': (5.6, 1.95, -2.6),
                 'br': (-5.0, 1.95, 3.4), 'bl': (-5.0, 1.95, -3.4)}
    p['tail'] = [(-10.6, 5.4, 0.0), (-15.0, 5.0, 0.0), (-19.0, 3.6, 0.5), (-22.0, 3.0, 1.0)]
    return p


def eat():
    p = base_pose()
    p.update(body_rot=(0.0, -0.12, 0.0), head=(9.6, 7.6, 0.0), head_rot=(0.0, -0.55, 0.0),
             eyes='happy')
    p['tail'] = [(-10.4, 9.4, 0.0), (-14.4, 10.6, 0.4), (-16.0, 14.6, 1.8), (-14.6, 18.2, 2.6)]
    return p


def held():
    p = base_pose()
    p.update(body=(0.0, 18.0, 0.0), body_r=(8.0, 4.6, 6.2), body_rot=(0.0, 1.45, 0.0),
             head=(1.2, 30.0, 0.0), eyes='wide', thighs=0.8)
    p['paws'] = {'fr': (3.0, 17.4, 2.6), 'fl': (3.0, 17.4, -2.6),
                 'br': (1.0, 7.0, 3.0), 'bl': (1.0, 7.0, -3.0)}
    p['tail'] = [(-0.6, 10.4, 0.0), (-1.2, 6.4, 0.0), (0.2, 3.4, 0.6), (-0.4, 0.6, 0.4)]
    return p


def jump():
    p = base_pose()
    p.update(body=(-2.0, 9.6, 0.0), body_rot=(0.0, 0.25, 0.0), head=(6.4, 18.6, 0.0))
    p['paws'] = {'fr': (9.6, 9.0, 2.6), 'fl': (9.0, 10.0, -2.6),
                 'br': (-12.0, 4.6, 3.0), 'bl': (-11.4, 5.4, -3.0)}
    p['tail'] = [(-10.4, 9.0, 0.0), (-14.6, 8.2, 0.0), (-18.6, 7.8, 0.4), (-22.0, 8.4, 0.8)]
    return p


def fall():
    p = base_pose()
    p.update(body=(-2.0, 9.0, 0.0), head=(6.4, 17.6, 0.0), eyes='wide', ears=(0.2, 0.2))
    p['paws'] = {'fr': (5.4, 3.4, 3.6), 'fl': (5.4, 3.4, -3.6),
                 'br': (-9.0, 3.4, 4.0), 'bl': (-9.0, 3.4, -4.0)}
    p['tail'] = [(-10.4, 10.0, 0.0), (-14.0, 12.6, 0.0), (-15.0, 16.4, 0.6), (-13.4, 19.6, 1.0)]
    return p


def sit_pretty():
    """Begging: upright on the haunches, front paws curled up at the chest."""
    p = sit()
    p.update(body=(-3.2, 10.0, 0.0), body_r=(7.6, 4.8, 6.0), body_rot=(0.0, 1.35, 0.0),
             head=(-0.4, 22.8, 0.0), thighs=1.3)
    p['hips'] = {'fr': (-0.8, 15.0, 2.2), 'fl': (-0.8, 15.0, -2.2)}
    p['knees'] = {'fr': (2.8, 12.8, 2.4), 'fl': (2.8, 12.8, -2.4)}
    p['paws'] = dict(p['paws'], fr=(2.6, 15.6, 2.0), fl=(2.6, 15.6, -2.0))
    p['beans'] = {'fr': (1, -0.4, 0), 'fl': (1, -0.4, 0)}
    return p


def hind_stand():
    """Up on the hind legs, front paws raised (swatting, scratching)."""
    p = base_pose()
    p.update(body=(-4.2, 11.8, 0.0), body_r=(7.8, 4.8, 6.0), body_rot=(0.0, 1.3, 0.0),
             head=(-1.6, 24.0, 0.0), thighs=1.2)
    p['hips'] = {'fr': (-1.4, 17.0, 2.4), 'fl': (-1.4, 17.0, -2.4)}
    p['paws'] = {'fr': (3.4, 21.6, 2.6), 'fl': (3.4, 21.6, -2.6),
                 'br': (-3.2, 1.95, 3.4), 'bl': (-3.2, 1.95, -3.4)}
    p['knees'] = {'br': (-1.4, 4.6, 3.4), 'bl': (-1.4, 4.6, -3.4)}
    p['tail'] = [(-9.6, 5.0, 0.0), (-13.0, 2.6, 0.5), (-16.4, 2.0, 1.5), (-19.0, 3.4, 2.0)]
    return p


def lying_side():
    """Flopped on its left side, legs stretched out front and back."""
    p = base_pose()
    p.update(body=(-1.0, 4.4, 0.0), body_r=(9.6, 5.0, 4.6), body_rot=(0.0, 0.0, -1.35),
             head=(8.8, 6.2, 1.4), head_rot=(0.0, 0.05, -0.42), thighs=1.0)
    p['paws'] = {'fr': (12.4, 2.4, 3.2), 'fl': (11.0, 2.0, 1.0),
                 'br': (-13.4, 2.4, 3.0), 'bl': (-12.4, 2.0, 1.0)}
    p['hips'] = {'fr': (5.0, 4.2, 2.8), 'fl': (5.0, 3.4, 0.8),
                 'br': (-6.6, 4.2, 2.8), 'bl': (-6.6, 3.4, 0.8)}
    p['tail'] = [(-10.8, 3.4, 0.4), (-15.4, 2.2, 1.2), (-18.6, 2.0, 2.6), (-21.0, 2.6, 3.6)]
    p['beans'] = {'fr': (1, 0, 0.6), 'br': (-1, 0, 0.6)}
    return p


def belly_up():
    """On its back, tilted a little, paws loosely in the air."""
    p = base_pose()
    p.update(body=(-1.0, 4.8, 0.0), body_r=(9.4, 5.0, 5.4), body_rot=(0.0, 0.0, -2.45),
             head=(8.8, 6.4, 0.6), head_rot=(0.0, 0.15, -0.38), thighs=1.0)
    p['hips'] = {'fr': (4.6, 6.6, 2.4), 'fl': (4.6, 6.0, -2.2), 'br': (-6.4, 6.4, 2.6), 'bl': (-6.4, 5.8, -2.4)}
    p['knees'] = {'fr': (6.4, 10.2, 2.6), 'fl': (6.2, 9.4, -2.4), 'br': (-8.4, 9.8, 3.0), 'bl': (-8.2, 9.2, -2.8)}
    p['paws'] = {'fr': (5.0, 12.0, 2.4), 'fl': (4.6, 11.0, -2.2),
                 'br': (-7.0, 12.0, 3.0), 'bl': (-6.6, 11.2, -2.6)}
    p['tail'] = [(-10.4, 3.6, 0.0), (-14.6, 2.2, -0.6), (-17.6, 2.0, -2.0), (-19.4, 2.8, -3.6)]
    p['beans'] = {'fr': (0, 1, 0), 'fl': (0, 1, 0), 'br': (0, 1, 0), 'bl': (0, 1, 0)}
    return p


def upside_down():
    """Fully upside down, paws straight up (the 'dead bug' nap)."""
    p = belly_up()
    p.update(body_rot=(0.0, 0.0, 3.1), head_rot=(0.0, 0.25, 0.3), head=(8.8, 6.6, 0.0))
    p['hips'] = {'fr': (4.6, 7.2, 2.4), 'fl': (4.6, 7.2, -2.4), 'br': (-6.4, 7.0, 2.8), 'bl': (-6.4, 7.0, -2.8)}
    p['knees'] = {}
    p['paws'] = {'fr': (5.4, 13.2, 2.6), 'fl': (5.4, 13.2, -2.6),
                 'br': (-7.4, 12.8, 3.0), 'bl': (-7.4, 12.8, -3.0)}
    p['tail'] = [(-10.4, 4.0, 0.0), (-14.6, 2.2, 0.0), (-18.0, 2.0, 0.5), (-20.4, 3.0, 1.0)]
    return p


LEDGE = 12      # sprite rows the floor is raised for ledge poses (things dangle below it)


def ledge_nap():
    """Asleep on a window edge, one front paw and the tail dangling over."""
    p = loaf()
    p.update(eyes='closed', head=(6.8, 10.8, 0.0), head_rot=(0.0, -0.2, 0.0))
    p['hidden_legs'] = ('br', 'bl', 'fl')
    p['hips'] = {'fr': (6.0, 2.0, 2.6)}
    p['knees'] = {'fr': (8.0, 0.0, 2.8)}
    p['paws'] = dict(p['paws'], fr=(8.4, -5.6, 2.8))
    p['tail'] = [(-10.2, 3.0, 0.0), (-12.6, 0.4, 0.8), (-13.2, -4.6, 1.2), (-12.0, -9.0, 1.4)]
    p['shift'] = (0.0, -LEDGE)
    return p


def hang_edge():
    """Hanging from a window edge by the front paws, chin on the ledge."""
    p = base_pose()
    p.update(body=(-0.6, -8.6, 0.0), body_r=(8.6, 4.6, 6.0), body_rot=(0.0, -1.45, 0.0),
             head=(1.6, 3.4, 0.0), head_rot=(0.0, 0.0, 0.0), eyes='wide', thighs=0.9)
    p['hips'] = {'fr': (0.4, -1.6, 2.6), 'fl': (0.4, -1.6, -2.6),
                 'br': (-1.4, -14.6, 3.0), 'bl': (-1.4, -14.6, -3.0)}
    p['paws'] = {'fr': (5.4, 1.2, 2.8), 'fl': (5.4, 1.2, -2.8),
                 'br': (-0.6, -20.0, 3.0), 'bl': (-0.6, -20.0, -3.0)}
    p['knees'] = {'fr': (4.0, 0.6, 2.8), 'fl': (4.0, 0.6, -2.8)}
    p['tail'] = [(-1.6, -16.4, 0.0), (-2.6, -19.0, 0.6), (-2.0, -21.6, 1.0), (-3.0, -23.0, 1.0)]
    p['shift'] = (0.0, -22.0)
    return p


FAMILIES = dict(climb_wall=lambda: climb_wall(0.0), hang_below=lambda: hang_below(), sit_pretty=sit_pretty, hind_stand=hind_stand, lying_side=lying_side,
                belly_up=belly_up, upside_down=upside_down, ledge_nap=ledge_nap, hang_edge=hang_edge, stand=stand, sit=sit, loaf=loaf, sleep_curled=sleep_curled, stretch=stretch,
                crouch=crouch, eat=eat, held=held, jump=jump, fall=fall)


# ------------------------------------------------------------------ helpers
def effective_joints(p):
    """Explicit hips and knees for every leg (so poses that set them blend smoothly)."""
    from .kitten import HIPS
    from .rig import rot_matrix, to_frame
    bx = rot_matrix(*p['body_rot'])
    hips = {leg: p.get('hips', {}).get(leg) or to_frame(bx, p['body'], HIPS[leg]) for leg in ALL_LEGS}
    knees = {}
    for leg in ALL_LEGS:
        if leg in p.get('knees', {}):
            knees[leg] = p['knees'][leg]
        else:
            h, w = hips[leg], p['paws'][leg]
            knees[leg] = tuple((x + y) / 2 for x, y in zip(h, w))
    return hips, knees


def blend(a, b, t):
    """Interpolate two poses (numbers, tuples, dicts of tuples, point lists)."""
    if a.get('hips') or b.get('hips') or a.get('knees') or b.get('knees'):
        a, b = dict(a), dict(b)
        a['hips'], a['knees'] = effective_joints(a)
        b['hips'], b['knees'] = effective_joints(b)
    out = dict(a)
    for k in set(b) - set(a):
        out[k] = b[k]
    for k, va in a.items():
        vb = b.get(k, va)
        if k == 'props':
            out[k] = va if t < 0.5 else vb
            continue
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[k] = va + (vb - va) * t
        elif isinstance(va, tuple) and va and isinstance(va[0], (int, float)):
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
        elif isinstance(va, dict) and isinstance(vb, dict) and va and isinstance(next(iter(va.values())), tuple):
            out[k] = {kk: tuple(x + (y - x) * t for x, y in zip(va[kk], vb.get(kk, va[kk]))) for kk in va}
        elif isinstance(va, list):
            out[k] = [tuple(x + (y - x) * t for x, y in zip(pa, pb)) for pa, pb in zip(va, vb)]
        else:
            out[k] = va if t < 0.5 else vb
    return out


def move(p, key, dx=0.0, dy=0.0, dz=0.0):
    v = p[key]
    p[key] = (v[0] + dx, v[1] + dy, v[2] + dz)


def move_paw(p, leg, dx=0.0, dy=0.0, dz=0.0):
    v = p['paws'][leg]
    p['paws'] = dict(p['paws'])
    p['paws'][leg] = (v[0] + dx, v[1] + dy, v[2] + dz)


def wag_tail(p, amount, phase):
    """Swing the tail sideways (z) and a little up/down; tip moves most."""
    pts = []
    for i, (x, y, z) in enumerate(p['tail']):
        k = i / (len(p['tail']) - 1)
        pts.append((x, y + 0.6 * amount * k * math.cos(phase), z + amount * k * k * math.sin(phase)))
    p['tail'] = pts


def lift_tail(p, amount):
    pts = []
    for i, (x, y, z) in enumerate(p['tail']):
        k = i / (len(p['tail']) - 1)
        pts.append((x + amount * 0.3 * k, y + amount * k, z))
    p['tail'] = pts


def breathe(p, phase, amt=1.0):
    r = p['body_r']
    s = math.sin(phase)
    p['body_r'] = (r[0], r[1] + 0.18 * amt * s, r[2] + 0.12 * amt * s)
    move(p, 'head', dy=0.18 * amt * s)


def gait(p, phase, stride, lift, offsets):
    p['paws'] = dict(p['paws'])
    for leg, off in offsets.items():
        a = 2 * math.pi * (phase + off)
        x, y, z = p['paws'][leg]
        p['paws'][leg] = (x + stride * math.sin(a), y + lift * max(0.0, math.cos(a)), z)


def yaw_all(p, ang):
    """Rotate the whole kitten about the vertical axis through the origin."""
    c, s_ = math.cos(ang), math.sin(ang)

    def r(v):
        x, y, z = v
        return (x * c + z * s_, y, -x * s_ + z * c)
    q = dict(p)
    hips, knees = effective_joints(p)
    q['body'] = r(p['body'])
    q['head'] = r(p['head'])
    q['paws'] = {k: r(v) for k, v in p['paws'].items()}
    q['hips'] = {k: r(v) for k, v in hips.items()}
    q['knees'] = {k: r(v) for k, v in knees.items()}
    q['tail'] = [r(v) for v in p['tail']]
    by, bp, br = p['body_rot']
    hy, hp, hr = p['head_rot']
    q['body_rot'] = (by + ang, bp, br)
    q['head_rot'] = (hy + ang, hp, hr)
    if p.get('props'):
        q['props'] = [dict(sp, pos=r(sp['pos'])) for sp in p['props']]
    return q


def raise_cat(p, dy):
    """Lift the kitten (not its props) by dy, e.g. onto a cushion."""
    hips, knees = effective_joints(p)
    q = dict(p)
    up = lambda v: (v[0], v[1] + dy, v[2])
    q['body'], q['head'] = up(p['body']), up(p['head'])
    q['paws'] = {k: up(v) for k, v in p['paws'].items()}
    q['hips'] = {k: up(v) for k, v in hips.items()}
    q['knees'] = {k: up(v) for k, v in knees.items()}
    q['tail'] = [up(v) for v in p['tail']]
    return q


def mouth_point(p, fwd=8.4, down=-4.6):
    """Cat-space point just in front of the mouth (for treats/toys held in the mouth)."""
    from .rig import rot_matrix, to_frame
    return to_frame(rot_matrix(*p['head_rot']), p['head'], (fwd, down, 0.0))


def add_prop(p, **spec):
    p['props'] = list(p.get('props') or []) + [spec]
    return p


def pitch_all(p, ang, dx=0.0, dy=0.0):
    """Rotate the whole kitten about the z axis (+ tips the front up), then shift."""
    c, s_ = math.cos(ang), math.sin(ang)

    def r(v):
        x, y, z = v
        return (x * c - y * s_ + dx, x * s_ + y * c + dy, z)
    q = dict(p)
    hips, knees = effective_joints(p)
    q['body'] = r(p['body'])
    q['head'] = r(p['head'])
    q['paws'] = {k: r(v) for k, v in p['paws'].items()}
    q['hips'] = {k: r(v) for k, v in hips.items()}
    q['knees'] = {k: r(v) for k, v in knees.items()}
    q['tail'] = [r(v) for v in p['tail']]
    by, bp, br = p['body_rot']
    q['body_rot'] = (by, bp + ang, br)
    return q


WALL_REACH = 26  # art px from Gizmo's lowest point up to the climbing paws


def climb_wall(phase=0.0):
    """Upright against a wall on the cat's front side, climbing; seen best from the side."""
    p = base_pose()
    a = 2 * math.pi * phase
    # paws before tipping the cat up (x becomes height): front pair alternate reaching, back pair push
    p['paws'] = {'fr': (11.0 + 2.6 * math.sin(a), 2.4, 2.4),
                 'fl': (11.0 - 2.6 * math.sin(a), 2.4, -2.4),
                 'br': (-8.8 - 0.8 * math.sin(a), 2.4, 3.0),
                 'bl': (-8.8 + 0.8 * math.sin(a), 2.4, -3.0)}
    p['tail'] = [(-11.6, 8.6, 0.0), (-14.4, 9.2, 0.6), (-17.0, 10.8, 1.4), (-19.4, 10.0, 2.0)]
    q = pitch_all(p, math.pi / 2, dx=7.0, dy=20.0)
    bx, by, bz = q['body']
    q['head'] = (bx - 2.4, by + 13.6 + 0.4 * math.sin(a * 2), 0.0)   # on top of the upright body
    q['head_rot'] = (0.0, 0.3, 0.0)                                    # glancing up the wall
    return q


def hang_below():
    """Dangling from a top edge: front paws gripping it, head tucked just under, body hanging."""
    p = base_pose()
    p.update(body=(-0.4, -16.0, 0.0), body_r=(8.4, 4.6, 6.0), body_rot=(0.0, 1.5, 0.0),
             head=(1.4, -6.8, 0.0), head_rot=(0.0, 0.0, 0.0), eyes='open', thighs=0.9)
    p['hips'] = {'fr': (0.6, -9.6, 3.4), 'fl': (0.6, -9.6, -3.4),
                 'br': (-0.6, -22.4, 3.0), 'bl': (-0.6, -22.4, -3.0)}
    p['paws'] = {'fr': (1.6, -0.8, 3.8), 'fl': (1.6, -0.8, -3.8),
                 'br': (-0.2, -28.0, 3.0), 'bl': (-0.2, -28.0, -3.0)}
    p['tail'] = [(-1.2, -23.6, 0.0), (-2.2, -27.0, 0.8), (-1.6, -30.0, 1.2), (-2.6, -32.0, 1.0)]
    p['shift'] = (0.0, -HANG_GRIP)
    return p


HANG_GRIP = 33
