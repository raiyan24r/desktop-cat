"""Windows: climbing onto them, getting down, investigating new ones, hanging off maximised ones."""
import math
import random

from .. import config
from .common import clamp


class Windows:
    def t_climb(self, rect=None):
        yield
        self.cooled('climb', random.uniform(90, 200))
        target = rect or self.app.climbable_window(self.x, self.y)
        if not target:
            return
        xid, (wx, wy, ww, wh) = target
        P = self.app.scale
        tx = clamp(self.x, wx + 20 * P, wx + ww - 20 * P)
        yield from self.walk_to(tx, 'walk')
        height = self.y - wy
        l, t, r, b = self.app.desk.area_at(self.x, self.y - 10)
        if height > 0.8 * (b - t) or height < 30:
            return                                  # out of reach
        self.face_to(tx + self.facing)
        yield from self.play_once('look_up', self.front_view())
        if height > config.SPEC['movement']['jump']['max_height_screen_px']:
            yield from self.play_once('butt_wiggle', self.side_view())   # hesitates before big jumps
        if random.random() < config.SPEC['movement']['clumsiness']['misjudged_jump_chance']:
            yield from self.jump_arc(self.x + self.facing * 10, wy + 6 * P, None, dur=0.45)
            self.set_surface(xid)
            self.y = wy
            self.play('misjudged_jump_scramble', self.side_view())
            yield from self.wait(1.4)
            yield from self.play_once('climb_up_edge', self.side_view())
        else:
            yield from self.jump_arc(self.x + self.facing * 12, wy, xid)

    def t_hop_down_inner(self):
        if not self.surface:
            return
        left, right, _ = self.bounds()
        g = self.app.window_geom(self.surface)
        edge = left if self.x - left < right - self.x else right
        yield from self.walk_to(edge, 'walk')
        out = edge + (-1 if edge == left else 1) * 30 * self.app.scale
        fl, fr, floor, _ = self.app.surface_at(out, (g[1] if g else self.y) + 4, windows=True)
        self.face_to(out)
        yield from self.play_once('hop_down', self.side_view())
        yield from self.jump_arc(out, floor, None, dur=0.5)
        _, _, floor2, xid = self.app.surface_at(self.x, self.y - 2)
        self.set_surface(xid)

    def t_hop_down(self):
        yield
        if random.random() < 0.5:
            yield from self.climb_down_window()
        else:
            yield from self.t_hop_down_inner()

    def t_investigate(self, rect):
        yield
        x, y, w, h = rect
        tx = x + w / 2 if not (x <= self.x <= x + w) else self.x
        P = self.app.scale
        if self.surface:
            yield from self.t_hop_down_inner()
        yield from self.walk_to(clamp(tx, x + 20 * P, x + w - 20 * P), 'trot')
        yield from self.play_for('sniff', self.side_view(), 2.5)
        if random.random() < 0.4:
            yield from self.play_once('bat_paw', self.side_view())
        yield from self.play_once('look_up', self.front_view())

    def climb_down_window(self):
        """Hang off the edge of the window Gizmo is on and climb down its side."""
        if not self.surface:
            return
        g = self.app.window_geom(self.surface)
        if not g:
            return
        left, right, _ = self.bounds()
        go_left = self.x - left < right - self.x
        yield from self.walk_to(left if go_left else right, 'walk')
        edge_x = g[0] if go_left else g[0] + g[2]
        wall = 1 if go_left else -1            # the window side is beside Gizmo
        _, _, floor, _ = self.app.surface_at(edge_x - wall * 20, g[1] + 4)
        self.face_to(edge_x)
        yield from self.wall_descend(edge_x, g[1], floor, wall)

    def maximized_window(self):
        """A maximised/fullscreen window on Gizmo's display (the focused one first, else the topmost)."""
        cur = self.current_monitor()
        if not cur:
            return None
        l, t, r, b = cur['wa']

        def fits(rect):
            x, y, w, h = rect
            return y <= t + 60 and w >= 0.8 * (r - l) and l - 5 <= x and x + w <= r + 5
        active = self.app.active_window_rect()
        if active and fits(active):
            return active
        for rect in reversed(list(self.app.windows.values())):      # stacking order: last is on top
            if fits(rect):
                return rect
        return None

    def t_hang_top(self):
        """Climb a maximised/fullscreen window's side edge and dangle from its top edge."""
        yield
        self.cooled('hang_top', random.uniform(240, 600))
        rect = self.maximized_window()
        if not rect:
            return
        P = self.app.scale
        x, y, w, h = rect
        wall = -1 if self.x < x + w / 2 else 1
        edge_x = x if wall < 0 else x + w
        floor = self.bounds()[2]
        yield from self.walk_to_edge(edge_x, wall)
        yield from self.play_once('look_up', self.front_view())
        yield from self.wall_climb(edge_x, y, wall)
        # dangle from the top edge (head tucked under, so it works at the very top of the screen)
        self.y = y
        self.x = clamp(self.x - wall * 10 * P, x + 16 * P, x + w - 16 * P)
        self.play('hang_below', 'front')
        hang = random.uniform(6, 14)
        tt = 0.0
        while tt < hang:
            dt = yield
            tt += dt
            self.x = clamp(self.x + math.sin(tt * 0.8) * 10 * dt, x + 16 * P, x + w - 16 * P)
        if random.random() < 0.5:
            yield from self.wall_descend(edge_x, y, floor, wall, hang_first=False)
        else:
            self.climbing = False
            self.say('!', 1)
            self.airborne = True
            self.vy = 0.0
