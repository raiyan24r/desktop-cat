"""Props as their own small always-on-top windows: bowl, treats, toys, laser, feather, box, bed."""
import math
import random
import time

import cairo

from .host import PetWindow
from .pixelart import RGB
from .props import render_props

GRAVITY = 1800.0


def _grid_surface(grid):
    """Crop a palette grid to its content and return (surface, w, h, foot_x, foot_y)."""
    rows = [y for y, r in enumerate(grid) if any(r)]
    cols = [x for r in grid for x, k in enumerate(r) if k]
    if not rows:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)
        return s, 1, 1
    y0, y1, x0, x1 = rows[0], rows[-1], min(cols), max(cols)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(s)
    for y in range(h):
        for x in range(w):
            k = grid[y0 + y][x0 + x]
            if k:
                r, g, b = RGB[k]
                cr.set_source_rgb(r / 255, g / 255, b / 255)
                cr.rectangle(x, y, 1, 1)
                cr.fill()
    return s, w, h


_CACHE = {}


def sprite(key):
    """Pixel-art surfaces for props, rendered once with the same rig as Gizmo."""
    if key in _CACHE:
        return _CACHE[key]
    o = (0.0, 0.0, 0.0)
    specs = {
        'bowl_full': [dict(kind='bowl', pos=o, fill=1.0)],
        'bowl_half': [dict(kind='bowl', pos=o, fill=0.5)],
        'bowl_empty': [dict(kind='bowl', pos=o, fill=0.0)],
        'bowl_tipped': [dict(kind='bowl', pos=o, tipped=True)],
        'fish': [dict(kind='treat', pos=(0, 1.4, 0))],
        'chicken': [dict(kind='chicken', pos=(0, 1.6, 0))],
        'creamy': [dict(kind='creamy', pos=(-2.5, 1.0, 0), angle=0.25)],
        'catnip': [dict(kind='catnip', pos=(0, 1.0, 0))],
        'mouse': [dict(kind='mouse', pos=(0, 1.7, 0), yaw=0.6)],
        'jingle': [dict(kind='jingle', pos=(0, 2.0, 0))],
        'feather': [dict(kind='feather', pos=(0, 2.6, 0))],
        'box': [dict(kind='box', pos=o, size=(24.0, 9.0, 17.0))],
        'bed': [dict(kind='bed', pos=o)],
    }
    if key.startswith('yarn'):
        spin = int(key[4:] or 0) * 0.7
        grid = render_props([dict(kind='yarn', pos=(0, 3.2, 0), spin=spin, strand=False)])
    else:
        grid = render_props(specs[key])
    _CACHE[key] = _grid_surface(grid)
    return _CACHE[key]


