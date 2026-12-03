"""Gizmo the kitten: geometry for each of the 6 views (standing pose for now).

Kitten proportions: small overall, moderately large head, very big eyes,
short button muzzle, wide-set rounded ears, stubby legs, short tapered tail,
round pudgy body, baby-fluff tufts.

Asymmetric markings (so left/right views aren't plain mirrors):
  * cat's RIGHT ear has a little white tip
  * cat's LEFT front sock has an orange toe spot
  * the white nose blaze leans to the cat's right
"""
from .pixelart import Canvas, in_ellipse, stamp

VIEWS = ('right', 'front_right', 'front', 'front_left', 'left', 'back')

# ------------------------------------------------------------- face stamps
EYES = {
    'open': ['.KKK.',
             'KSSPK',
             'KSPPK',
             'KPPPK',
             'KIPIK',
             '.KKK.'],
    'narrow': ['.KK.',
               'KSPK',
               'KPPK',
               'KPPK',
               'KIIK',
               '.KK.'],
    'profile': ['.KK.',
                'KSPK',
                'KSPK',
                'KPPK',
                'KIJK',
                '.KK.'],
    'happy': ['.....',
              '.....',
              '.KKK.',
              'K...K',
              '.....',
              '.....'],
    'closed': ['.....',
               '.....',
               '.....',
               'K...K',
               '.KKK.',
               '.....'],
}
EYE_KEYS = {'S': 'SH', 'P': 'PU', 'I': 'IR', 'J': 'IRS'}


def _eye(grid, x, y, kind, mirror, narrow=False, profile=False):
    if kind == 'open':
        rows = EYES['profile'] if profile else EYES['narrow'] if narrow else EYES['open']
    else:
        rows = EYES[kind]
        if narrow or profile:
            rows = [r[:4] for r in rows]
    stamp(grid, x, y, rows, mirror, EYE_KEYS)


# --------------------------------------------------------------- materials
def _socks(y0):
    def m(x, y, t=0):
        return 'W' if y >= y0 else 'O'
    return m


def _toe_spot_sock(y0, x_spot):
    def m(x, y, t=0):
        if y >= y0:
            return 'O' if (y == y0 and x == x_spot) else 'W'
        return 'O'
    return m


def _tail_mat(x, y, t):
    if t > 0.85:
        return 'O'
    return 'ST' if (t * 3.6) % 1.0 > 0.6 else 'O'


def _ear(cv, pts, inner, part, z, far=False, white_tip=False):
    tip_y = min(p[1] for p in pts)

    def m(x, y, t=0):
        return 'W' if white_tip and y < tip_y + 1.6 else 'O'
    cv.poly(pts, part, z, m)
    if inner:
        cv.poly(inner, part + '_in', z + 0.1, 'IE')
        cv.noline.add((part, part + '_in'))
    if far:
        cv.far.update({part, part + '_in'})


def _tuft(cv, pts, part, z, mat='O'):
    """Little 1px fluff bumps added to a part's silhouette (cat-space coords)."""
    for x, y in pts:
        px = 47 - x if cv.mirror else x
        cv.put(px, y, part, z, mat)


