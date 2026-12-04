"""Gizmo the desktop kitten: app entry point (windows, input, menu, desktop hooks)."""
import fcntl
import math
import os
import random
import shlex
import signal
import sys
import time

import cairo
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('Wnck', '3.0')
gi.require_foreign('cairo')
from gi.repository import Gdk, GLib, Gtk, Wnck  # noqa: E402

from . import config, storage  # noqa: E402
from .brain import Brain  # noqa: E402
from .desktop import Desktop  # noqa: E402
from .host import PetWindow  # noqa: E402
from .props_win import Prop  # noqa: E402
from .sounds import Sounds  # noqa: E402
from .sprites import load_sheets  # noqa: E402
from . import voice as voice_mod  # noqa: E402
from .brain.commands import TRICK_MENU  # noqa: E402

FPS = 30
NAME = config.SPEC['identity']['name']
RUNTIME = os.environ.get('XDG_RUNTIME_DIR') or os.path.expanduser('~/.cache')
CMD_PIPE = os.path.join(RUNTIME, 'desktop-cat.cmd')
AUTOSTART = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')),
                         'autostart', 'desktop-cat.desktop')

# tiny pixel icons for speech bubbles and particles
ICONS = {
    'heart': (['.HH.HH.', 'HHHHHHH', 'HHHHHHH', '.HHHHH.', '..HHH..', '...H...'], {'H': (0.93, 0.3, 0.42)}),
    'fish': (['..FFF...', '.FFFFF.F', 'FKFFFFFF', '.FFFFF.F', '..FFF...'], {'F': (0.45, 0.66, 0.86), 'K': (0.2, 0.12, 0.08)}),
    'yarn': (['.YYYY.', 'YyYYyY', 'YYyYYY', 'YYYyYY', 'YyYYyY', '.YYYY.'], {'Y': (0.89, 0.33, 0.48), 'y': (0.72, 0.23, 0.36)}),
    '!': (['RR', 'RR', 'RR', 'RR', '..', 'RR'], {'R': (0.85, 0.2, 0.15)}),
    '?': (['.KKK.', 'K...K', '...K.', '..K..', '.....', '..K..'], {'K': (0.23, 0.14, 0.08)}),
    '?!': (['.KKK..R', 'K...K.R', '...K..R', '..K...R', '.......', '..K...R'], {'K': (0.23, 0.14, 0.08), 'R': (0.85, 0.2, 0.15)}),
    '...': (['.......', '.......', '.......', '.......', '.......', 'K.K.K..'], {'K': (0.23, 0.14, 0.08)}),
    'z': (['ZZZZ', '..Z.', '.Z..', 'ZZZZ'], {'Z': (0.35, 0.45, 0.78)}),
    'note': (['..NN', '..N.', '..N.', 'NNN.', 'NNN.'], {'N': (0.75, 0.42, 0.12)}),
    'ear': (['K.....K', 'KK...KK', 'KPK.KPK', 'KPPKPPK', 'KKKKKKK'], {'K': (0.85, 0.48, 0.18), 'P': (0.96, 0.6, 0.65)}),
}


def draw_icon(cr, name, x, y, P, alpha=1.0):
    rows, pal = ICONS[name]
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in pal:
                r, g, b = pal[ch]
                cr.set_source_rgba(r, g, b, alpha)
                cr.rectangle(x + i * P, y + j * P, P, P)
                cr.fill()


