"""Retro chiptune cat sounds: square waves and LFSR noise, synthesised once into
~/.cache/desktop-cat and played with paplay. Rate-limited and muted by the app's rules."""
import math
import os
import shutil
import subprocess
import threading
import time
import wave
from array import array

SR = 22050
VERSION = 3
CACHE = os.path.join(os.environ.get('XDG_CACHE_HOME', os.path.expanduser('~/.cache')),
                     'desktop-cat', 'chip-v%d' % VERSION)


def _square(segments, vib=0.0, vib_hz=7.0):
    """segments: [(dur, f0, f1, duty, v0, v1), ...] glided linearly."""
    out = []
    ph = 0.0
    t_all = 0.0
    for dur, f0, f1, duty, v0, v1 in segments:
        n = int(dur * SR)
        for i in range(n):
            k = i / max(1, n)
            f = f0 + (f1 - f0) * k
            f *= 1 + vib * math.sin(2 * math.pi * vib_hz * t_all)
            ph = (ph + f / SR) % 1.0
            v = v0 + (v1 - v0) * k
            out.append(v if ph < duty else -v)
            t_all += 1 / SR
    return out


def _noise(dur, v0, v1, period=1, short=False):
    """NES-style LFSR noise. period = samples per noise step (higher = lower rumble)."""
    reg = 1
    out = []
    n = int(dur * SR)
    val = 1.0
    for i in range(n):
        if i % period == 0:
            bit = (reg ^ (reg >> (6 if short else 1))) & 1
            reg = (reg >> 1) | (bit << 14)
            val = 1.0 if reg & 1 else -1.0
        k = i / max(1, n)
        out.append(val * (v0 + (v1 - v0) * k))
    return out


def _mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def _rest(dur):
    return [0.0] * int(dur * SR)


def meow():
    return _square([(0.05, 520, 760, 0.25, 0.0, 0.9), (0.16, 760, 880, 0.25, 0.9, 0.8),
                    (0.22, 880, 520, 0.5, 0.8, 0.0)], vib=0.015)


def mew():
    return _square([(0.03, 900, 1150, 0.25, 0.0, 0.8), (0.12, 1150, 980, 0.25, 0.8, 0.0)], vib=0.02)


def chirp():
    out = []
    for f in (700, 950, 760, 1050):
        out += _square([(0.035, f, f * 1.05, 0.125, 0.8, 0.5)])
    return out


def meow_long():
    return _square([(0.08, 480, 700, 0.25, 0.0, 0.9), (0.45, 700, 760, 0.25, 0.9, 0.85),
                    (0.35, 760, 420, 0.5, 0.85, 0.0)], vib=0.03, vib_hz=5.5)


def purr():
    """2 s loop: low rumbling noise pulsed ~25 Hz, inhale then exhale."""
    out = []
    base = _noise(2.0, 1.0, 1.0, period=18)
    for i, s in enumerate(base):
        t = i / SR
        rate = 26 if t < 1.0 else 23
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * rate * t)
        swell = math.sin(math.pi * ((t % 1.0) / 1.0)) * (0.75 if t < 1.0 else 1.0)
        out.append(s * pulse * pulse * swell * 0.7)
    return out


def hiss():
    return _noise(0.5, 0.8, 0.0, period=1, short=False)


def chatter():
    out = []
    for f in (1300, 1250, 1350, 1200):
        out += _square([(0.04, f, f, 0.125, 0.6, 0.3)]) + _rest(0.03)
    return out


def yawn():
    return _square([(0.1, 600, 700, 0.5, 0.0, 0.6), (0.5, 700, 300, 0.5, 0.6, 0.0)], vib=0.02, vib_hz=4)


def crunch():
    out = []
    for _ in range(3):
        out += _noise(0.03, 0.7, 0.0, period=3, short=True) + _rest(0.06)
    return out


def thump():
    return _square([(0.08, 180, 70, 0.5, 0.9, 0.0)])


def jingle():
    notes = [523, 659, 784, 1046]
    out = []
    for f in notes:
        out += _mix(_square([(0.07, f, f, 0.25, 0.6, 0.15)]), _square([(0.07, f * 2, f * 2, 0.125, 0.15, 0.0)]))
    return out


def bell():
    return _mix(_square([(0.18, 1568, 1568, 0.125, 0.5, 0.0)]), _square([(0.18, 2093, 2093, 0.25, 0.3, 0.0)]))


RECIPES = dict(meow=meow, mew=mew, chirp=chirp, meow_long=meow_long, purr=purr, hiss=hiss,
               chatter=chatter, yawn=yawn, crunch=crunch, thump=thump, jingle=jingle, bell=bell)


def _write(path, samples):
    peak = max(1e-6, max(abs(s) for s in samples))
    k = 0.8 * 32767 / peak
    data = array('h', (int(s * k) for s in samples))
    tmp = path + '.tmp'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    os.replace(tmp, path)


class Sounds:
    MAX_PER_MINUTE = 4

    def __init__(self, app):
        self.app = app
        self.player = shutil.which('paplay') or shutil.which('pw-play') or shutil.which('aplay')
        self.ready = False
        self.recent = []
        self.procs = []
        self.purr_proc = None
        self.purring = False
        threading.Thread(target=self._generate, daemon=True).start()

    def _generate(self):
        try:
            os.makedirs(CACHE, exist_ok=True)
            for name, fn in RECIPES.items():
                path = os.path.join(CACHE, name + '.wav')
                if not os.path.exists(path):
                    _write(path, fn())
            self.ready = True
        except Exception as e:  # sound is optional
            print('desktop-cat: could not make sounds:', e)

    def allowed(self):
        return bool(self.ready and self.player and self.app.settings.get('sound', True)
                    and not self.app.quiet())

    def _spawn(self, name, vol=1.0):
        path = os.path.join(CACHE, name + '.wav')
        v = max(0.0, min(1.0, vol * self.app.settings.get('volume', 0.45)))
        exe = os.path.basename(self.player)
        if exe == 'paplay':
            cmd = [self.player, '--volume=%d' % int(65536 * v), path]
        elif exe == 'pw-play':
            cmd = [self.player, '--volume=%.2f' % v, path]
        else:
            cmd = [self.player, '-q', path]
        try:
            return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError:
            return None

    def play(self, name, vol=1.0, force=False, feedback=False):
        """feedback=True: a response to something the user just did (e.g. the listening chime);
        it plays even in quiet hours / meetings, but never when sounds are switched off."""
        if feedback:
            if not (self.ready and self.player and self.app.settings.get('sound', True)):
                return
        elif not self.allowed():
            return
        now = time.monotonic()
        self.recent = [t for t in self.recent if now - t < 60]
        if not force and len(self.recent) >= self.MAX_PER_MINUTE:
            return
        self.recent.append(now)
        p = self._spawn(name, vol)
        if p:
            self.procs.append(p)

    def purr(self, on):
        self.purring = on
        if not on and self.purr_proc and self.purr_proc.poll() is None:
            self.purr_proc.terminate()

    def tick(self):
        self.procs = [p for p in self.procs if p.poll() is None]
        if self.purring and self.allowed():
            if self.purr_proc is None or self.purr_proc.poll() is not None:
                self.purr_proc = self._spawn('purr', 0.7)
        elif self.purr_proc is not None and self.purr_proc.poll() is None and not self.purring:
            self.purr_proc.terminate()

    def stop(self):
        self.purr(False)
        for p in self.procs:
            if p.poll() is None:
                p.terminate()