# ------------------------------------------------------------------- views
def draw_side(mirror=False, eyes='open'):
    """Profile facing right (mirror=True -> facing left, showing the cat's left side)."""
    cv = Canvas(mirror)
    left_side = mirror
    cv.stroke([(15, 36.5), (10, 36.5), (8.2, 32), (9.6, 28.6)], 1.8, 1.35, 'tail', 0.5, _tail_mat)
    cv.stroke([(25.0, 40.5), (25.0, 44.6)], 1.9, 1.9, 'leg_ff', 1.0, _socks(43))
    cv.stroke([(19.2, 40.5), (19.2, 44.6)], 1.9, 1.9, 'leg_fb', 1.0, _socks(43))
    cv.far.update({'leg_ff', 'leg_fb'})

    def body_m(x, y, t=0):
        if y >= 41 or (x >= 25 and y >= 37):
            return 'W'
        if y < 37 and 15 <= x <= 25 and (x + (y - 33)) % 4 == 0:
            return 'ST'
        return 'O'
    cv.ellipse(22, 37.9, 8.6, 4.8, 'body', 2.0, body_m)
    _tuft(cv, [(28, 37), (29, 38)], 'body', 2.0, 'W')            # chest fluff

    cv.stroke([(16.6, 40.5), (16.5, 44.6)], 2.0, 2.0, 'leg_nb', 2.4, _socks(43))
    cv.ellipse(17.0, 38.6, 4.2, 4.3, 'thigh', 2.5,
               lambda x, y, t=0: 'W' if y >= 42 else ('ST' if (x, y) in ((15, 36), (14, 37), (14, 38)) else 'O'))
    cv.noline.add(('thigh', 'leg_nb'))
    front_m = _toe_spot_sock(43, 28) if left_side else _socks(43)
    cv.stroke([(27.6, 40.0), (27.7, 44.6)], 2.0, 2.0, 'leg_nf', 3.0, front_m)
    cv.noline.add(('body', 'leg_nf'))

    _ear(cv, [(23.6, 26.5), (24.6, 20.2), (26.0, 19.6), (28.6, 23.5)],
         [(25.0, 24.8), (25.4, 21.6), (27.2, 23.6)], 'ear_f', 3.4, far=True, white_tip=left_side)
    _ear(cv, [(27.4, 24.6), (29.4, 18.8), (31.0, 18.4), (34.2, 23.4)],
         [(29.0, 23.6), (30.2, 20.6), (32.4, 23.2)], 'ear_n', 3.6, white_tip=not left_side)

    def head_m(x, y, t=0):
        if in_ellipse(x, y, 36.0, 33.0, 3.6, 2.9) or (y >= 35 and x >= 28):
            return 'W'
        if x in (26, 28) and 23 <= y <= 24:
            return 'ST'
        if y == 31 and 24 <= x <= 25:
            return 'ST'
        return 'O'
    cv.ellipse(30.5, 30.2, 8.0, 7.0, 'head', 4.0, head_m)
    cv.ellipse(36.0, 32.6, 3.0, 2.5, 'head', 4.0, head_m)        # button muzzle
    cv.ellipse(29.5, 34.2, 5.6, 2.9, 'head', 4.0, head_m)        # cheek fluff
    _tuft(cv, [(22, 31), (23, 34)], 'head', 4.0)                # cheek tufts
    cv.noline.add(('head', 'ear_n_in'))

    g = cv.finish()
    m = mirror
    _eye(g, 32, 27, eyes, m, profile=True)
    stamp(g, 38, 31, ['PK', 'K.'], m, {'P': 'PK'})               # nose
    stamp(g, 37, 33, ['L'], m)                                   # mouth
    stamp(g, 33, 33, ['B'], m, {'B': 'BL'})                      # blush
    stamp(g, 39, 33, ['.L', 'L.'], m)                            # whiskers
    stamp(g, 39, 35, ['LL'], m)
    return g


def draw_front(eyes='open'):
    cv = Canvas(False)
    cv.stroke([(30.5, 43.2), (35.2, 43.6), (36.6, 39.4), (35.6, 35.6)], 1.8, 1.35, 'tail', 0.3, _tail_mat)
    for side, cx, lx in (('l', 18.4, 17.8), ('r', 30.6, 31.2)):
        cv.ellipse(cx, 41.6, 3.0, 3.3, 'thigh_' + side, 1.2, 'O')
        cv.stroke([(lx, 42.5), (lx, 44.6)], 1.8, 1.8, 'leg_b' + side, 1.4, _socks(43))
        cv.far.update({'thigh_' + side, 'leg_b' + side})
        cv.noline.add(('thigh_' + side, 'leg_b' + side))

    def body_m(x, y, t=0):
        return 'W' if abs(x + 0.5 - 24.5) < 5.0 else 'O'
    cv.ellipse(24.5, 39.6, 7.4, 4.6, 'body', 2.0, body_m)
    cv.stroke([(21.7, 41.0), (21.7, 44.6)], 1.95, 1.95, 'leg_fr', 3.0, 'W')
    cv.stroke([(27.3, 41.0), (27.3, 44.6)], 1.95, 1.95, 'leg_fl', 3.0, _toe_spot_sock(43, 27))

    _ear(cv, [(15.6, 27.5), (16.2, 20.0), (18.0, 19.2), (21.8, 23.2)],
         [(17.1, 25.4), (17.4, 21.6), (20.0, 23.6)], 'ear_r', 3.5, white_tip=True)
    _ear(cv, [(33.4, 27.5), (32.8, 20.0), (31.0, 19.2), (27.2, 23.2)],
         [(31.9, 25.4), (31.6, 21.6), (29.0, 23.6)], 'ear_l', 3.5)

    def head_m(x, y, t=0):
        if in_ellipse(x, y, 24.5, 34.6, 4.6, 3.1):
            return 'W'
        if 28 <= y <= 33 and 23.2 - (33 - y) * 0.15 <= x + 0.5 <= 25.6 - (33 - y) * 0.3:
            return 'W'
        if (x, y) in ((22, 23), (22, 24), (24, 22), (24, 23), (26, 23), (26, 24),
                      (16, 30), (17, 30), (16, 32), (32, 30), (31, 30), (32, 32)):
            return 'ST'
        return 'O'
    cv.ellipse(24.5, 29.9, 8.7, 7.3, 'head', 4.0, head_m)
    cv.ellipse(24.5, 32.8, 9.5, 4.3, 'head', 4.0, head_m)         # chubby cheeks
    _tuft(cv, [(24, 22), (23, 22)], 'head', 4.0)                 # head fluff
    _tuft(cv, [(14, 32), (34, 32), (14, 34), (34, 34)], 'head', 4.0)
    _tuft(cv, [(23, 37), (25, 37), (24, 38)], 'head', 4.0, 'W')   # chin/chest fluff
    cv.noline.update({('head', 'ear_r_in'), ('head', 'ear_l_in')})

    g = cv.finish()
    _eye(g, 18, 28, eyes, False)
    _eye(g, 26, 28, eyes, False)
    stamp(g, 23, 33, ['PPP', '.P.'], False, {'P': 'PK'})
    stamp(g, 22, 35, ['.L.L.'], False)
    stamp(g, 17, 34, ['BB'], False, {'B': 'BL'})
    stamp(g, 30, 34, ['BB'], False, {'B': 'BL'})
    stamp(g, 11, 33, ['LL.', '..L', '.LL'], False)
    stamp(g, 35, 33, ['.LL', 'L..', 'LL.'], False)
    stamp(g, 20, 45, ['L.L'], False)
    stamp(g, 26, 45, ['L.L'], False)
    return g


