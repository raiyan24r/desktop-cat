"""Walls and multiple monitors: climbing screen edges and travelling between displays."""
import random

from .. import config
from .common import clamp


class Displays:
    def wall_side(self, x):
        """Which way the nearest screen edge is from x: +1 right, -1 left."""
        cur = self.current_monitor()
        if not cur:
            return self.facing
        l, t, r, b = cur['g']
        return 1 if (r - x) < (x - l) else -1

    def wall_x(self, edge_x, wall, anim='climb_wall'):
        """Gizmo's x so that the paws touch a wall at edge_x (wall = +1 right of Gizmo, -1 left)."""
        P = self.app.scale
        x0, x1 = self.app.sprite_cols(anim, 'right' if wall > 0 else 'left')
        return edge_x - (x1 + 1 - 24) * P if wall > 0 else edge_x + (24 - x0) * P

    def wall_climb(self, edge_x, grip_y, wall, speed=150):
        """Climb straight up a wall at edge_x until the front paws reach grip_y."""
        from ..poses import WALL_REACH
        P = self.app.scale
        self.climbing = True
        self.surface = None
        self.facing = wall
        self.x = self.wall_x(edge_x, wall)
        self.play('climb_wall', self.side_view())
        while self.y - WALL_REACH * P > grip_y:
            dt = yield
            self.y = max(grip_y + WALL_REACH * P, self.y - speed * P / 3 * dt)

    def wall_descend(self, edge_x, top_y, floor_y, wall, speed=160, hang_first=True):
        """Lower over an edge at top_y and climb down the wall at edge_x to floor_y."""
        from ..poses import WALL_REACH
        P = self.app.scale
        self.climbing = True
        self.surface = None
        if hang_first:
            self.y = top_y
            self.play('hang_from_edge', 'front', restart=True)
            yield from self.wait(0.9)
        self.facing = wall
        self.x = self.wall_x(edge_x, wall, 'climb_wall_down')
        self.y = top_y + WALL_REACH * P
        self.play('climb_wall_down', self.side_view())
        while self.y < floor_y:
            dt = yield
            self.y = min(floor_y, self.y + speed * P / 3 * dt)
        self.climbing = False
        self.y = floor_y
        self.facing = -wall                        # turn away from the wall
        yield from self.play_once('land', self.side_view())

    def walk_to_edge(self, edge_x, wall):
        """Walk on the floor right up to a wall at edge_x (bypassing the usual edge margin)."""
        P = self.app.scale
        yield from self.walk_to(edge_x - wall * 30 * P, 'walk')
        target = self.wall_x(edge_x, wall, 'walk') if 'walk' in self.app.meta else edge_x
        self.facing = wall
        t = 0.0
        while abs(self.x - target) > 2 and t < 3:
            dt = yield
            t += dt
            self.x += wall * min(abs(self.x - target), 40 * P / 3 * dt)
            self.play('walk', self.side_view())

    def current_monitor(self):
        for m in self.app.desk.monitors():
            l, t, r, b = m['g']
            if l <= self.x < r and t <= self.y - 10 < b:
                return m
        return None

    def neighbors(self, cur=None):
        """Displays reachable from `cur` (default: Gizmo's display): [('side'|'up'|'down', direction, monitor)]."""
        cur = cur or self.current_monitor()
        if not cur:
            return []
        cl, ct, cr, cb = cur['g']
        out = []
        for m in self.app.desk.monitors():
            if m['g'] == cur['g']:
                continue
            l, t, r, b = m['g']
            if (abs(l - cr) <= 2 or abs(r - cl) <= 2) and t < cb and b > ct:
                out.append(('side', 1 if abs(l - cr) <= 2 else -1, m))
            elif abs(b - ct) <= 2 and l < cr and r > cl:
                out.append(('up', 0, m))
            elif abs(t - cb) <= 2 and l < cr and r > cl:
                out.append(('down', 0, m))
        return out

    @staticmethod
    def map_x(x, src, dst):
        """Where x on display src sits physically on the stacked display dst.
        Uses real widths in mm and assumes the two are centred on each other."""
        sl, _, sr, _ = src['g']
        dl, _, dr, _ = dst['g']
        mm = (x - sl) / (sr - sl) * src['mm'] + (dst['mm'] - src['mm']) / 2
        return dl + mm / dst['mm'] * (dr - dl)

    def t_travel(self):
        """Wander over to a neighbouring display."""
        yield
        self.cooled('travel', random.uniform(150, 360))
        if self.surface:
            yield from self.t_hop_down_inner()
        opts = self.neighbors()
        cur = self.current_monitor()
        if not opts or not cur:
            return
        kind, side, mon = random.choice(opts)
        yield from self.travel_to(kind, side, cur, mon)

    def travel_to(self, kind, side, cur, mon):
        P = self.app.scale
        m = 14 * P
        cl, ct, cr, cb = cur['wa']
        gl, gt, gr, gb = cur['g']
        nl, nt, nr, nb = mon['wa']
        if kind == 'side':
            edge = cr - m if side > 0 else cl + m
            yield from self.walk_to(edge, 'trot')
            tx = nl + 2 * m if side > 0 else nr - 2 * m
            rise = self.y - nb
            self.face_to(tx)
            if rise > config.SPEC['movement']['jump']['max_height_screen_px'] * 1.5:
                wall_x = gr if side > 0 else gl
                yield from self.walk_to_edge(wall_x, side)
                yield from self.wall_climb(wall_x, nb, side)
                self.climbing = False
                self.x, self.y = tx, nb
                yield from self.play_once('land', self.side_view())
            else:
                if rise > 0:
                    yield from self.play_once('butt_wiggle', self.side_view())
                yield from self.jump_arc(tx, nb, None)
        elif kind == 'up':
            # climb the nearer side edge of this display up to its top...
            wall = -1 if self.x - gl < gr - self.x else 1
            wall_x = gl if wall < 0 else gr
            yield from self.walk_to_edge(wall_x, wall)
            yield from self.play_once('look_up', self.front_view())
            yield from self.wall_climb(wall_x, gt, wall)
            # ...and pull up onto the display above wherever that edge physically meets it
            self.climbing = False
            ml, mt, mr, mb = mon['wa']
            self.x = clamp(self.map_x(wall_x, cur, mon), ml + m, mr - m)
            self.y = nb
            self.facing = -wall
            yield from self.play_once('climb_up_edge', 'front')
        else:  # down: find where an edge of the display below physically sits on this one
            dl, dt_, dr, db = mon['g']
            choices = []
            for wall, ex in ((-1, dl), (1, dr)):
                above_x = self.map_x(ex, mon, cur)
                if cl + m <= above_x <= cr - m:
                    choices.append((abs(above_x - self.x), wall, ex, above_x))
            if not choices:
                return
            _, wall, ex, above_x = min(choices)
            yield from self.walk_to(above_x, 'walk')
            self.face_to(above_x + wall)
            yield from self.hang_then_descend(ex, dt_, nb, wall)
        self.say(random.choice(['!', 'heart']), 1.2)

    def hang_then_descend(self, edge_x, lower_top, floor_y, wall):
        """Hang over the floor edge of this display, then climb down the display below."""
        self.climbing = True
        self.play('hang_from_edge', 'front', restart=True)
        yield from self.wait(1.0)
        yield from self.wall_descend(edge_x, lower_top, floor_y, wall, hang_first=False)