class Prop:
    """A thing on the desktop. x = centre, y = bottom (resting point)."""
    PHYSICS = {'yarn', 'mouse', 'jingle', 'fish', 'chicken', 'catnip', 'creamy', 'bowl'}
    TOYS = {'yarn', 'mouse', 'jingle'}
    TREATS = {'fish', 'chicken', 'catnip', 'creamy'}

    def __init__(self, app, kind, x, y, interactive=True):
        self.app = app
        self.kind = kind
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.airborne = True
        self.spin = 0.0
        self.food = 1.0 if kind == 'bowl' else 0.0
        self.tipped = False
        self.held_by_cursor = kind in self.TREATS or kind in ('laser', 'feather')
        self.carried = False         # in Gizmo's mouth / hidden by an animation
        self.dragging = None
        self.born = time.monotonic()
        self.last_kick = 0.0
        self.alive = True
        P = app.scale
        size = 26 * P if kind not in ('box', 'bed') else 36 * P
        if kind == 'laser':
            size = 9 * P
        self.size = size
        self.win = PetWindow(size, size, self.draw)
        if interactive and kind not in ('laser', 'feather') and not self.held_by_cursor:
            self.win.connect('button-press-event', self.on_press)
            self.win.connect('button-release-event', self.on_release)
            self.win.connect('motion-notify-event', self.on_motion)
        self.win.show_all()
        self.place()

    # ------------------------------------------------------------- drawing
    def key(self):
        if self.kind == 'bowl':
            if self.tipped:
                return 'bowl_tipped'
            return 'bowl_full' if self.food > 0.6 else 'bowl_half' if self.food > 0.02 else 'bowl_empty'
        if self.kind == 'yarn':
            return 'yarn%d' % (int(self.spin) % 6)
        return self.kind

    def draw(self, cr):
        if self.carried:
            return
        P = self.app.scale
        if self.kind == 'laser':
            c = self.size / 2
            g = cairo.RadialGradient(c, c, 0, c, c, c)
            g.add_color_stop_rgba(0, 1, 1, 1, 1)
            g.add_color_stop_rgba(0.3, 1, 0.1, 0.1, 1)
            g.add_color_stop_rgba(1, 1, 0, 0, 0)
            cr.set_source(g)
            cr.paint()
            return
        s, w, h = sprite(self.key())
        cr.save()
        cr.translate((self.size - w * P) / 2, self.size - h * P)
        cr.scale(P, P)
        cr.set_source_surface(s, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()
        self._hit = ((self.size - w * P) / 2, self.size - h * P, w * P, h * P)

    def place(self):
        self.win.place(self.x - self.size / 2, self.y - self.size)
        hit = getattr(self, '_hit', None)
        if self.held_by_cursor or self.kind in ('laser', 'feather') or self.carried:
            self.win.clear_hit()
        elif hit:
            self.win.set_hit_rect(*hit)
        self.win.queue_draw()

    # -------------------------------------------------------------- physics
    def kick(self, vx, vy):
        self.vx, self.vy = vx, vy
        self.airborne = True
        self.last_kick = time.monotonic()
        if self.kind == 'jingle':
            self.app.sounds.play('bell', 0.6, force=True)

    def update(self, dt):
        if self.carried or not self.alive:
            return
        if self.kind in ('laser', 'feather') or self.held_by_cursor:
            px, py = self.app.desk.pointer()
            off = 10 * self.app.scale if self.kind != 'laser' else self.size / 2
            self.x, self.y = px, py + off
            self.place()
            return
        if self.dragging:
            return
        if self.kind not in self.PHYSICS and not self.airborne:
            return
        left, right, floor, _ = self.app.surface_at(self.x, self.y - 2)
        if self.airborne or self.y < floor - 0.5:
            self.airborne = True
            self.vy += GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.x < left or self.x > right:
                self.x = min(max(self.x, left), right)
                self.vx = -self.vx * 0.6
            top = self.app.desk.area_at(self.x, max(self.y, 0))[1] + self.size * 0.6
            if self.y < top:                       # bounce off the top of the screen
                self.y = top
                self.vy = abs(self.vy) * 0.3
            left, right, floor, _ = self.app.surface_at(self.x, self.y - self.vy * dt - 2)
            if self.y >= floor:
                self.y = floor
                if abs(self.vy) > 220 and self.kind in self.TOYS:
                    self.vy = -self.vy * 0.45
                    if self.kind == 'jingle':
                        self.app.sounds.play('bell', 0.4, force=True)
                else:
                    self.vy = 0
                    self.airborne = False
        else:
            self.y = floor
            if abs(self.vx) > 1:
                self.x += self.vx * dt
                self.vx *= max(0.0, 1 - 2.2 * dt)
                if self.x < left or self.x > right:
                    # rolled off the edge of a window top
                    self.airborne = self.app.surface_at(self.x, self.y + 4)[2] > self.y + 2
                    if not self.airborne:
                        self.x = min(max(self.x, left), right)
                        self.vx = -self.vx * 0.5
            else:
                self.vx = 0
        self.spin += self.vx * dt / 6
        self.place()

    # ---------------------------------------------------------------- input
    def on_press(self, _w, ev):
        if ev.type.value_nick in ('2button-press', 'double-button-press') and self.kind == 'bowl':
            self.food, self.tipped = 1.0, False
            self.app.brain.on_food_ready(self)
            self.win.queue_draw()
            return True
        if ev.button == 1:
            self.dragging = {'dx': self.x - ev.x_root, 'dy': self.y - ev.y_root, 'hist': []}
        elif ev.button == 3:
            self.app.show_prop_menu(self, ev)
        return True

    def on_motion(self, _w, ev):
        if self.dragging:
            now = time.monotonic()
            h = [p for p in self.dragging['hist'] if now - p[0] < 0.1] + [(now, ev.x_root, ev.y_root)]
            self.dragging['hist'] = h
            self.x = ev.x_root + self.dragging['dx']
            self.y = ev.y_root + self.dragging['dy']
            self.place()
        return True

    def on_release(self, _w, ev):
        if self.dragging:
            h = self.dragging['hist']
            if len(h) >= 2:
                d = max(h[-1][0] - h[0][0], 1e-3)
                self.vx = max(-1600, min(1600, (h[-1][1] - h[0][1]) / d))
                self.vy = max(-1600, min(1600, (h[-1][2] - h[0][2]) / d))
            self.dragging = None
            self.airborne = True
            if self.kind in self.TOYS:
                self.app.brain.on_toy_thrown(self)
        return True

    def destroy(self):
        self.alive = False
        self.win.destroy()