def draw_three_quarter(mirror=False, eyes='open'):
    """Front 3/4 facing right (mirror -> front-left)."""
    cv = Canvas(mirror)
    left_side = mirror
    cv.stroke([(14.6, 37.5), (10, 37.5), (8.2, 33), (9.6, 29.6)], 1.8, 1.35, 'tail', 0.5, _tail_mat)
    cv.stroke([(19.6, 41.5), (19.6, 44.6)], 1.9, 1.9, 'leg_fb', 1.0, _socks(43))
    cv.far.add('leg_fb')

    def body_m(x, y, t=0):
        if y >= 42 or (x >= 25 and y >= 36):
            return 'W'
        if y < 38 and 14 <= x <= 24 and (x + (y - 34)) % 4 == 0:
            return 'ST'
        return 'O'
    cv.ellipse(22.0, 38.9, 8.4, 4.9, 'body', 2.0, body_m)
    cv.stroke([(16.6, 41.0), (16.5, 44.6)], 2.0, 2.0, 'leg_nb', 2.4, _socks(43))
    cv.ellipse(17.0, 39.4, 3.9, 4.0, 'thigh', 2.5,
               lambda x, y, t=0: 'W' if y >= 43 else ('ST' if (x, y) in ((15, 37), (14, 38)) else 'O'))
    cv.noline.add(('thigh', 'leg_nb'))
    right_m = _socks(43)
    left_m = _toe_spot_sock(43, 30)
    near_m, far_m = (left_m, right_m) if left_side else (right_m, left_m)
    cv.stroke([(30.2, 41.0), (30.3, 44.6)], 1.95, 1.95, 'leg_f2', 2.8, far_m)
    cv.stroke([(25.6, 41.2), (25.6, 44.6)], 1.95, 1.95, 'leg_f1', 3.0, near_m)

    _ear(cv, [(20.4, 27.0), (21.0, 19.6), (22.8, 18.9), (26.4, 22.8)],
         [(21.9, 25.0), (22.2, 21.3), (24.6, 23.2)], 'ear_b', 3.4, white_tip=not left_side)
    _ear(cv, [(31.4, 22.6), (34.6, 18.9), (36.4, 19.5), (37.2, 27.0)],
         [(32.8, 23.2), (35.0, 21.3), (35.8, 25.0)], 'ear_a', 3.5, white_tip=left_side)

    def head_m(x, y, t=0):
        if in_ellipse(x, y, 30.6, 34.6, 4.4, 3.1):
            return 'W'
        if 28 <= y <= 33 and 29.2 - (33 - y) * 0.2 <= x + 0.5 <= 31.4 - (33 - y) * 0.3:
            return 'W'
        if (x, y) in ((26, 23), (26, 24), (28, 22), (28, 23), (30, 23), (30, 24),
                      (21, 30), (22, 30), (21, 32)):
            return 'ST'
        return 'O'
    cv.ellipse(28.6, 29.9, 8.6, 7.3, 'head', 4.0, head_m)
    cv.ellipse(29.0, 32.8, 9.2, 4.3, 'head', 4.0, head_m)
    _tuft(cv, [(28, 22), (27, 22)], 'head', 4.0)
    _tuft(cv, [(19, 33), (19, 35), (38, 33)], 'head', 4.0)
    _tuft(cv, [(29, 37), (31, 37), (30, 38)], 'head', 4.0, 'W')
    cv.noline.update({('head', 'ear_a_in'), ('head', 'ear_b_in')})

    g = cv.finish()
    m = mirror
    _eye(g, 24, 28, eyes, m, narrow=True)
    _eye(g, 31, 28, eyes, m)
    stamp(g, 29, 33, ['PPP', '.P.'], m, {'P': 'PK'})
    stamp(g, 28, 35, ['.L.L.'], m)
    stamp(g, 24, 34, ['B'], m, {'B': 'BL'})
    stamp(g, 35, 34, ['BB'], m, {'B': 'BL'})
    stamp(g, 39, 33, ['.LL', 'L..', 'LL.'], m)
    stamp(g, 24, 45, ['L.L'], m)
    return g


