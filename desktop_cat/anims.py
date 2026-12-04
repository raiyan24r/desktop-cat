"""Animation definitions. Each animation: frames, fps, loop, and fn(i, n) -> pose.

Batch 1 (core). Every animation is rendered in all 6 views by the sprite build.
"""
import math

from . import poses as P

TAU = 2 * math.pi
WALK = {'br': 0.0, 'fr': 0.25, 'bl': 0.5, 'fl': 0.75}
GALLOP = {'fr': 0.0, 'fl': 0.08, 'br': 0.5, 'bl': 0.58}


def _ph(i, n):
    return i / n


# ------------------------------------------------------------------- idle
def idle_stand(i, n):
    p = P.stand()
    P.breathe(p, TAU * _ph(i, n))
    P.wag_tail(p, 1.2, TAU * _ph(i, n))
    return p


def idle_sit(i, n):
    p = P.sit()
    P.breathe(p, TAU * _ph(i, n))
    # tail tip flick
    t = list(p['tail'])
    x, y, z = t[3]
    t[3] = (x, y + (0.8 if i == n // 2 else 0.0), z)
    p['tail'] = t
    return p


def blink(i, n):
    p = P.sit()
    p['eyes'] = ['half', 'closed', 'half'][i]
    return p


def slow_blink(i, n):
    p = P.sit()
    p['eyes'] = ['open', 'half', 'closed', 'closed', 'half'][i]
    p['blush'] = True
    return p


def tail_swish(i, n):
    p = P.sit()
    P.wag_tail(p, 3.5, TAU * _ph(i, n))
    return p


def look_around(i, n):
    p = P.sit()
    yaw = [0.0, 0.45, 0.7, 0.45, -0.45, -0.7][i]
    p['head_rot'] = (yaw, 0.08 if abs(yaw) > 0.5 else 0.0, 0.0)
    return p


def head_tilt(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, 0.0, [0.0, 0.2, 0.32, 0.32, 0.2][i])
    p['ears'] = (0.0, 0.1)
    return p


def loaf(i, n):
    p = P.loaf()
    P.breathe(p, TAU * _ph(i, n), 0.8)
    p['eyes'] = 'half' if i in (1, 2) else 'open'
    return p


# ------------------------------------------------------------- locomotion
def walk(i, n):
    p = P.stand()
    ph = _ph(i, n)
    P.gait(p, ph, 2.3, 1.5, WALK)
    P.move(p, 'body', dy=0.35 * abs(math.sin(TAU * ph)))
    P.move(p, 'head', dy=0.3 * math.sin(2 * TAU * ph))
    P.wag_tail(p, 1.6, TAU * ph)
    return p


def trot(i, n):
    p = P.stand()
    ph = _ph(i, n)
    P.gait(p, ph, 3.2, 2.0, {'br': 0.0, 'fl': 0.0, 'bl': 0.5, 'fr': 0.5})
    P.move(p, 'body', dy=0.6 * abs(math.sin(TAU * ph)))
    P.move(p, 'head', dy=0.5 * abs(math.sin(TAU * ph)))
    P.lift_tail(p, 1.0)
    return p


def _gallop(i, n, puff=1.0):
    p = P.stand()
    ph = _ph(i, n)
    a = TAU * ph
    P.gait(p, ph, 4.6, 2.6, GALLOP)
    p['body_rot'] = (0.0, 0.12 * math.sin(a), 0.0)
    r = p['body_r']
    p['body_r'] = (r[0] + 0.7 * math.cos(a), r[1], r[2])
    up = 1.2 * max(0.0, math.sin(a))
    P.move(p, 'body', dy=up)
    P.move(p, 'head', dx=0.6, dy=up * 0.8 - 0.6)
    p['tail'] = [(-10.4, 9.6 + up, 0.0), (-14.6, 10.4 + up, 0.0), (-18.0, 12.4 + up, 0.5),
                 (-21.0, 13.6 + up + math.sin(a), 0.8)]
    p['puff'] = puff
    return p


def run(i, n):
    return _gallop(i, n)


def zoomies(i, n):
    p = _gallop(i, n, puff=1.55)
    p['eyes'] = 'wide'
    p['ears'] = (0.35, 0.35)
    return p


def turn(i, n):
    # used between facings; the host also switches view mid-turn
    p = P.stand()
    p['head_rot'] = ([0.3, 0.7, 0.3][i], 0.0, 0.0)
    return p


def skid_stop(i, n):
    p = P.stand()
    k = [1.0, 0.8, 0.4, 0.0][i]
    p['body_rot'] = (0.0, -0.12 * k, 0.0)
    P.move(p, 'body', dx=-0.8 * k, dy=-0.8 * k)
    P.move_paw(p, 'fr', dx=3.0 * k)
    P.move_paw(p, 'fl', dx=3.4 * k)
    p['eyes'] = 'wide' if k > 0.5 else 'open'
    P.lift_tail(p, 2.0 * k)
    return p


# ------------------------------------------------------------- transitions
def sit_down(i, n):
    return P.blend(P.stand(), P.sit(), (i + 1) / n)


def lie_down(i, n):
    return P.blend(P.stand(), P.loaf(), (i + 1) / n)


def fall_asleep(i, n):
    t = (i + 1) / n
    p = P.blend(P.loaf(), P.sleep_curled(), max(0.0, (t - 0.4) / 0.6))
    p['eyes'] = ['half', 'half', 'closed', 'closed', 'closed', 'closed'][i]
    if i < 2:
        P.move(p, 'head', dy=-0.6 * i)           # head bob as it drifts off
    return p


def sleep_curled(i, n):
    p = P.sleep_curled()
    P.breathe(p, TAU * _ph(i, n), 1.3)
    return p


def wake_up(i, n):
    t = i / (n - 1)
    p = P.blend(P.sleep_curled(), P.loaf(), t)
    p['eyes'] = ['closed', 'closed', 'half', 'half', 'open'][i]
    return p


def stretch(i, n):
    k = [0.2, 0.6, 1.0, 1.0, 0.6, 0.2][i]
    p = P.blend(P.stand(), P.stretch(), k)
    p['mouth'] = 'yawn' if i in (2, 3) else None
    p['eyes'] = 'closed' if k > 0.5 else 'open'
    return p


def yawn(i, n):
    p = P.sit()
    p['mouth'] = [None, 'open', 'yawn', 'yawn', 'open'][i]
    p['eyes'] = ['open', 'half', 'closed', 'closed', 'half'][i]
    p['head_rot'] = (0.0, [0, 0.1, 0.2, 0.2, 0.1][i], 0.0)
    p['ears'] = (0.2, 0.2) if i in (2, 3) else (0.0, 0.0)
    return p


# ------------------------------------------------------------- grooming
def groom_paw(i, n):
    p = P.sit()
    a = TAU * _ph(i, n)
    P.move_paw(p, 'fr', dx=2.2, dy=11.0 + 0.8 * math.sin(a))
    p['knees']['fr'] = (3.4, 9.0, 2.4)
    p['head_rot'] = (0.15, -0.3 + 0.1 * math.sin(a), 0.1)
    p['eyes'] = 'closed'
    p['tongue'] = 'lick' if i % 2 == 0 else 'out'
    return p


def scratch_ear(i, n):
    p = P.sit()
    a = TAU * _ph(i, n)
    p['paws'] = dict(p['paws'])
    p['paws']['br'] = (1.0 + 0.8 * math.sin(a * 2), 13.0 + 1.0 * math.cos(a * 2), 5.6)
    p['knees']['br'] = (2.0, 6.0, 5.4)
    p['head_rot'] = (0.0, 0.0, 0.35)
    p['eyes'] = 'happy'
    p['ears'] = (0.4, 0.0)
    return p


# ------------------------------------------------------------ eating
def eat(i, n):
    p = P.eat()
    P.move(p, 'head', dy=[0.0, -0.6, 0.0, -0.4][i])
    p['head_rot'] = (0.0, -0.55 + [0, -0.06, 0, -0.04][i], [0, 0.06, 0, -0.06][i])
    P.wag_tail(p, 1.0, TAU * _ph(i, n))
    return p


def lick_lips(i, n):
    p = P.sit()
    p['tongue'] = [False, 'out', 'lick', 'lick', 'out', False][i]
    p['eyes'] = 'happy'
    p['blush'] = True
    p['head_rot'] = (0.0, 0.1, [0, 0.04, 0.1, 0.12, 0.04, 0][i])
    return p


def beg_food(i, n):
    p = P.sit()
    p['eyes'] = 'wide'
    p['mouth'] = 'open' if i == 2 else None
    p['head_rot'] = (0.0, 0.18, 0.12 * math.sin(TAU * _ph(i, n)))
    P.wag_tail(p, 2.0, TAU * _ph(i, n))
    return p


# --------------------------------------------------------- affection
def meow(i, n):
    p = P.sit()
    p['mouth'] = [None, 'open', 'open', None][i]
    p['head_rot'] = (0.0, [0.0, 0.15, 0.2, 0.05][i], 0.0)
    p['eyes'] = 'happy' if i in (1, 2) else 'open'
    return p


def being_petted(i, n):
    p = P.sit()
    p['eyes'] = 'happy'
    p['blush'] = True
    lean = math.sin(TAU * _ph(i, n))
    p['head_rot'] = (0.0, 0.1, 0.18 * lean)
    P.move(p, 'head', dy=-0.5 + 0.3 * lean)
    p['ears'] = (0.25, 0.25)
    P.wag_tail(p, 1.0, TAU * _ph(i, n))
    return p


def purr_knead(i, n):
    p = P.loaf()
    p['hidden_legs'] = ('br', 'bl')
    p['eyes'] = 'half'
    a = i % 2
    P.move_paw(p, 'fr', dy=1.6 * a, dx=0.6)
    P.move_paw(p, 'fl', dy=1.6 * (1 - a), dx=0.6)
    P.move(p, 'body', dy=0.6)
    P.move(p, 'head', dy=1.2)
    return p


def boop_reaction(i, n):
    p = P.sit()
    p['eyes'] = ['wide', 'happy', 'happy', 'open'][i]
    p['head_rot'] = (0.0, [-0.05, 0.12, 0.08, 0.0][i], 0.0)
    p['ears'] = ((0.3, 0.3) if i == 0 else (0.0, 0.0))
    return p


# ----------------------------------------------------------- play & air
def crouch_stalk(i, n):
    p = P.crouch()
    ph = _ph(i, n)
    P.gait(p, ph, 1.2, 0.6, WALK)
    P.wag_tail(p, 0.8, TAU * ph * 2)
    return p


def butt_wiggle(i, n):
    p = P.crouch()
    s = math.sin(TAU * _ph(i, n))
    p['body_rot'] = (0.12 * s, -0.12, 0.08 * s)
    P.move(p, 'body', dy=0.5)
    P.wag_tail(p, 1.2, TAU * _ph(i, n) * 2)
    return p


def pounce(i, n):
    seq = [P.crouch(), P.crouch(), P.jump(), P.jump(), P.fall(), P.stand()]
    p = seq[i]
    if i == 1:
        P.move(p, 'body', dy=-0.8)
    if i in (2, 3):
        p['eyes'] = 'wide'
    return p


def bat_paw(i, n):
    p = P.sit()
    k = [0.0, 0.6, 1.0, 0.3][i]
    p['paws'] = dict(p['paws'])
    p['paws']['fr'] = (2.6 + 6.0 * k, 1.95 + 8.0 * k, 2.8)
    p['knees']['fr'] = (3.0 + 4.0 * k, 6.0 + 5.0 * k, 2.6)
    p['eyes'] = 'wide'
    return p


def jump_up(i, n):
    seq = [P.blend(P.stand(), P.crouch(), 0.7), P.crouch(), P.jump(), P.jump(), P.fall()]
    p = seq[i]
    if i == 3:
        P.move(p, 'body', dy=0.6)
    return p


def fall(i, n):
    p = P.fall()
    P.wag_tail(p, 1.5, TAU * _ph(i, n))
    P.move_paw(p, 'fr', dy=0.6 * i)
    P.move_paw(p, 'fl', dy=0.6 * (1 - i))
    return p


def land(i, n):
    p = P.stand()
    k = [1.0, 0.5, 0.0][i]
    r = p['body_r']
    p['body_r'] = (r[0] + 0.8 * k, r[1] - 1.0 * k, r[2] + 0.6 * k)
    P.move(p, 'body', dy=-1.6 * k)
    P.move(p, 'head', dy=-2.0 * k)
    return p


def held_dangle(i, n):
    p = P.held()
    a = TAU * _ph(i, n)
    for leg, off in (('fr', 0.0), ('fl', 0.5), ('br', 0.25), ('bl', 0.75)):
        P.move_paw(p, leg, dx=0.8 * math.sin(a + off * TAU))
    P.wag_tail(p, 1.2, a)
    return p


def startled(i, n):
    p = P.stand() if i not in (1, 2) else P.fall()
    p['eyes'] = 'wide'
    p['puff'] = [1.3, 1.8, 1.8, 1.6, 1.3][i]
    p['ears'] = (0.6, 0.6) if i in (1, 2, 3) else (0.3, 0.3)
    P.lift_tail(p, 2.0)
    if i in (1, 2):
        P.move(p, 'body', dy=4.0 - i)
    return p


# --------------------------------------------------------------- registry
def A(fn, frames, fps=8, loop=True, anchor='feet'):
    return dict(fn=fn, frames=frames, fps=fps, loop=loop, anchor=anchor)


ANIMS = {
    'idle_stand': A(idle_stand, 4, 4),
    'idle_sit': A(idle_sit, 4, 4),
    'blink': A(blink, 3, 12, False),
    'slow_blink': A(slow_blink, 5, 6, False),
    'tail_swish': A(tail_swish, 6, 8),
    'look_around': A(look_around, 6, 4, False),
    'head_tilt': A(head_tilt, 5, 8, False),
    'loaf': A(loaf, 4, 3),
    'walk': A(walk, 8, 10),
    'trot': A(trot, 6, 12),
    'run': A(run, 6, 14),
    'zoomies': A(zoomies, 6, 16),
    'turn': A(turn, 3, 12, False),
    'skid_stop': A(skid_stop, 4, 12, False),
    'sit_down': A(sit_down, 4, 10, False),
    'lie_down': A(lie_down, 4, 8, False),
    'fall_asleep': A(fall_asleep, 6, 4, False),
    'sleep_curled': A(sleep_curled, 4, 2),
    'wake_up': A(wake_up, 5, 6, False),
    'stretch': A(stretch, 6, 6, False),
    'yawn': A(yawn, 5, 6, False),
    'groom_paw': A(groom_paw, 6, 8),
    'scratch_ear': A(scratch_ear, 6, 12),
    'eat': A(eat, 4, 6),
    'lick_lips': A(lick_lips, 6, 7, False),
    'beg_food': A(beg_food, 4, 6),
    'meow': A(meow, 4, 8, False),
    'being_petted': A(being_petted, 4, 5),
    'purr_knead': A(purr_knead, 6, 6),
    'boop_reaction': A(boop_reaction, 4, 8, False),
    'crouch_stalk': A(crouch_stalk, 4, 6),
    'butt_wiggle': A(butt_wiggle, 4, 12),
    'pounce': A(pounce, 6, 10, False),
    'bat_paw': A(bat_paw, 4, 12, False),
    'jump_up': A(jump_up, 5, 10, False),
    'fall': A(fall, 2, 8),
    'land': A(land, 3, 12, False),
    'held_dangle': A(held_dangle, 4, 6, anchor='scruff'),
    'startled': A(startled, 5, 10, False),
}


# =====================================================================
# Batch 2
# =====================================================================
def _cyc(i, n):
    return TAU * i / n


# ---------------------------------------------------------------- idle extras
def look_up(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, [0.1, 0.32, 0.38, 0.32][i], 0.0)
    p['eyes'] = 'wide' if i in (1, 2) else 'open'
    p['ears'] = (0.0, 0.0)
    return p


def ear_twitch(i, n):
    p = P.sit()
    p['ears'] = [(0.0, 0.0), (0.55, 0.0), (0.1, 0.0), (0.0, 0.0)][i]
    return p


# ------------------------------------------------------------------ movement
def tiptoe(i, n):
    p = P.stand()
    ph = i / n
    P.move(p, 'body', dy=0.7)
    P.move(p, 'head', dy=0.8)
    P.gait(p, ph, 1.4, 1.1, WALK)
    P.lift_tail(p, 1.6)
    p['ears'] = (0.0, 0.0)
    p['eyes'] = 'wide'
    return p


def sneak_low(i, n):
    p = P.crouch()
    P.gait(p, i / n, 1.8, 0.7, WALK)
    p['ears'] = (0.3, 0.3)
    P.wag_tail(p, 0.6, _cyc(i, n) * 2)
    return p


def trip_and_tumble(i, n):
    if i == 0:
        return _gallop(1, 6)
    if i == 1:
        p = _gallop(3, 6)
        p['body_rot'] = (0.0, -0.45, 0.0)
        P.move(p, 'head', dy=-3.0, dx=1.0)
        p['eyes'] = 'wide'
        return p
    if i in (2, 3):
        p = P.lying_side()
        p['eyes'] = 'closed' if i == 2 else 'wide'
        p['ears'] = (0.3, 0.3)
        return p
    p = P.blend(P.lying_side(), P.sit(), 0.5 if i == 4 else 1.0)
    p['eyes'] = 'half' if i == 4 else 'open'
    return p


def hop_down(i, n):
    seq = [P.stand(), P.stretch(), P.jump(), P.land_pose() if hasattr(P, 'land_pose') else P.fall()]
    p = seq[i]
    if i == 1:
        p['eyes'] = 'open'
        p['mouth'] = None
    return p


def hang_from_edge(i, n):
    p = P.hang_edge()
    a = _cyc(i, n)
    P.move_paw(p, 'br', dx=1.0 * math.sin(a))
    P.move_paw(p, 'bl', dx=1.0 * math.sin(a + math.pi))
    P.wag_tail(p, 1.0, a)
    return p


def misjudged_jump_scramble(i, n):
    p = P.hang_edge()
    a = _cyc(i, n) * 2
    P.move_paw(p, 'br', dx=2.4 * math.sin(a), dy=3.0 + 2.0 * math.cos(a))
    P.move_paw(p, 'bl', dx=2.4 * math.sin(a + math.pi), dy=3.0 + 2.0 * math.cos(a + math.pi))
    p['ears'] = (0.5, 0.5)
    p['puff'] = 1.3
    return p


def climb_up_edge(i, n):
    t = i / (n - 1)
    top = P.stand()
    top['shift'] = (0.0, -22.0)
    p = P.blend(P.hang_edge(), top, t)
    p['eyes'] = 'wide' if t < 0.6 else 'open'
    return p


# ------------------------------------------------------------------- eating
def eat_head_lowered(i, n):
    p = eat(i, n)
    P.move(p, 'head', dy=-1.4, dx=0.6)
    return p


def eat_lying_down(i, n):
    p = P.loaf()
    p['head'] = (8.6, 8.4, 0.0)
    p['head_rot'] = (0.0, -0.5 + [0, -0.08, 0, -0.05][i], [0, 0.05, 0, -0.05][i])
    p['eyes'] = 'happy'
    P.add_prop(p, kind='kibble', pos=(16.4, 0.9, 0.0), n=4, spread=1.8, seed=3)
    return p


def chew_with_head_tilt(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, 0.05, [0.0, 0.18, 0.22, 0.18, 0.0, -0.1][i])
    p['mouth'] = 'open' if i in (1, 4) else None
    p['eyes'] = 'happy'
    return p


def eat_treat_from_floor(i, n):
    p = P.eat()
    p['eyes'] = ['open', 'open', 'happy', 'happy', 'happy', 'happy'][i]
    if i < 2:
        P.add_prop(p, kind='treat', pos=(17.6, 1.4, 0.0))
        P.move(p, 'head', dy=[1.0, 0.0][i])
    elif i == 2:
        P.add_prop(p, kind='treat', pos=P.mouth_point(p))
    else:
        p['head_rot'] = (0.0, -0.3, [0.1, -0.1, 0.05][i - 3])
        P.move(p, 'head', dy=2.0)
    return p


def eat_treat_from_cursor(i, n):
    p = P.sit_pretty()
    p['head_rot'] = (0.0, 0.35, 0.0)
    p['eyes'] = 'wide' if i < 2 else 'happy'
    p['mouth'] = 'open' if i == 1 else None
    if i < 2:
        mp = P.mouth_point(p, fwd=10.0, down=-2.6)
        P.add_prop(p, kind='treat', pos=mp)
    return p


def lick_creamy(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, 0.12, 0.0)
    p['eyes'] = ['half', 'happy', 'half', 'happy', 'half', 'happy'][i]
    p['tongue'] = 'lick' if i % 2 else 'out'
    p['blush'] = True
    P.add_prop(p, kind='creamy', pos=P.mouth_point(p, fwd=10.2, down=-5.0), angle=0.5)
    return p


def nibble_no_bowl(i, n):
    p = P.eat()
    P.move(p, 'head', dy=-1.0)
    p['head_rot'] = (0.0, -0.6, [0.0, 0.08, 0.0, -0.08][i])
    P.add_prop(p, kind='kibble', pos=(17.0, 0.9, 0.0), n=[5, 4, 4, 3][i], spread=2.0, seed=5)
    return p


def gobble_hungry(i, n):
    p = P.eat()
    P.move(p, 'head', dy=[0.0, -1.6, 0.4, -1.4][i])
    p['eyes'] = 'open'
    p['ears'] = (0.0, 0.0)
    P.wag_tail(p, 1.6, _cyc(i, n))
    return p


def tongue_blep(i, n):
    p = P.sit()
    p['tongue'] = 'out'
    p['head_rot'] = (0.0, 0.0, [0.0, 0.1, 0.12, 0.05][i])
    p['eyes'] = 'open' if i != 2 else 'half'
    return p


def drink_water(i, n):
    p = P.eat()
    P.move(p, 'head', dy=-1.2)
    p['eyes'] = 'closed'
    p['tongue'] = 'lick' if i % 2 == 0 else 'out'
    return p


def sniff_food_refuse(i, n):
    if i < 3:
        p = P.eat()
        p['eyes'] = 'open'
        P.move(p, 'head', dy=[0.0, -0.6, 0.0][i])
        return p
    p = P.sit()
    p['head_rot'] = ([0.3, 0.7, 0.7][i - 3], 0.2, 0.0)
    p['eyes'] = 'half'
    P.wag_tail(p, 2.2, _cyc(i, n))
    return p


def beg_sit_pretty(i, n):
    p = P.sit_pretty()
    P.move_paw(p, 'fr', dy=[0.0, 0.8, 0.0, 0.8][i])
    P.move_paw(p, 'fl', dy=[0.8, 0.0, 0.8, 0.0][i])
    p['eyes'] = 'wide'
    p['mouth'] = 'open' if i == 2 else None
    return p


# ------------------------------------------------------------------ sleeping
def _sleepify(p, i, n, amt=1.2):
    p['eyes'] = 'closed'
    P.breathe(p, _cyc(i, n), amt)
    return p


def sleep_doze_sitting(i, n):
    p = P.sit()
    p['eyes'] = ['half', 'half', 'closed', 'closed', 'closed', 'half'][i]
    p['head_rot'] = (0.0, [0.0, -0.1, -0.22, -0.3, -0.34, 0.05][i], 0.0)
    P.move(p, 'head', dy=[0, -0.4, -0.8, -1.2, -1.4, 0][i])
    return p


def sleep_loaf(i, n):
    return _sleepify(P.loaf(), i, n, 0.9)


def sleep_donut(i, n):
    p = P.sleep_curled()
    p['head'] = (5.8, 6.6, 1.6)
    p['tail'] = [(-9.6, 3.0, 0.0), (-12.6, 2.0, 5.0), (-1.0, 2.0, 9.6), (10.6, 3.4, 5.4)]
    return _sleepify(p, i, n)


def sleep_tail_over_nose(i, n):
    p = P.sleep_curled()
    p['tail'] = [(-9.6, 3.0, 0.0), (-12.0, 2.2, 6.0), (4.0, 3.4, 10.4), (13.4, 6.6, 6.0)]
    p['tail_r'] = (1.8, 1.6)
    return _sleepify(p, i, n)


def sleep_side(i, n):
    p = P.lying_side()
    p['head_rot'] = (0.0, -0.05, -0.55)
    P.move(p, 'head', dy=-0.8)
    return _sleepify(p, i, n)


def sleep_belly_up(i, n):
    p = P.belly_up()
    P.move_paw(p, 'fr', dy=-0.5 * (i % 2))
    return _sleepify(p, i, n)


def sleep_upside_down(i, n):
    p = P.upside_down()
    p['tongue'] = 'out' if i in (1, 2) else False
    return _sleepify(p, i, n)


def sleep_ledge(i, n):
    p = P.ledge_nap()
    a = _cyc(i, n)
    P.move_paw(p, 'fr', dx=0.5 * math.sin(a))
    P.wag_tail(p, 0.8, a)
    return _sleepify(p, i, n, 0.9)


def sleep_paw_over_eyes(i, n):
    p = P.sleep_curled()
    p['hidden_legs'] = ('fl', 'br', 'bl')
    p['hips'] = {'fr': (3.6, 5.6, 3.0)}
    p['knees'] = {'fr': (7.6, 4.6, 4.6)}
    mp = P.mouth_point(p, fwd=6.6, down=1.0)
    p['paws'] = dict(p['paws'], fr=(mp[0], mp[1], mp[2] + 3.0))
    return _sleepify(p, i, n)


def sleep_in_box(i, n):
    p = P.sleep_curled()
    p['head'] = (5.2, 8.6, 0.6)
    p['head_rot'] = (0.0, -0.15, 0.1)
    P.add_prop(p, kind='box', pos=(-1.0, 0.0, 0.0), size=(24.0, 8.0, 17.0))
    return _sleepify(p, i, n)


def sleep_on_bed(i, n):
    p = P.raise_cat(P.sleep_curled(), 2.6)
    P.add_prop(p, kind='bed', pos=(0.0, 0.0, 0.0))
    return _sleepify(p, i, n)


def dream_twitch(i, n):
    p = sleep_side(i, n)
    if i in (1, 3):
        P.move_paw(p, 'fr', dx=0.9, dy=0.4)
        P.move_paw(p, 'br', dx=-0.9, dy=0.4)
    p['ears'] = (0.4, 0.0) if i == 2 else (0.0, 0.0)
    return p


# ------------------------------------------------------------------ grooming
def wash_face(i, n):
    p = P.sit()
    a = _cyc(i, n)
    hx, hy, hz = p['head']
    p['paws'] = dict(p['paws'], fr=(hx + 5.6 + 1.2 * math.cos(a), hy - 1.6 + 2.2 * math.sin(a), hz + 2.4))
    p['knees'] = {'fr': (4.6, 11.0, 2.8)}
    p['head_rot'] = (0.2, -0.15 + 0.1 * math.sin(a), 0.12)
    p['eyes'] = 'closed'
    return p


def groom_back(i, n):
    p = P.sit()
    p['head_rot'] = (-1.3, -0.4 + 0.08 * math.sin(_cyc(i, n)), 0.0)
    P.move(p, 'head', dx=-2.6, dy=-2.0, dz=2.6)
    p['eyes'] = 'closed'
    p['tongue'] = 'out' if i % 2 else False
    return p


def groom_belly_leg_up(i, n):
    p = P.sit()
    p['body_rot'] = (0.0, 1.15, -0.2)
    p['paws'] = dict(p['paws'], br=(4.0, 15.0 + 0.6 * math.sin(_cyc(i, n)), 5.4))
    p['knees'] = {'br': (2.4, 7.6, 6.0)}
    p['head_rot'] = (0.3, -0.6, 0.0)
    P.move(p, 'head', dy=-2.6, dz=1.2)
    p['eyes'] = 'closed'
    p['tongue'] = 'out' if i % 2 else False
    return p


def shake_off(i, n):
    p = P.stand()
    s = [1, -1, 1, -1][i]
    p['body_rot'] = (0.0, 0.0, 0.22 * s)
    p['head_rot'] = (0.0, 0.0, -0.35 * s)
    p['eyes'] = 'closed'
    p['puff'] = 1.3
    p['ears'] = (0.3, 0.3)
    P.wag_tail(p, 2.0, s)
    return p


# ----------------------------------------------------------------- affection
def chin_scratch(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, 0.36 + 0.04 * math.sin(_cyc(i, n)), 0.1 * math.sin(_cyc(i, n)))
    p['eyes'] = 'closed' if i % 2 else 'happy'
    p['blush'] = True
    p['ears'] = (0.2, 0.2)
    return p


def belly_rub(i, n):
    p = P.belly_up()
    p['eyes'] = 'happy'
    a = _cyc(i, n)
    for leg, off in (('fr', 0), ('fl', 1), ('br', 2), ('bl', 3)):
        P.move_paw(p, leg, dy=0.6 * math.sin(a + off))
    P.wag_tail(p, 1.0, a)
    return p


def belly_trap_grab(i, n):
    p = P.belly_up()
    if i == 0:
        p['eyes'] = 'happy'
        return p
    p['eyes'] = 'wide'
    p['ears'] = (0.35, 0.35)
    p['paws'] = dict(p['paws'], fr=(9.6, 9.0, 1.0), fl=(9.6, 8.6, -1.0))
    k = 2.2 * math.sin(_cyc(i, n) * 2)
    P.move_paw(p, 'br', dx=3.0 + k, dy=-1.0)
    P.move_paw(p, 'bl', dx=3.0 - k, dy=-1.0)
    p['puff'] = 1.2
    return p


def head_bonk(i, n):
    p = P.stand()
    k = [0.0, 1.0, 1.0, 0.3][i]
    P.move(p, 'head', dx=1.6 * k, dy=0.8 * k)
    p['head_rot'] = (0.0, 0.25 * k, 0.15 * k)
    p['eyes'] = 'closed' if k > 0.5 else 'happy'
    p['ears'] = (0.3 * k, 0.3 * k)
    return p


def rub_figure_eight(i, n):
    p = walk(i, n)
    a = _cyc(i, n)
    p['body_rot'] = (0.0, 0.0, 0.14 * math.sin(a))
    p['head_rot'] = (0.15 * math.sin(a), 0.1, 0.2 * math.sin(a))
    p['eyes'] = 'happy'
    P.lift_tail(p, 2.0)
    return p


def purr_leaning(i, n):
    p = P.sit()
    p['body_rot'] = (0.0, 0.95, 0.18)
    p['head_rot'] = (0.0, 0.05, 0.3 + 0.05 * math.sin(_cyc(i, n)))
    p['eyes'] = 'happy'
    p['blush'] = True
    return p


# expose under the spec's names too
eat_from_bowl = eat


# ---------------------------------------------------------------------- play
def double_paw_swat(i, n):
    p = P.hind_stand()
    k = [0.0, 1.0, 0.4, 0.0][i]
    for leg in ('fr', 'fl'):
        x, y, z = p['paws'][leg]
        p['paws'][leg] = (x + 2.6 * k, y - 6.0 * k, z * (1 - 0.5 * k))
    p['eyes'] = 'wide'
    p['ears'] = (0.2, 0.2)
    return p


def hind_leg_stand_swat(i, n):
    p = P.hind_stand()
    a = [1.0, 0.0, -1.0, 0.0][i]
    P.move_paw(p, 'fr', dx=2.0 * max(0, a), dy=2.0 * a)
    P.move_paw(p, 'fl', dx=2.0 * max(0, -a), dy=-2.0 * a)
    p['eyes'] = 'wide'
    return p


def bunny_kick_on_back(i, n):
    p = P.belly_up()
    p['eyes'] = 'wide'
    p['ears'] = (0.3, 0.3)
    p['paws'] = dict(p['paws'], fr=(4.4, 12.6, 2.0), fl=(4.4, 12.6, -2.0))
    k = math.sin(_cyc(i, n) * 2)
    P.move_paw(p, 'br', dx=4.4 + 1.6 * k, dy=1.4)
    P.move_paw(p, 'bl', dx=4.4 - 1.6 * k, dy=1.4)
    P.add_prop(p, kind='yarn', pos=(1.4, 14.4, 0.0), strand=False, spin=0.3 * i)
    return p


def carry_toy_in_mouth(i, n):
    p = walk(i, n)
    P.lift_tail(p, 1.6)
    p['eyes'] = 'happy' if i % 4 == 0 else 'open'
    P.add_prop(p, kind='mouse', pos=P.mouth_point(p, fwd=8.0, down=-6.2), yaw=0.4)
    return p


def toss_toy(i, n):
    p = P.sit()
    p['eyes'] = 'wide'
    if i == 0:
        P.add_prop(p, kind='mouse', pos=P.mouth_point(p, fwd=8.0, down=-6.0), yaw=0.4)
    elif i == 1:
        p['head_rot'] = (0.0, 0.45, 0.0)
        P.add_prop(p, kind='mouse', pos=P.mouth_point(p, fwd=8.4, down=-5.6), yaw=0.6)
    else:
        p['head_rot'] = (0.0, [0.4, 0.3, 0.1, 0.0][i - 2], 0.0)
        hy = [34.0, 36.0, 26.0, 12.0][i - 2]
        P.add_prop(p, kind='mouse', pos=(8.0, hy, 2.0), yaw=1.0 * i)
    return p


def chase_tail_spin(i, n):
    p = P.crouch()
    p['eyes'] = 'wide'
    p['tail'] = [(-10.6, 5.4, 0.0), (-13.4, 5.0, 3.4), (-11.0, 4.6, 7.0), (-6.4, 4.6, 8.0)]
    p['head_rot'] = (-0.6, 0.0, 0.0)
    return P.yaw_all(p, -_cyc(i, n))


def tangled_in_yarn(i, n):
    p = P.sit()
    p['eyes'] = 'wide'
    p['head_rot'] = (0.0, 0.0, [0.0, 0.25, 0.0, -0.25][i])
    p['ears'] = (0.3, 0.3)
    P.add_prop(p, kind='tangle', pos=(-2.0, 2.0, 0.0))
    return p


def chatter(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, 0.36, 0.0)
    p['mouth'] = 'open' if i % 2 else None
    p['eyes'] = 'wide'
    p['ears'] = (0.0, 0.0)
    P.wag_tail(p, 1.4, _cyc(i, n) * 2)
    return p


def peek_from_box(i, n):
    p = P.raise_cat(P.loaf(), -5.4)
    p['hidden_legs'] = ('fr', 'fl', 'br', 'bl')
    p['eyes'] = ['wide', 'wide', 'open', 'wide'][i]
    p['ears'] = [(0.0, 0.0), (0.4, 0.0), (0.0, 0.0), (0.0, 0.4)][i]
    P.add_prop(p, kind='box', pos=(-1.0, 0.0, 0.0), size=(24.0, 9.0, 17.0))
    return p


def catnip_roll(i, n):
    t = (math.sin(_cyc(i, n)) + 1) / 2
    p = P.blend(P.lying_side(), P.belly_up(), t)
    p['eyes'] = 'happy'
    p['tongue'] = 'out' if i in (1, 4) else False
    p['blush'] = True
    return p


# ------------------------------------------------------------------- naughty
def swat_cursor(i, n):
    p = P.hind_stand()
    k = [0.0, 1.0, 0.5, 0.0][i]
    P.move_paw(p, 'fr', dx=3.0 * k, dy=4.0 * k)
    p['eyes'] = 'wide'
    p['ears'] = (0.25, 0.25)
    return p


def bite_cursor_run(i, n):
    p = P.hind_stand() if i in (1, 2) else P.crouch()
    if i in (1, 2):
        p['head_rot'] = (0.0, 0.3, 0.0)
        p['mouth'] = 'hiss' if i == 1 else 'open'
    p['eyes'] = 'wide'
    return p


def push_off_edge_stare(i, n):
    p = P.stand()
    k = [0.0, 0.25, 0.5, 0.75, 1.0, 1.0][i]
    p['paws'] = dict(p['paws'], fr=(3.4 + 5.4 * k, 1.95 + 2.6 * math.sin(k * math.pi), 2.6))
    p['eyes'] = 'half'
    p['head_rot'] = (0.0, 0.05, 0.1)
    P.wag_tail(p, 1.0, _cyc(i, n))
    return p


def tip_bowl(i, n):
    p = P.crouch()
    k = [0.0, 1.0, 0.6, 0.0][i]
    P.move_paw(p, 'fr', dx=5.0 * k, dy=2.0 * k)
    p['eyes'] = 'half'
    return p


def scratch_window(i, n):
    p = P.hind_stand()
    a = [1.0, -1.0, 1.0, -1.0, 1.0, -1.0][i]
    p['paws'] = dict(p['paws'], fr=(4.8, 20.0 + 2.0 * a, 2.6), fl=(4.8, 20.0 - 2.0 * a, -2.6))
    p['eyes'] = 'half'
    p['ears'] = (0.2, 0.2)
    return p


def stare_down(i, n):
    p = P.sit()
    p['eyes'] = 'open'
    p['head_rot'] = (0.0, -0.12, 0.0)
    t = list(p['tail'])
    x, y, z = t[3]
    t[3] = (x, y + (0.8 if i == 2 else 0.0), z)
    p['tail'] = t
    return p


def fake_sleep_ambush(i, n):
    if i < 2:
        p = P.sleep_curled()
        p['eyes'] = 'closed' if i == 0 else 'half'
        return p
    seq = [P.crouch(), P.crouch(), P.jump(), P.fall()]
    p = seq[i - 2]
    p['eyes'] = 'wide'
    return p


def hide_ears_only(i, n):
    p = P.raise_cat(P.crouch(), -10.5)
    p['eyes'] = 'wide'
    p['ears'] = [(0.0, 0.0), (0.3, 0.0), (0.0, 0.0), (0.0, 0.3)][i]
    return p


def tail_flick_face(i, n):
    p = walk(i, n)
    P.wag_tail(p, 5.0, _cyc(i, n) * 2)
    p['eyes'] = 'half'
    return p


def guilty_freeze(i, n):
    p = P.stand()
    P.move_paw(p, 'fr', dx=1.4, dy=3.0)
    P.move(p, 'body', dy=-0.8)
    p['ears'] = (0.75, 0.75)
    p['eyes'] = 'wide'
    p['head_rot'] = (0.0, -0.05, [0.0, 0.0, 0.12, 0.12][i])
    return p


# --------------------------------------------------------------------- needy
def plead_eyes(i, n):
    p = P.sit()
    p['eyes'] = 'wide'
    p['blush'] = True
    p['head_rot'] = (0.0, 0.12, [0.15, 0.2, 0.2, 0.15][i])
    p['mouth'] = 'open' if i == 2 else None
    return p


def paw_tap(i, n):
    p = P.sit()
    k = [0.0, 1.0, 0.0, 1.0][i]
    p['paws'] = dict(p['paws'], fr=(2.8 + 4.4 * k, 1.95 + 3.6 * k, 2.6))
    p['knees'] = {'fr': (3.6 + 2.0 * k, 6.0 + 1.6 * k, 2.6)}
    p['eyes'] = 'wide'
    return p


def loud_meow(i, n):
    p = P.stand()
    p['head_rot'] = (0.0, [0.0, 0.25, 0.35, 0.35, 0.25, 0.0][i], 0.0)
    p['mouth'] = 'yawn' if i in (2, 3) else ('open' if i in (1, 4) else None)
    p['eyes'] = 'closed' if i in (2, 3) else 'open'
    return p


def hungry_meow_long(i, n):
    p = P.sit()
    p['mouth'] = 'open' if 1 <= i <= 6 else None
    p['eyes'] = 'wide' if i in (0, 7) else 'half'
    p['head_rot'] = (0.0, 0.2, 0.08 * math.sin(_cyc(i, n)))
    p['ears'] = (0.15, 0.15)
    return p


def belly_flop(i, n):
    t = [0.0, 0.25, 0.6, 1.0, 1.0, 1.0][i]
    p = P.blend(P.stand(), P.belly_up(), t)
    p['eyes'] = 'happy' if i >= 3 else 'open'
    return p


def bring_toy_drop(i, n):
    if i < 3:
        p = walk(i * 2, 8)
        P.add_prop(p, kind='mouse', pos=P.mouth_point(p, fwd=8.0, down=-6.2), yaw=0.4)
        return p
    p = P.sit()
    p['eyes'] = 'happy' if i >= 4 else 'open'
    P.add_prop(p, kind='mouse', pos=(10.0, 1.7, 1.0), yaw=0.8)
    return p


def point_at_bowl(i, n):
    p = P.sit()
    p['head_rot'] = ([0.0, 0.35, 0.6, 0.6, 0.35, 0.0][i], 0.0, 0.0)
    p['eyes'] = 'wide'
    return p


def sulk(i, n):
    p = P.sit()
    p['ears'] = (0.4, 0.4)
    p['eyes'] = 'half'
    P.wag_tail(p, 1.8, _cyc(i, n))
    return p


# ------------------------------------------------------------------ reactions
def mew_tiny(i, n):
    p = P.sit()
    p['mouth'] = 'open' if i == 1 else None
    p['eyes'] = 'wide'
    p['head_rot'] = (0.0, 0.1, 0.1)
    return p


def annoyed_tail_lash(i, n):
    p = P.stand()
    p['eyes'] = 'angry'
    p['ears'] = (0.7, 0.7)
    p['puff'] = 1.25
    P.wag_tail(p, 4.0, _cyc(i, n) * 2)
    return p


def ears_back(i, n):
    p = P.sit()
    k = [0.0, 0.5, 1.0, 1.0][i]
    p['ears'] = (k, k)
    p['eyes'] = 'angry' if k > 0.5 else 'open'
    return p


def happy_spin(i, n):
    p = P.stand()
    p['eyes'] = 'happy'
    P.lift_tail(p, 2.0)
    P.move(p, 'body', dy=1.2 * math.sin(math.pi * i / (n - 1)))
    P.move(p, 'head', dy=1.2 * math.sin(math.pi * i / (n - 1)))
    return P.yaw_all(p, _cyc(i, n))


def head_bob_music(i, n):
    p = P.sit()
    p['head_rot'] = (0.0, [0.0, -0.12, 0.0, -0.12][i], [0.12, 0.0, -0.12, 0.0][i])
    P.move(p, 'head', dy=[0.0, -0.6, 0.0, -0.6][i])
    p['eyes'] = 'happy'
    P.wag_tail(p, 1.4, _cyc(i, n))
    return p


def watch_typing(i, n):
    p = P.sit()
    p['head_rot'] = ([0.0, 0.12, 0.0, -0.12][i], -0.18, 0.0)
    p['ears'] = (0.0, 0.0)
    p['eyes'] = 'wide'
    return p


def paw_at_typing(i, n):
    p = P.sit()
    a = [0, 1, 0, 2][i]
    if a == 1:
        p['paws'] = dict(p['paws'], fr=(6.0, 4.2, 2.4))
    elif a == 2:
        p['paws'] = dict(p['paws'], fl=(6.0, 4.2, -2.4))
    p['head_rot'] = (0.0, -0.15, 0.0)
    p['eyes'] = 'wide'
    return p


def sniff(i, n):
    p = P.stand()
    p['head_rot'] = (0.0, -0.2 + [0, 0.05, 0, 0.05][i], 0.0)
    P.move(p, 'head', dx=0.8 + [0, 0.4, 0, 0.4][i], dy=-1.0)
    p['eyes'] = 'half'
    p['ears'] = (0.0, 0.0)
    return p


def thrown_flail(i, n):
    p = P.fall()
    a = _cyc(i, n) * 2
    for leg, off in (('fr', 0), ('fl', 1.5), ('br', 3), ('bl', 4.5)):
        P.move_paw(p, leg, dx=2.0 * math.sin(a + off), dy=2.0 * math.cos(a + off))
    p['puff'] = 1.5
    p['ears'] = (0.6, 0.6)
    return p


def dizzy(i, n):
    p = P.sit()
    a = _cyc(i, n)
    p['head_rot'] = (0.2 * math.sin(a), 0.0, 0.25 * math.cos(a))
    p['body_rot'] = (0.0, 0.95, 0.1 * math.sin(a))
    p['eyes'] = 'closed'
    p['tongue'] = 'out'
    return p


ANIMS.update({
    # idle & movement
    'look_up': A(look_up, 4, 6, False),
    'ear_twitch': A(ear_twitch, 4, 10, False),
    'tiptoe': A(tiptoe, 8, 8),
    'sneak_low': A(sneak_low, 6, 8),
    'trip_and_tumble': A(trip_and_tumble, 6, 8, False),
    'hop_down': A(hop_down, 4, 10, False),
    'hang_from_edge': A(hang_from_edge, 4, 6, anchor='ledge22'),
    'misjudged_jump_scramble': A(misjudged_jump_scramble, 6, 14, anchor='ledge22'),
    'climb_up_edge': A(climb_up_edge, 6, 8, False, anchor='ledge22'),
    # eating
    'eat_head_lowered': A(eat_head_lowered, 4, 6),
    'eat_lying_down': A(eat_lying_down, 4, 5),
    'chew_with_head_tilt': A(chew_with_head_tilt, 6, 8),
    'eat_treat_from_floor': A(eat_treat_from_floor, 6, 6, False),
    'eat_treat_from_cursor': A(eat_treat_from_cursor, 4, 5, False),
    'lick_creamy_treat': A(lick_creamy, 6, 8),
    'nibble_no_bowl': A(nibble_no_bowl, 4, 6),
    'gobble_hungry': A(gobble_hungry, 4, 12),
    'tongue_blep': A(tongue_blep, 4, 3),
    'drink_water_lapping': A(drink_water, 4, 10),
    'sniff_food_refuse': A(sniff_food_refuse, 6, 5, False),
    'beg_sit_pretty': A(beg_sit_pretty, 4, 6),
    # sleeping
    'sleep_doze_sitting': A(sleep_doze_sitting, 6, 3),
    'sleep_loaf': A(sleep_loaf, 4, 2),
    'sleep_donut': A(sleep_donut, 4, 2),
    'sleep_tail_over_nose': A(sleep_tail_over_nose, 4, 2),
    'sleep_side_stretched': A(sleep_side, 4, 2),
    'sleep_belly_up': A(sleep_belly_up, 4, 2),
    'sleep_upside_down': A(sleep_upside_down, 4, 2),
    'sleep_off_window_edge': A(sleep_ledge, 4, 2, anchor='ledge12'),
    'sleep_paw_over_eyes': A(sleep_paw_over_eyes, 4, 2),
    'sleep_in_box': A(sleep_in_box, 4, 2),
    'sleep_on_bed': A(sleep_on_bed, 4, 2),
    'dream_twitch': A(dream_twitch, 4, 6),
    # grooming
    'wash_face': A(wash_face, 6, 8),
    'groom_back': A(groom_back, 6, 6),
    'groom_belly_leg_up': A(groom_belly_leg_up, 6, 7),
    'shake_off': A(shake_off, 4, 14, False),
    # affection
    'chin_scratch': A(chin_scratch, 4, 5),
    'belly_rub': A(belly_rub, 4, 5),
    'belly_trap_grab': A(belly_trap_grab, 6, 12, False),
    'head_bonk': A(head_bonk, 4, 8, False),
    'rub_figure_eight': A(rub_figure_eight, 8, 9),
    'purr_leaning': A(purr_leaning, 4, 4),
    # play
    'double_paw_swat': A(double_paw_swat, 4, 12, False),
    'hind_leg_stand_swat': A(hind_leg_stand_swat, 4, 10),
    'bunny_kick_on_back': A(bunny_kick_on_back, 6, 14),
    'carry_toy_in_mouth': A(carry_toy_in_mouth, 8, 10),
    'toss_toy': A(toss_toy, 6, 10, False),
    'chase_tail_spin': A(chase_tail_spin, 8, 14),
    'tangled_in_yarn': A(tangled_in_yarn, 4, 5),
    'chatter': A(chatter, 4, 14),
    'peek_from_box': A(peek_from_box, 4, 4),
    'catnip_roll': A(catnip_roll, 6, 7),
    # naughty
    'swat_cursor': A(swat_cursor, 4, 12, False),
    'bite_cursor_run': A(bite_cursor_run, 4, 10, False),
    'push_off_edge_stare': A(push_off_edge_stare, 6, 4, False),
    'tip_bowl': A(tip_bowl, 4, 8, False),
    'scratch_window': A(scratch_window, 6, 12),
    'stare_down': A(stare_down, 4, 2),
    'fake_sleep_ambush': A(fake_sleep_ambush, 6, 8, False),
    'hide_ears_only': A(hide_ears_only, 4, 4),
    'tail_flick_face': A(tail_flick_face, 8, 10),
    'guilty_freeze': A(guilty_freeze, 4, 4, False),
    # needy
    'plead_eyes': A(plead_eyes, 4, 4),
    'paw_tap': A(paw_tap, 4, 8),
    'loud_meow': A(loud_meow, 6, 7, False),
    'hungry_meow_long': A(hungry_meow_long, 8, 6, False),
    'belly_flop': A(belly_flop, 6, 10, False),
    'bring_toy_drop': A(bring_toy_drop, 6, 6, False),
    'point_at_bowl': A(point_at_bowl, 6, 4, False),
    'sulk_back_turned': A(sulk, 4, 4),
    # reactions
    'mew_tiny': A(mew_tiny, 3, 8, False),
    'annoyed_tail_lash': A(annoyed_tail_lash, 6, 10),
    'ears_back': A(ears_back, 4, 8, False),
    'happy_spin': A(happy_spin, 8, 12, False),
    'head_bob_music': A(head_bob_music, 4, 6),
    'watch_typing': A(watch_typing, 4, 4),
    'paw_at_typing': A(paw_at_typing, 4, 10),
    'sniff': A(sniff, 4, 8),
    'thrown_flail': A(thrown_flail, 4, 12),
    'dizzy': A(dizzy, 6, 8),
})


# ---------------------------------------------------------- wall climbing (v2)
def climb_wall(i, n):
    return P.climb_wall(i / n)


def climb_wall_down(i, n):
    return P.climb_wall(1.0 - i / n)


def hang_below(i, n):
    p = P.hang_below()
    a = _cyc(i, n)
    P.move_paw(p, 'br', dx=1.2 * math.sin(a))
    P.move_paw(p, 'bl', dx=1.2 * math.sin(a + math.pi))
    P.wag_tail(p, 1.2, a)
    p['eyes'] = 'open' if i != 2 else 'half'
    return p


ANIMS.update({
    'climb_wall': A(climb_wall, 6, 8),
    'climb_wall_down': A(climb_wall_down, 6, 8),
    'hang_below': A(hang_below, 4, 4, anchor='ledge%d' % P.HANG_GRIP),
})


# ---------------------------------------------------------------- tricks (v3)
def high_five(i, n):
    p = P.sit()
    k = [0.4, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5][i]
    p['paws'] = dict(p['paws'], fr=(3.0 + 2.6 * k, 1.95 + 15.0 * k, 3.0 + 1.0 * k))
    p['knees'] = {'fr': (3.4 + 1.6 * k, 6.0 + 6.0 * k, 2.8)}
    p['beans'] = {'fr': (1.0, 0.1, 0.2)} if k > 0.9 else None
    p['eyes'] = 'happy' if k > 0.9 else 'open'
    p['head_rot'] = (0.0, 0.1, 0.12 * k)
    return p


def wave(i, n):
    p = P.sit()
    a = TAU * i / n
    p['paws'] = dict(p['paws'], fr=(4.6 + 0.6 * math.sin(a), 15.0 + 0.6 * math.cos(a * 2), 3.4 + 2.0 * math.sin(a)))
    p['knees'] = {'fr': (4.4, 11.0, 3.0)}
    p['beans'] = {'fr': (1.0, 0.1, 0.2)}
    p['eyes'] = 'happy'
    p['head_rot'] = (0.0, 0.05, 0.12 * math.sin(a))
    P.wag_tail(p, 1.2, a)
    return p


def shake_paw(i, n):
    p = P.sit()
    up = [0.0, 1.0, 0.6, 1.0, 0.6, 1.0][i]
    p['paws'] = dict(p['paws'], fr=(8.0, 6.0 + 1.2 * up, 2.6))
    p['knees'] = {'fr': (5.4, 8.4, 2.6)}
    p['eyes'] = 'open' if i == 0 else 'happy'
    return p


def act_pretty(i, n):
    p = P.sit_pretty()
    a = TAU * i / n
    p['head_rot'] = (0.0, 0.12, 0.2 * math.sin(a))
    p['eyes'] = ['open', 'half', 'closed', 'half', 'open', 'happy'][i]
    p['blush'] = True
    P.wag_tail(p, 0.8, a)
    return p


def play_dead(i, n):
    p = P.lying_side()
    p['eyes'] = 'closed' if i != 2 else 'half'          # a sneaky peek
    p['tongue'] = 'out'
    p['paws'] = dict(p['paws'], fr=(12.8, 4.6, 3.6), br=(-13.8, 4.4, 3.4))
    return p


def bow(i, n):
    p = P.stretch()
    p['eyes'] = 'open' if i < 3 else 'happy'
    p['mouth'] = None
    P.wag_tail(p, 1.4, TAU * i / n)
    return p


def roll_over(i, n):
    stages = [P.stand(), P.loaf(), P.lying_side(), P.belly_up(), P.upside_down(), P.belly_up(),
              P.lying_side(), P.stand()]
    p = stages[i]
    p['eyes'] = 'happy' if 2 <= i <= 5 else 'open'
    return p


ANIMS.update({
    'high_five': A(high_five, 7, 5, False),
    'wave': A(wave, 6, 8),
    'shake_paw': A(shake_paw, 6, 5, False),
    'act_pretty': A(act_pretty, 6, 4),
    'play_dead': A(play_dead, 4, 2),
    'bow': A(bow, 4, 4),
    'roll_over': A(roll_over, 8, 7, False),
})