class App:
    def __init__(self):
        self.data = storage.load()
        self.settings = self.data['settings']
        self.scale = int(self.settings.get('scale', 3))
        self.desk = Desktop()
        self.frames, self.meta = load_sheets()
        self.sounds = Sounds(self)
        self.props = []
        self.particles = []
        self.bubble = None
        self.windows = {}                    # xid -> (x, y, w, h)
        self.active = (None, '', '', None)   # xid, class, title, rect
        self._bbox_cache = {}
        self.hidden_until = 0
        self.quiet_until = 0
        self.hearing_until = 0
        self.started = time.monotonic()

        P = self.scale
        self.W, self.H = 112 * P, 72 * P          # extra room around the sprite for captions
        self.win = PetWindow(self.W, self.H, self.draw)
        self.win.connect('button-press-event', self.on_press)
        self.win.connect('button-release-event', self.on_release)
        self.win.connect('motion-notify-event', self.on_motion)
        self.win.connect('leave-notify-event', lambda *_: setattr(self, '_last_motion', None))
        self.press = None
        self._last_motion = None
        self._pet_samples = []

        self.wnck = Wnck.Screen.get_default()
        self.refresh_windows()
        self.wnck.connect('window-opened', self.on_window_opened)

        self.brain = Brain(self, self.data)
        self.voice = voice_mod.Voice(self)
        if self.settings.get('wake_word') and voice_mod.available():
            self.voice.set_wake(True)
        self.win.show_all()
        self.last = time.monotonic()
        self._timers = {'win': 0.0, 'idle': 0.0, 'save': 60.0}
        GLib.timeout_add(1000 // FPS, self.tick)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, self.summon)
        self.open_command_pipe()
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, self.quit)
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, self.quit)

    # ============================================================ desktop geometry
    def spawn_point(self, pos):
        if pos:
            x, y = pos
            l, t, r, b = self.desk.area_at(x, y - 10)
            if l <= x <= r:
                return float(x), float(b)
        l, t, r, b = self.desk.primary_area()
        return (l + r) / 2.0, float(b)

    def refresh_windows(self):
        self.wnck.force_update()
        ws = self.wnck.get_active_workspace()
        wins = {}
        for w in self.wnck.get_windows_stacked():
            if w.get_window_type() != Wnck.WindowType.NORMAL or w.is_minimized():
                continue
            if ws is not None and not w.is_visible_on_workspace(ws):
                continue
            wins[w.get_xid()] = tuple(w.get_geometry())
        self.windows = wins
        a = self.wnck.get_active_window()
        if a is not None and a.get_xid() in wins:
            self.active = (a.get_xid(), a.get_class_group_name() or '', a.get_name() or '', wins[a.get_xid()])
        else:
            self.active = (None, '', '', None)

    def window_geom(self, xid):
        return self.windows.get(xid)

    def climbable(self, rect):
        x, y, w, h = rect
        l, t, r, b = self.desk.area_at(x + w / 2, y + 5)
        return y > t + 60 and w > 140 and y < b - 60

    def surface_at(self, x, y, windows=True):
        """(left, right, floor_y, window_xid) for something at x falling from y."""
        l, t, r, b = self.desk.area_at(x, max(y, 0))
        best, best_xid = b, None
        if windows:
            for xid, rect in self.windows.items():
                wx, wy, ww, wh = rect
                if wx <= x <= wx + ww and y - 1 <= wy < best and self.climbable(rect):
                    best, best_xid = wy, xid
        if best_xid:
            wx, wy, ww, wh = self.windows[best_xid]
            return wx, wx + ww, best, best_xid
        return l, r, b, None

    def climbable_window(self, x, y):
        xid, cls, title, rect = self.active
        l, t, r, b = self.desk.area_at(x, y - 10)
        cands = []
        for wid, rc in self.windows.items():
            if self.climbable(rc) and l <= rc[0] + rc[2] / 2 <= r and rc[1] < y - 40:
                cands.append((3.0 if wid == xid else 1.0, (wid, rc)))
        if not cands:
            return None
        tot = sum(w for w, _ in cands)
        k = random.uniform(0, tot)
        for w, c in cands:
            k -= w
            if k <= 0:
                return c
        return cands[-1][1]

    def active_app(self):
        return self.active[1], self.active[2]

    def active_window_rect(self):
        return self.active[3]

    def active_window_center_x(self):
        r = self.active[3]
        return r[0] + r[2] / 2 if r else None

    def quiet(self):
        if time.monotonic() < self.quiet_until:
            return True
        if config.period().get('sound') is False:
            return True
        m = config.app_mood(*self.active_app())
        return bool(m and m.get('effects', {}).get('sound') is False)

    # ============================================================ props
    def add_prop(self, kind):
        b = self.brain
        P = self.scale
        px, py = self.desk.pointer()
        if kind == 'bowl':
            old = self.find_prop('bowl')
            if old:
                old.food, old.tipped = 1.0, False
                old.win.queue_draw()
                b.on_food_ready(old)
                return old
            left, right, floor = b.bounds()
            x = min(max(b.x + b.facing * 34 * P, left), right)
            prop = Prop(self, 'bowl', x, floor - 80)
        elif kind in ('box', 'bed'):
            old = self.find_prop(kind)
            if old:
                self.remove_prop(old)
                return None
            left, right, floor = b.bounds()
            x = min(max(b.x - b.facing * 50 * P, left + 20 * P), right - 20 * P)
            prop = Prop(self, kind, x, floor)
            prop.airborne = False
        elif kind in ('yarn', 'mouse', 'jingle'):
            prop = Prop(self, kind, px, py)
            prop.vy = -200
        else:  # treats, laser, feather follow the cursor
            for p in list(self.props):
                if p.kind in ('laser', 'feather') or (p.held_by_cursor and kind not in ('laser', 'feather')):
                    self.remove_prop(p)
            prop = Prop(self, kind, px, py)
            if kind == 'laser':
                GLib.timeout_add_seconds(30, lambda: (self.remove_prop(prop), False)[1])
            if kind == 'feather':
                GLib.timeout_add_seconds(25, lambda: (self.remove_prop(prop), False)[1])
        self.props.append(prop)
        self.win.get_window() and self.win.get_window().raise_()
        b.on_prop_added(prop)
        return prop

    def remove_prop(self, prop):
        if prop in self.props:
            self.props.remove(prop)
        if prop.alive:
            prop.destroy()

    def find_prop(self, kind):
        for p in self.props:
            if p.kind == kind and p.alive:
                return p
        return None

    def find_any(self, kinds):
        for p in self.props:
            if p.kind in kinds and p.alive:
                return p
        return None

    def props_of(self, kinds):
        return [p for p in self.props if p.kind in kinds and p.alive]

    def props_on_surface(self, xid):
        g = self.windows.get(xid)
        if not g:
            return []
        return [p for p in self.props if p.alive and not p.airborne and not p.held_by_cursor
                and abs(p.y - g[1]) < 3 and g[0] <= p.x <= g[0] + g[2] and p.kind not in ('box', 'bed')]

    # ============================================================ bubbles & particles
    def say(self, kind, secs=2.0):
        cur = self.bubble
        if cur and time.monotonic() < cur[1] and (cur[0].startswith('text:') or cur[0].startswith('listen:')) \
                and kind in ICONS:
            return                                  # don't cover a caption / live transcript with an icon
        self.bubble = (kind, time.monotonic() + secs)

    live_text = ''

    def listening_text(self, text, done=False):
        """The mic bubble: pulsing ear while listening, plus the words heard so far."""
        self.live_text = text
        shown = text if len(text) <= 34 else '…' + text[-33:]
        self.bubble = (('listen:' if not done else 'listen-done:') + shown, time.monotonic() + (8 if not done else 6))

    def say_text(self, text, secs=2.5):
        self.bubble = ('text:' + text, time.monotonic() + secs)

    def caption(self, line1, line2='', secs=4.0):
        """Two-line caption above Gizmo, e.g. what it heard and what it's doing."""
        lines = [l for l in (line1, line2) if l]
        self.bubble = ('text:' + '\n'.join(l if len(l) <= 36 else l[:35] + '…' for l in lines),
                       time.monotonic() + secs)

    def emit(self, kind):
        hx, hy = self.brain.x, self.sprite_top_y()
        self.particles.append({'kind': kind, 'x': hx + random.uniform(-10, 10) * self.scale / 3,
                               'y': hy, 'vy': -18 * self.scale, 'life': 1.8, 'max': 1.8,
                               'seed': random.random() * 6})

    # ============================================================ frame loop
    def tick(self):
        try:
            self._tick()
        except Exception:
            import traceback
            traceback.print_exc()
        return True

    def _tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last)
        self.last = now
        if now < self.hidden_until:
            return
        if self.hidden_until and not self.win.get_visible():
            self.win.show_all()
            self.hidden_until = 0
        t = self._timers
        t['win'] -= dt
        if t['win'] <= 0:
            t['win'] = 0.5
            self.refresh_windows()
        t['idle'] -= dt
        if t['idle'] <= 0:
            t['idle'] = 1.0
            self.brain.on_idle_time(self.desk.idle_seconds())
        t['save'] -= dt
        if t['save'] <= 0:
            t['save'] = 60
            self.save()

        self.brain.on_keys(self.desk.key_presses() if not self.press else 0)
        self.brain.update(dt)
        for p in list(self.props):
            if p.alive:
                p.update(dt)
        for p in self.particles:
            p['life'] -= dt
            p['y'] += p['vy'] * dt
            p['x'] += math.sin(p['life'] * 4 + p['seed']) * 8 * dt
        self.particles = [p for p in self.particles if p['life'] > 0]
        self.sounds.tick()
        self.place_window()

    # ============================================================ drawing
    def current_frame(self):
        b = self.brain
        seq = self.frames[b.anim][b.view]
        m = self.meta[b.anim]
        i = int(b.anim_t * m['fps'])
        idx = i % len(seq) if m['loop'] else min(i, len(seq) - 1)
        return seq[idx], m

    def foot_row(self, meta):
        a = meta.get('anchor', 'feet')
        return 46 - int(a[5:]) if a.startswith('ledge') else 46

    def frame_origin(self, meta):
        """Window-local top-left where the 48x48 frame is drawn."""
        P = self.scale
        return self.W / 2 - 24 * P, self.H - 2 * P - self.foot_row(meta) * P

    def bbox(self, surf):
        key = id(surf)
        if key not in self._bbox_cache:
            data = surf.get_data()
            stride = surf.get_stride()
            xs, ys = [], []
            for y in range(48):
                row = data[y * stride:(y + 1) * stride]
                for x in range(48):
                    if row[x * 4 + 3]:
                        xs.append(x)
                        ys.append(y)
            self._bbox_cache[key] = (min(xs), min(ys), max(xs), max(ys)) if xs else (20, 20, 28, 46)
        return self._bbox_cache[key]

    def sprite_cols(self, anim, view):
        """Leftmost/rightmost opaque art columns over all frames of an animation view."""
        key = ('cols', anim, view)
        if key not in self._bbox_cache:
            boxes = [self.bbox(s) for s in self.frames[anim][view]]
            self._bbox_cache[key] = (min(b[0] for b in boxes), max(b[2] for b in boxes))
        return self._bbox_cache[key]

    def sprite_top_y(self):
        surf, m = self.current_frame()
        x0, y0, x1, y1 = self.bbox(surf)
        P = self.scale
        return self.brain.y - (self.foot_row(m) - y0) * P

    def place_window(self):
        b = self.brain
        P = self.scale
        self.win.place(b.x - self.W / 2, b.y - (self.H - 2 * P))
        surf, m = self.current_frame()
        ox, oy = self.frame_origin(m)
        x0, y0, x1, y1 = self.bbox(surf)
        self.win.set_hit_rect(ox + x0 * P, oy + y0 * P, (x1 - x0 + 1) * P, (y1 - y0 + 1) * P)
        self.win.queue_draw()

    def draw(self, cr):
        P = self.scale
        b = self.brain
        wx, wy = b.x - self.W / 2, b.y - (self.H - 2 * P)
        surf, m = self.current_frame()
        ox, oy = self.frame_origin(m)
        # soft shadow on the ground (not when dangling or mid-air)
        if not b.held and not b.airborne and not m.get('anchor', 'feet').startswith('ledge'):
            x0, y0, x1, y1 = self.bbox(surf)
            cr.save()
            cr.translate(ox + (x0 + x1 + 1) / 2 * P, self.H - 2 * P)
            cr.scale((x1 - x0 + 1) / 2 * P * 0.9, 1.6 * P)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.set_source_rgba(0, 0, 0, 0.14)
            cr.fill()
        cr.save()
        cr.translate(ox, oy)
        cr.scale(P, P)
        cr.set_source_surface(surf, 0, 0)
        cr.get_source().set_filter(cairo.FILTER_NEAREST)
        cr.paint()
        cr.restore()
        if self.settings.get('ear_tag', False) and self.voice.wake_active() and not (
                self.bubble and time.monotonic() < self.bubble[1] and self.bubble[0].startswith('listen')):
            self.draw_ear_badge(cr, surf, ox, oy)
        for p in self.particles:
            a = min(1.0, p['life'] / p['max'] * 1.6)
            name = {'heart': 'heart', 'z': 'z', 'note': 'note'}[p['kind']]
            draw_icon(cr, name, p['x'] - wx - 3 * P, p['y'] - wy - 6 * P, P * (2 if name == 'heart' else 2) // 2 or 1, a)
        if self.bubble and time.monotonic() < self.bubble[1]:
            self.draw_bubble(cr, self.bubble[0], b.x - wx, self.sprite_top_y() - wy)

    def draw_ear_badge(self, cr, surf, ox, oy):
        """Small ear tag beside Gizmo's head while the wake word is on; bars move while it hears speech."""
        P = self.scale
        x0, y0, x1, y1 = self.bbox(surf)
        bx, by = ox + (x1 + 2) * P, oy + y0 * P
        hearing = time.monotonic() < self.hearing_until
        cr.set_source_rgba(1, 1, 1, 0.92)
        cr.rectangle(bx - P, by - P, 15 * P, 7 * P)
        cr.fill()
        cr.set_source_rgba(0.23, 0.14, 0.08, 0.9)
        cr.set_line_width(P * 0.7)
        cr.rectangle(bx - P, by - P, 15 * P, 7 * P)
        cr.stroke()
        draw_icon(cr, 'ear', bx, by, P, 1.0 if hearing else 0.7)
        t = time.monotonic()
        for i in range(3):
            hgt = 1 + int(2 * (1 + math.sin(t * 10 + i * 1.4))) if hearing else 1
            cr.set_source_rgb(0.85, 0.3, 0.42) if hearing else cr.set_source_rgb(0.7, 0.62, 0.58)
            cr.rectangle(bx + (8 + i * 2) * P, by + 2.5 * P - hgt * P / 2, P, hgt * P)
            cr.fill()

    def draw_bubble(self, cr, kind, cx, top):
        P = self.scale
        text = None
        if kind.startswith('text:'):
            text = kind[5:]
            cr.select_font_face('Monospace', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(4 * P)
            lines = text.split('\n')
            iw = int(max(cr.text_extents(l).x_advance for l in lines) / P) + 1
            ih = 6 * len(lines) - 1
        elif kind.startswith('listen'):
            live = kind.split(':', 1)[1]
            cr.select_font_face('Monospace', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            cr.set_font_size(4 * P)
            tw = int(cr.text_extents(live).x_advance / P) + 2 if live else 0
            iw, ih = 17 + tw, 5
        else:
            rows, _ = ICONS[kind]
            iw, ih = max(len(r) for r in rows), len(rows)
        bw, bh = (iw + 6) * P, (ih + 5) * P
        bw = min(bw, self.W - 4 * P)
        # centred over Gizmo, but kept inside the display Gizmo is on
        b = self.brain
        wx = b.x - self.W / 2
        l, t, r, _ = self.desk.area_at(b.x, b.y - 10)
        lo = max(2 * P, l - wx + 2 * P)
        hi = min(self.W - bw - 2 * P, r - wx - bw - 2 * P)
        x = min(max(cx - bw / 2, lo), max(lo, hi))
        y = max(2, top - bh - 5 * P)
        ink = (0.23, 0.14, 0.08)
        # pixel-art rounded box: fill, then 1-art-pixel outline with cut corners
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(x + P, y, bw - 2 * P, bh)
        cr.rectangle(x, y + P, bw, bh - 2 * P)
        cr.fill()
        cr.set_source_rgb(*ink)
        cr.rectangle(x + P, y - P, bw - 2 * P, P)
        cr.rectangle(x + P, y + bh, bw - 2 * P, P)
        cr.rectangle(x - P, y + P, P, bh - 2 * P)
        cr.rectangle(x + bw, y + P, P, bh - 2 * P)
        cr.rectangle(x, y, P, P)
        cr.rectangle(x + bw - P, y, P, P)
        cr.rectangle(x, y + bh - P, P, P)
        cr.rectangle(x + bw - P, y + bh - P, P, P)
        cr.fill()
        # little tail pointing at Gizmo
        tx = min(max(cx, x + 2 * P), x + bw - 3 * P)
        cr.set_source_rgb(1, 1, 1)
        cr.rectangle(tx, y + bh, 2 * P, P)
        cr.fill()
        cr.set_source_rgb(*ink)
        cr.rectangle(tx - P, y + bh, P, 2 * P)
        cr.rectangle(tx + 2 * P, y + bh, P, P)
        cr.rectangle(tx, y + bh + 2 * P, P, P)
        cr.rectangle(tx + P, y + bh + P, P, P)
        cr.fill()
        if text is not None:
            for i, line in enumerate(lines):
                cr.set_source_rgb(*ink) if i == 0 else cr.set_source_rgb(0.75, 0.33, 0.1)
                cr.move_to(x + 3 * P, y + 2.5 * P + (i * 6 + 4) * P)
                cr.show_text(line)
        elif kind.startswith('listen'):
            # ear + sound bars that pulse while the mic is open, then the words heard so far
            draw_icon(cr, 'ear', x + 3 * P, y + (bh - 5 * P) / 2, P)
            t = time.monotonic()
            done = kind.startswith('listen-done')
            for i in range(4):
                hgt = 1 if done else 1 + int(2.5 * (1 + math.sin(t * 9 + i * 1.3)))
                cr.set_source_rgb(0.85, 0.3, 0.42)
                cr.rectangle(x + (12 + i * 2) * P, y + bh / 2 - hgt * P / 2, P, hgt * P)
                cr.fill()
            live = kind.split(':', 1)[1]
            if live:
                cr.set_source_rgb(*ink)
                cr.move_to(x + 21 * P, y + bh / 2 + 1.5 * P)
                cr.show_text(live)
        else:
            draw_icon(cr, kind, x + 3 * P, y + (bh - ih * P) / 2, P)

    # ============================================================ input
    def on_press(self, _w, ev):
        if ev.type in (Gdk.EventType._2BUTTON_PRESS,):
            self.press = None
            self.brain.on_boop()
            return True
        if ev.button == 1:
            self.press = {'x': ev.x_root, 'y': ev.y_root, 'drag': False, 'hist': []}
        elif ev.button == 2:
            self.voice.listen()
        elif ev.button == 3:
            self.show_menu(ev)
        return True

    def on_motion(self, _w, ev):
        now = time.monotonic()
        if self.press:
            if not self.press['drag'] and math.hypot(ev.x_root - self.press['x'], ev.y_root - self.press['y']) > 6:
                self.press['drag'] = True
                self.brain.pick_up()
            if self.press['drag']:
                self.press['hist'] = [h for h in self.press['hist'] if now - h[0] < 0.1] + [(now, ev.x_root, ev.y_root)]
                self.brain.x = ev.x_root
                self.brain.y = ev.y_root + 34 * self.scale
            return True
        # petting: wiggle the mouse over Gizmo
        if self._last_motion:
            d = math.hypot(ev.x_root - self._last_motion[0], ev.y_root - self._last_motion[1])
            self._pet_samples = [s for s in self._pet_samples if now - s[0] < 0.5] + [(now, d)]
            if sum(s[1] for s in self._pet_samples) > 30 * self.scale / 3:
                self.brain.on_pet()
        self._last_motion = (ev.x_root, ev.y_root)
        return True

    def on_release(self, _w, ev):
        if ev.button != 1 or not self.press:
            return True
        if self.press['drag']:
            h = self.press['hist']
            vx = vy = 0.0
            if len(h) >= 2:
                d = max(h[-1][0] - h[0][0], 1e-3)
                vx = max(-1500, min(1500, (h[-1][1] - h[0][1]) / d))
                vy = max(-1500, min(1500, (h[-1][2] - h[0][2]) / d))
            self.brain.drop(vx, vy)
        else:
            self.brain.on_poke()
        self.press = None
        return True

    def on_window_opened(self, _screen, w):
        if time.monotonic() - self.started < 5 or w.get_window_type() != Wnck.WindowType.NORMAL:
            return

        def later():
            try:
                rect = tuple(w.get_geometry())
            except Exception:
                return False
            if rect[2] > 100:
                self.brain.on_window_opened(rect)
            return False
        GLib.timeout_add(900, later)

    # ============================================================ menu
    def _item(self, menu, label, cb=None, sensitive=True):
        it = Gtk.MenuItem(label=label)
        it.set_sensitive(sensitive and cb is not None)
        if cb:
            it.connect('activate', lambda *_: cb())
        menu.append(it)
        return it

    def show_menu(self, ev):
        b = self.brain
        m = Gtk.Menu()
        self._item(m, '%s · %s' % (NAME, b.mood_text()), None, False)
        for label, key in (('Food', 'hunger'), ('Energy', 'energy'), ('Love', 'affection'), ('Fun', 'fun')):
            v = int(round(b.needs[key] / 10))
            self._item(m, '%-7s %s%s' % (label, '▰' * v, '▱' * (10 - v)), None, False)
        m.append(Gtk.SeparatorMenuItem())
        self._item(m, 'Feed (fill the bowl)', lambda: self.add_prop('bowl'))
        treats = Gtk.Menu()
        for label, kind in (('Fish treat', 'fish'), ('Chicken bite', 'chicken'),
                            ('Creamy treat', 'creamy'), ('Catnip biscuit', 'catnip')):
            self._item(treats, label, lambda k=kind: self.add_prop(k))
        ti = Gtk.MenuItem(label='Give a treat')
        ti.set_submenu(treats)
        m.append(ti)
        toys = Gtk.Menu()
        for label, kind in (('Yarn ball', 'yarn'), ('Toy mouse', 'mouse'), ('Jingle ball', 'jingle'),
                            ('Laser pointer (30 s)', 'laser'), ('Feather wand (25 s)', 'feather')):
            self._item(toys, label, lambda k=kind: self.add_prop(k))
        toys.append(Gtk.SeparatorMenuItem())
        self._item(toys, ('Remove' if self.find_prop('box') else 'Put out') + ' the cardboard box',
                   lambda: self.add_prop('box'))
        self._item(toys, ('Remove' if self.find_prop('bed') else 'Put out') + ' the cushion bed',
                   lambda: self.add_prop('bed'))
        self._item(toys, 'Put all toys away', self.clear_toys)
        to = Gtk.MenuItem(label='Toys')
        to.set_submenu(toys)
        m.append(to)
        self._item(m, 'Call %s' % NAME, b.call)
        m.append(self._submenu('Tricks', [(label, lambda i=intent: b.obey(i)) for label, intent in TRICK_MENU]))
        m.append(self._submenu('Climb', self.climb_options()))
        if voice_mod.available():
            voice = Gtk.Menu()
            self._item(voice, 'Listen now (or middle-click %s)' % NAME, self.voice.listen)
            ww = Gtk.CheckMenuItem(label='Always listen for “%s, …”' % NAME)
            ww.set_active(bool(self.settings.get('wake_word')))
            ww.connect('toggled', lambda w: self.voice.set_wake(w.get_active()))
            voice.append(ww)
            cap = Gtk.CheckMenuItem(label='Show captions (what %s heard → doing)' % NAME)
            cap.set_active(self.settings.get('captions', True))
            cap.connect('toggled', lambda w: self.settings.__setitem__('captions', w.get_active()))
            voice.append(cap)
            tag = Gtk.CheckMenuItem(label='Show ear tag while listening for “%s”' % NAME)
            tag.set_active(self.settings.get('ear_tag', False))
            tag.connect('toggled', lambda w: self.settings.__setitem__('ear_tag', w.get_active()))
            voice.append(tag)
            if self.settings.get('wake_word'):
                state = ('on: say “%s”' % NAME if self.voice.wake_active() else 'starting up…')
                self._item(voice, 'Wake word %s' % state, None, False)
            voice.append(Gtk.SeparatorMenuItem())
            for hint in ('Try: “climb up”, “follow me”, “act pretty”,', '“high five”, “go to the left screen”,',
                         '“play dead”, “dinner”, “good girl”'):
                self._item(voice, hint, None, False)
            vi = Gtk.MenuItem(label='Voice')
            vi.set_submenu(voice)
            m.append(vi)
        else:
            self._item(m, 'Set up voice commands…', self.voice.setup)
        if b.sleeping:
            self._item(m, 'Wake up', b.wake)
        else:
            self._item(m, 'Nap time', b.nap)
        m.append(Gtk.SeparatorMenuItem())
        size = Gtk.Menu()
        for s in (2, 3, 4):
            self._item(size, ('● ' if s == self.scale else '   ') + '%d×' % s, lambda s=s: self.set_scale(s))
        si = Gtk.MenuItem(label='Size')
        si.set_submenu(size)
        m.append(si)
        snd = Gtk.CheckMenuItem(label='Sounds')
        snd.set_active(self.settings.get('sound', True))
        snd.connect('toggled', lambda w: self.settings.__setitem__('sound', w.get_active()))
        m.append(snd)
        auto = Gtk.CheckMenuItem(label='Start on login')
        auto.set_active(autostart_enabled())
        auto.connect('toggled', lambda w: self.set_autostart(w.get_active()))
        m.append(auto)
        self._item(m, 'Hide for 30 minutes', lambda: self.hide(30 * 60))
        m.append(Gtk.SeparatorMenuItem())
        self._item(m, 'Quit', self.quit)
        m.show_all()
        m.popup_at_pointer(ev)
        self._menu = m

    def _submenu(self, label, entries):
        sub = Gtk.Menu()
        for text, cb in entries:
            self._item(sub, text, cb, cb is not None)
        item = Gtk.MenuItem(label=label)
        item.set_submenu(sub)
        return item

    def climb_options(self):
        """Climbing moves that are possible from where Gizmo is right now."""
        b = self.brain
        out = []
        if b.surface or b.climbing:
            out.append(('Get down', lambda: b.obey('climb_down', None)))
        elif self.climbable_window(b.x, b.y):
            out.append(('Onto a window', lambda: b.obey('climb_up', None)))
        if b.maximized_window() and not b.surface:
            out.append(('Hang from the top edge', lambda: b.obey('hang', None)))
        labels = {'up': 'Up to the screen above', 'down': 'Down to the screen below',
                  'left': 'Over to the left screen', 'right': 'Over to the right screen'}
        cur = b.current_monitor()
        reachable = set()
        for kind, side, mon in b.neighbors(cur):
            reachable.add(kind if kind != 'side' else ('left' if side < 0 else 'right'))
            for k2, s2, m2 in b.neighbors(mon):
                if cur and m2['g'] != cur['g']:
                    reachable.add(k2 if k2 != 'side' else ('left' if s2 < 0 else 'right'))
        for where in ('up', 'down', 'left', 'right'):
            if where in reachable:
                out.append((labels[where], lambda w=where: b.obey('screen', w)))
        return out or [('Nothing to climb here', None)]

    def show_prop_menu(self, prop, ev):
        m = Gtk.Menu()
        if prop.kind == 'bowl':
            self._item(m, 'Refill', lambda: self.add_prop('bowl'))
        self._item(m, 'Put away', lambda: self.remove_prop(prop))
        m.show_all()
        m.popup_at_pointer(ev)
        self._menu = m

    def clear_toys(self):
        for p in list(self.props):
            if p.kind not in ('bowl',):
                self.remove_prop(p)

    def set_scale(self, s):
        self.settings['scale'] = s
        self.save()
        os.execv(sys.executable, [sys.executable, '-m', 'desktop_cat'] + sys.argv[1:])

    def set_autostart(self, on):
        os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
        if on:
            with open(AUTOSTART, 'w') as f:
                f.write('[Desktop Entry]\nType=Application\nName=Gizmo (desktop cat)\n'
                        'Comment=Your pixel kitten\nExec=%s\nIcon=desktop-cat\n'
                        'X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n' % launch_command())
        elif os.path.exists(SYSTEM_AUTOSTART):
            with open(AUTOSTART, 'w') as f:      # override the system-wide entry for this user
                f.write('[Desktop Entry]\nType=Application\nName=Gizmo (desktop cat)\nHidden=true\n')
        elif os.path.exists(AUTOSTART):
            os.remove(AUTOSTART)

    def hide(self, secs):
        self.hidden_until = time.monotonic() + secs
        self.win.hide()

    def summon(self, *_):
        """Another launch (or SIGUSR1): Gizmo pounces onto the screen near the cursor."""
        self.hidden_until = 0
        self.win.show_all()
        px, py = self.desk.pointer()
        l, t, r, b = self.desk.area_at(px, py)
        self.brain.held = False
        self.brain.climbing = False
        self.brain.surface = None
        self.brain.x, self.brain.y = px, t + 10
        self.brain.vx, self.brain.vy = 0.0, 0.0
        self.brain.airborne = True
        self.brain.start(self.brain.t_falling(), 'falling')
        self.say('!', 1.0)
        return True

    # ============================================================ commands (desktop-cat <cmd>)
    def open_command_pipe(self):
        try:
            if os.path.exists(CMD_PIPE):
                os.remove(CMD_PIPE)
            os.mkfifo(CMD_PIPE, 0o600)
            fd = os.open(CMD_PIPE, os.O_RDWR | os.O_NONBLOCK)
            GLib.io_add_watch(fd, GLib.IO_IN, self._on_command)
        except OSError as e:
            print('desktop-cat: commands unavailable:', e)

    def _on_command(self, fd, _cond):
        try:
            data = os.read(fd, 4096).decode(errors='ignore')
        except OSError:
            return True
        for line in data.splitlines():
            self.command(line.strip().split())
        return True

    def command(self, words):
        if not words:
            return
        b = self.brain
        cmd, arg = words[0], (words[1] if len(words) > 1 else None)
        if cmd == 'feed':
            self.add_prop('bowl')
        elif cmd == 'treat':
            self.add_prop(arg if arg in ('fish', 'chicken', 'creamy', 'catnip') else 'fish')
        elif cmd == 'toy':
            self.add_prop(arg if arg in ('yarn', 'mouse', 'jingle', 'laser', 'feather', 'box', 'bed') else 'yarn')
        elif cmd in ('laser', 'feather', 'box', 'bed'):
            self.add_prop(cmd)
        elif cmd == 'call':
            self.summon() if arg == 'here' else b.call()
        elif cmd == 'nap':
            b.nap()
        elif cmd == 'wake':
            b.wake()
        elif cmd == 'pet':
            secs = float(arg or 3)
            end = time.monotonic() + secs

            def keep():
                b.on_pet()
                return time.monotonic() < end
            GLib.timeout_add(100, keep)
        elif cmd == 'poke':
            b.on_poke()
        elif cmd == 'boop':
            b.on_boop()
        elif cmd == 'hide':
            self.hide(float(arg or 30) * 60)
        elif cmd == 'show':
            self.summon()
        elif cmd == 'listen':
            self.voice.listen()
        elif cmd == 'say' and len(words) > 1:
            self.voice.command(' '.join(words[1:]))
        elif cmd == 'wake-word':
            self.voice.set_wake(arg == 'on')
        elif cmd == 'captions':
            self.settings['captions'] = arg != 'off'
        elif cmd == 'ear-tag':
            self.settings['ear_tag'] = arg == 'on'
        elif cmd == 'travel':                    # travel up|down|side (to a neighbouring display)
            opts = [o for o in b.neighbors() if arg is None or o[0] == arg]
            cur = b.current_monitor()
            if opts and cur:
                kind, side, mon = random.choice(opts)

                def go():
                    yield
                    yield from b.travel_to(kind, side, cur, mon)
                b.start(go(), 't_travel')
        elif cmd == 'climb':
            b.start(b.t_climb(), 't_climb')
        elif cmd == 'do' and arg:              # run a behaviour directly, e.g. "do t_zoomies"
            fn = getattr(b, arg, None)
            if fn:
                b.start(fn(), arg)
        elif cmd == 'set' and arg and len(words) > 2:   # e.g. "set hunger 10"
            if arg in b.needs:
                b.needs[arg] = float(words[2])
        elif cmd == 'state':
            import json
            with open(os.path.join(RUNTIME, 'desktop-cat.state.json'), 'w') as f:
                json.dump({'task': b.task_name, 'anim': b.anim, 'view': b.view, 'x': b.x, 'y': b.y,
                           'surface': b.surface, 'needs': b.needs, 'mood': b.mood_text(),
                           'props': [p.kind for p in self.props], 'active': self.active[1:3],
                           'climbable': [rc for rc in self.windows.values() if self.climbable(rc)],
                           'windows': list(self.windows.values())}, f)
        elif cmd == 'trace':                     # print state 4x/s for N seconds (debugging)
            end = time.monotonic() + float(arg or 5)

            def tr():
                print('TRACE %.2f task=%s anim=%s x=%.0f y=%.0f surf=%s air=%s' % (
                    time.monotonic() % 100, b.task_name, b.anim, b.x, b.y, b.surface, b.airborne), flush=True)
                return time.monotonic() < end
            GLib.timeout_add(250, tr)
        elif cmd == 'props':                     # debugging: prop windows and their X input areas
            for p in self.props:
                print('PROP %s carried=%s cursor=%s pos=(%.0f,%.0f) input=%s' % (
                    p.kind, p.carried, p.held_by_cursor, p.x, p.y, x_input_rects(p.win)), flush=True)
        elif cmd == 'clear':
            for p in list(self.props):
                self.remove_prop(p)
        elif cmd == 'quit':
            self.quit()

    # ============================================================ lifecycle
    def save(self):
        self.data['pos'] = [self.brain.x, self.brain.y]
        try:
            storage.save(self.data)
        except OSError as e:
            print('desktop-cat: could not save:', e)

    def quit(self, *_):
        self.save()
        self.sounds.stop()
        self.voice.stop()
        Gtk.main_quit()
        return False


def x_input_rects(win):
    """The window's input-shape rectangles as the X server sees them (debugging)."""
    import ctypes
    gi.require_version('GdkX11', '3.0')
    from gi.repository import GdkX11  # noqa: F401
    gw = win.get_window()
    if gw is None:
        return None
    xext = ctypes.CDLL('libXext.so.6')
    x11 = ctypes.CDLL('libX11.so.6')
    x11.XOpenDisplay.restype = ctypes.c_void_p
    dpy = ctypes.c_void_p(x11.XOpenDisplay(None))

    class Rect(ctypes.Structure):
        _fields_ = [('x', ctypes.c_short), ('y', ctypes.c_short),
                    ('w', ctypes.c_ushort), ('h', ctypes.c_ushort)]
    xext.XShapeGetRectangles.restype = ctypes.POINTER(Rect)
    count, order = ctypes.c_int(), ctypes.c_int()
    rects = xext.XShapeGetRectangles(dpy, ctypes.c_ulong(gw.get_xid()), 2, ctypes.byref(count), ctypes.byref(order))
    out = [(rects[i].x, rects[i].y, rects[i].w, rects[i].h) for i in range(count.value)]
    x11.XCloseDisplay(dpy)
    return out


SYSTEM_AUTOSTART = '/etc/xdg/autostart/desktop-cat.desktop'


def autostart_enabled():
    if os.path.exists(AUTOSTART):
        with open(AUTOSTART) as f:
            return 'Hidden=true' not in f.read()
    return os.path.exists(SYSTEM_AUTOSTART)


def launch_command():
    exe = os.environ.get('DESKTOP_CAT_EXEC')
    if exe:
        return exe
    import shutil
    installed = shutil.which('desktop-cat')
    if installed:
        return installed
    pkg_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return 'sh -c %s' % shlex.quote('cd %s && exec %s -m desktop_cat' % (shlex.quote(pkg_parent), sys.executable))


USAGE = '''usage: desktop-cat [command]

With no command, starts Gizmo (or calls Gizmo over if already running).
Commands for a running Gizmo:
  feed                  fill the food bowl
  treat fish|chicken|creamy|catnip
  toy yarn|mouse|jingle|laser|feather|box|bed
  call [here]           call Gizmo over (here = pounce in at the cursor)
  nap | wake            send to sleep / wake up
  pet [seconds] | poke | boop
  clear                 put away the bowl, treats and toys
  listen                listen for a spoken instruction (needs voice-setup once)
  say <words>           give an instruction in words, e.g. say climb up
  wake-word on|off      always listen for "Gizmo, ..."
  captions on|off       show/hide what Gizmo heard and what it's doing
  ear-tag on|off        show/hide the ear tag while listening for "Gizmo"
  voice-setup           install voice commands (Whisper, runs offline)
  travel [up|down|side] wander to a neighbouring display
  hide [minutes] | show | quit
'''


def main():
    args = sys.argv[1:]
    if args and args[0] in ('-h', '--help', 'help'):
        print(USAGE)
        return
    if args and args[0] == 'voice-setup':
        voice_mod.setup_cli()
        return
    lock_path = os.path.join(RUNTIME, 'desktop-cat.lock')
    lock = open(lock_path, 'a+')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if args:
            with open(CMD_PIPE, 'w') as f:
                f.write(' '.join(args) + '\n')
            return
        lock.seek(0)
        try:
            pid = int(lock.read().strip() or 0)
            os.kill(pid, signal.SIGUSR1)
            print('%s is already running — calling them over to your cursor.' % NAME)
        except (ValueError, ProcessLookupError):
            print('desktop-cat: another copy seems to be running.')
        return
    if args:
        print('%s is not running yet; start them with: desktop-cat' % NAME)
        return
    lock.seek(0)
    lock.truncate()
    lock.write(str(os.getpid()))
    lock.flush()
    App()
    Gtk.main()