def draw_back():
    cv = Canvas(False)

    def body_m(x, y, t=0):
        if (y == 35 and abs(x + 0.5 - 24.5) < 5) or (y == 38 and abs(x + 0.5 - 24.5) < 6):
            return 'ST'
        if x == 24 and 33 <= y <= 40:
            return 'ST'
        return 'O'
    cv.stroke([(22.0, 42.5), (22.0, 44.6)], 1.8, 1.8, 'leg_fr', 1.0, _socks(43))
    cv.stroke([(27.0, 42.5), (27.0, 44.6)], 1.8, 1.8, 'leg_fl', 1.0, _socks(43))
    cv.far.update({'leg_fr', 'leg_fl'})
    cv.ellipse(24.5, 39.2, 7.8, 5.0, 'body', 2.0, body_m)
    for side, cx in (('l', 19.9), ('r', 29.1)):
        cv.ellipse(cx, 41.4, 3.3, 3.3, 'thigh_' + side, 2.5, lambda x, y, t=0: 'W' if y >= 44 else 'O')
        cv.stroke([(cx, 43.0), (cx, 44.6)], 1.95, 1.95, 'leg_b' + side, 2.4, 'W')
        cv.noline.add(('thigh_' + side, 'leg_b' + side))

    _ear(cv, [(15.6, 27.5), (16.2, 20.0), (18.0, 19.2), (21.8, 23.2)], None, 'ear_l', 3.5)
    _ear(cv, [(33.4, 27.5), (32.8, 20.0), (31.0, 19.2), (27.2, 23.2)], None, 'ear_r', 3.5, white_tip=True)

    def head_m(x, y, t=0):
        if (x in (22, 26) and 23 <= y <= 25) or (x == 24 and 22 <= y <= 27) \
                or (x in (16, 17) and y == 30) or (x in (31, 32) and y == 30):
            return 'ST'
        return 'O'
    cv.ellipse(24.5, 29.6, 8.7, 7.3, 'head', 4.0, head_m)
    cv.ellipse(24.5, 32.4, 9.5, 4.2, 'head', 4.0, head_m)
    _tuft(cv, [(24, 22), (25, 22)], 'head', 4.0)
    _tuft(cv, [(14, 32), (34, 32)], 'head', 4.0)
    cv.stroke([(27.5, 41.8), (31.6, 42.6), (33.2, 39.2), (32.6, 35.2)], 1.85, 1.35, 'tail', 5.0, _tail_mat)

    g = cv.finish()
    stamp(g, 19, 44, ['B.B'], False, {'B': 'BE'})
    stamp(g, 28, 44, ['B.B'], False, {'B': 'BE'})
    stamp(g, 12, 33, ['LL'], False)
    stamp(g, 35, 33, ['LL'], False)
    return g


def draw(view, eyes='open'):
    if view == 'right':
        return draw_side(False, eyes)
    if view == 'left':
        return draw_side(True, eyes)
    if view == 'front':
        return draw_front(eyes)
    if view == 'front_right':
        return draw_three_quarter(False, eyes)
    if view == 'front_left':
        return draw_three_quarter(True, eyes)
    if view == 'back':
        return draw_back()
    raise ValueError(view)
