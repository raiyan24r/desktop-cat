"""Shared machinery: animation playback, task runner, walking/jumping, surfaces, physics, needs."""
import math
import random
import time

from .. import config
from .common import GRAVITY, SPEED, SIDE, clamp


class Core:
    def __init__(self, app, data):
        self.app = app
        self.needs = data['needs']
        self.x, self.y = app.spawn_point(data.get('pos'))
        self.vx = self.vy = 0.0
        self.airborne = False
        self.thrown = False
        self.held = False
        self.climbing = False                  # on a wall / hanging from an edge
        self.surface = None                   # None = monitor floor, else window xid
        self.surface_geom = None
        self.facing = random.choice((1, -1))
        self.anim, self.view, self.anim_t = 'idle_sit', 'front', 0.0
        self.task, self.task_name = None, ''
        self.t = 0.0
        self.last_pet = -99.0
        self.pet_started = None
        self.pokes = []
        self.last_naughty = -99.0
        self.cool = {}
        self.keys = []                       # recent keypress times
        self.type_streak_start = None
        self.last_key = -99.0
        self.away = False
        self.sleeping = False
        self.z_timer = 0.0
        self.ignored_since = time.monotonic()
        self.needy_stage = 0
        self.start(self.t_wake_up())

    @property
    def now(self):
        return time.monotonic()

    def cooled(self, key, secs=None):
        if secs is None:
            return self.now >= self.cool.get(key, 0)
        self.cool[key] = self.now + secs
        return True

    def play(self, name, view=None, restart=False):
        if name not in self.app.meta:
            name = 'idle_sit'
        view = view or self.view
        if restart or name != self.anim:
            self.anim_t = 0.0
        self.anim, self.view = name, view

    def anim_len(self, name=None):
        m = self.app.meta[name or self.anim]
        return m['frames'] / m['fps']

    def anim_done(self):
        m = self.app.meta[self.anim]
        return not m['loop'] and self.anim_t >= m['frames'] / m['fps']

    def side_view(self):
        return 'right' if self.facing > 0 else 'left'

    def front_view(self):
        return random.choice(['front', 'front', 'front_right' if self.facing > 0 else 'front_left'])

    def face_to(self, x):
        if abs(x - self.x) > 2:
            self.facing = 1 if x > self.x else -1

    def mood(self):
        return config.app_mood(*self.app.active_app())

    def effect(self, key, default=1.0):
        m = self.mood()
        p = config.period()
        v = default
        if m and key in m.get('effects', {}):
            v = m['effects'][key]
        if key in p:
            v = v * p[key] if isinstance(v, (int, float)) and not isinstance(v, bool) else v
        return v

    def meeting(self):
        m = self.mood()
        return bool(m and m['name'] == 'meetings')

    def head_xy(self):
        """Approximate screen position above Gizmo's head (for bubbles/particles)."""
        return self.x, self.app.sprite_top_y()

    def say(self, kind, secs=2.0):
        self.app.say(kind, secs)

    def sound(self, name, vol=1.0):
        self.app.sounds.play(name, vol)

    def start(self, gen, name=None):
        if self.task is not None:
            try:
                self.task.close()
            except Exception:
                pass
        self.task = gen
        self.task_name = name or getattr(gen, '__name__', '')
        self.app.sounds.purr(False)
        self.sleeping = False
        for prop in self.app.props:               # drop anything held in the mouth / slept in
            if prop.carried:
                prop.carried = False
                prop.place()
        if self.climbing and name not in ('falling',):
            self.climbing = False
            self.airborne = True                 # let go of the wall and drop
        try:
            next(gen)
        except StopIteration:
            self.task = None

    def busy_with(self, *names):
        return self.task is not None and self.task_name in names

    def wait(self, secs, until=None):
        t = 0.0
        while t < secs:
            if until and until():
                return
            t += yield

    def play_once(self, name, view=None):
        """Play one full cycle (works for looping animations too)."""
        self.play(name, view, restart=True)
        length = self.anim_len()
        while self.anim_t < length:
            yield

    def play_for(self, name, view, secs, until=None):
        self.play(name, view)
        t = 0.0
        while t < secs:
            if until and until():
                return
            t += yield

    def walk_to(self, target, gait='walk', near=3.0, give_up=20.0):
        """Walk along the current surface toward target x (a number or a callable)."""
        t = 0.0
        while True:
            dt = yield
            t += dt
            left, right, _ = self.bounds()
            tx = clamp(target() if callable(target) else target, left, right)
            dx = tx - self.x
            if abs(dx) <= near or t > give_up:
                return abs(dx) <= near + 1
            self.facing = 1 if dx > 0 else -1
            step = min(abs(dx), SPEED.get(gait, 40) * self.app.scale / 3 * dt)
            self.x += self.facing * step
            self.play(gait, self.side_view())

    def jump_arc(self, tx, ty, surface, dur=0.55):
        """Scripted leap to (tx, ty) landing on `surface` (None = floor)."""
        self.face_to(tx)
        self.play('jump_up', self.side_view(), restart=True)
        yield from self.wait(0.22)
        x0, y0 = self.x, self.y
        peak = min(y0, ty) - 40 * self.app.scale / 3
        dur = dur + abs(y0 - ty) / 1400.0
        t = 0.0
        while t < dur:
            t += yield
            k = min(1.0, t / dur)
            self.x = x0 + (tx - x0) * k
            # quadratic through start, peak, end
            a = (1 - k) ** 2 * y0 + 2 * (1 - k) * k * (2 * peak - (y0 + ty) / 2) + k * k * ty
            self.y = a
            self.play('fall' if k > 0.5 else 'jump_up', self.side_view())
        self.x, self.y = tx, ty
        self.set_surface(surface)
        self.sound('thump', 0.5)
        yield from self.play_once('land', self.side_view())

    def set_surface(self, xid):
        self.surface = xid
        self.surface_geom = self.app.window_geom(xid) if xid else None

    def bounds(self):
        P = self.app.scale
        margin = 14 * P
        if self.surface:
            g = self.app.window_geom(self.surface)
            if g:
                return g[0] + margin, g[0] + g[2] - margin, g[1]
            self.surface = None
        left, right, floor, _ = self.app.surface_at(self.x, self.y - 4, windows=False)
        return left + margin, right - margin, floor

    def follow_surface(self):
        """Stay on a window top as it moves; fall if it goes away or jumps."""
        if not self.surface:
            return
        g = self.app.window_geom(self.surface)
        if g is None:
            self.fall('!')
            return
        if self.surface_geom:
            dx, dy = g[0] - self.surface_geom[0], g[1] - self.surface_geom[1]
            if abs(dy) > 30 or abs(dx) > 60:
                self.fall('!')
                return
            self.x += dx
            self.y = g[1]
        if not (g[0] - 4 <= self.x <= g[0] + g[2] + 4):
            self.fall()
            return
        self.surface_geom = g

    def fall(self, bubble=None):
        self.surface = None
        self.airborne = True
        self.vy = min(self.vy, 0.0)
        if bubble:
            self.say(bubble, 1.2)
        self.start(self.t_falling(), 'falling')

    def update(self, dt):
        self.t += dt
        self.anim_t += dt
        self.decay(dt)
        if self.held:
            return
        if self.airborne:
            self.physics(dt)
            return
        if self.climbing:
            if self.task is not None:
                try:
                    self.task.send(dt)
                except StopIteration:
                    self.task = None
            if self.task is None:              # never left dangling
                self.climbing = False
                self.airborne = True
            return
        self.follow_surface()
        if self.airborne:
            return
        _, _, floor = self.bounds()
        if not self.surface and self.y < floor - 1 and not self.busy_with('t_jump', 't_climb', 't_hop_down'):
            self.airborne = True
            return
        if self.task is None:
            gen, name = self.decide()
            self.start(gen, name)
        if self.task is not None:
            try:
                self.task.send(dt)
            except StopIteration:
                self.task = None
        if self.sleeping:
            self.z_timer -= dt
            if self.z_timer <= 0:
                self.z_timer = 2.2
                self.app.emit('z')

    def physics(self, dt):
        self.vy += GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        left, right, floor, xid = self.app.surface_at(self.x, self.y - self.vy * dt - 2)
        P = self.app.scale
        if self.x < left + 14 * P or self.x > right - 14 * P:
            self.vx = -self.vx * 0.4
            self.x = clamp(self.x, left + 14 * P, right - 14 * P)
        self.play('thrown_flail' if self.thrown else 'fall', self.view if self.view in SIDE else 'front')
        if self.y >= floor:
            impact = self.vy
            self.y, self.vx, self.vy, self.airborne = floor, 0.0, 0.0, False
            self.set_surface(xid)
            self.sound('thump', 0.6)
            self.start(self.t_landed(impact), 't_landed')

    def decay(self, dt):
        n = self.needs
        m = dt / 60.0
        spec = config.NEEDS
        drain = self.effect('energy_drain', 1.0)
        n['hunger'] -= m * 100 / (spec['hunger']['full_to_hungry_hours'] * 60)
        if self.sleeping:
            n['energy'] += m * 100 / spec['energy']['sleep_restore_full_minutes']
        else:
            n['energy'] -= m * 100 / (spec['energy']['awake_drain_full_hours'] * 60) * drain
        n['affection'] -= m * 100 / spec['affection']['full_to_lonely_minutes']
        n['fun'] -= m * 100 / spec['fun']['full_to_bored_minutes']
        for k in n:
            n[k] = clamp(n[k], 0.0, 100.0)

    def mood_text(self):
        n = self.needs
        if self.sleeping:
            return 'asleep'
        if n['hunger'] < 20:
            return 'very hungry'
        if n['hunger'] < 35:
            return 'hungry'
        if n['energy'] < 25:
            return 'sleepy'
        if n['affection'] < 35:
            return 'wants attention'
        if n['fun'] < 30:
            return 'bored'
        if min(n.values()) > 70:
            return 'very happy'
        return 'content'

    def cursor_x(self):
        return self.app.desk.pointer()[0]

    def cursor_near(self, dist):
        px, py = self.app.desk.pointer()
        hx, hy = self.head_xy()
        return math.hypot(px - hx, py - hy) < dist * self.app.scale / 3

    def pet_active(self, window=0.8):
        return self.now - self.last_pet < window
