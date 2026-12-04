"""Voice commands: runs voice_worker.py in its own venv and turns what it hears into Gizmo's actions."""
import json
import os
import subprocess
import sys
import time

from gi.repository import GLib

from .voice_commands import parse, parse_best

DATA = os.path.join(os.environ.get('XDG_DATA_HOME', os.path.expanduser('~/.local/share')), 'desktop-cat')
VENV = os.path.join(DATA, 'voice-venv')
VENV_PY = os.path.join(VENV, 'bin', 'python')
MODELS = os.path.join(DATA, 'models')
MODEL = 'base.en'
WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voice_worker.py')


def available():
    return os.path.exists(VENV_PY)


class Voice:
    def __init__(self, app):
        self.app = app
        self.proc = None
        self.ready = False
        self.pending = []
        self._buf = ''
        self.setup_proc = None

    # ---------------------------------------------------------------- worker
    def ensure(self):
        if self.proc and self.proc.poll() is None:
            return True
        if not available():
            return False
        self.ready = False
        self.proc = subprocess.Popen([VENV_PY, WORKER, MODEL, MODELS], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        os.set_blocking(self.proc.stdout.fileno(), False)
        GLib.io_add_watch(self.proc.stdout.fileno(), GLib.IO_IN | GLib.IO_HUP, self._on_output)
        return True

    def send(self, line):
        if not self.ensure():
            return False
        if not self.ready:
            self.pending.append(line)
            return True
        try:
            self.proc.stdin.write(line + '\n')
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            self.proc = None
            return False
        return True

    def _on_output(self, fd, cond):
        try:
            chunk = os.read(fd, 65536).decode(errors='ignore')
        except BlockingIOError:
            return True
        except OSError:
            chunk = ''
        if not chunk:
            self.proc, self.ready = None, False      # worker exited (idle timeout or crash)
            if self.app.settings.get('wake_word'):
                GLib.timeout_add_seconds(3, lambda: (self.set_wake(True), False)[1])
            return False
        self._buf += chunk
        while '\n' in self._buf:
            line, self._buf = self._buf.split('\n', 1)
            try:
                self.handle(json.loads(line))
            except ValueError:
                pass
        return True

    def handle(self, ev):
        b = self.app.brain
        kind = ev.get('event')
        if kind == 'ready':
            self.ready = True
            for line in self.pending:
                self.send(line)
            self.pending = []
        elif kind == 'speech':
            self.app.hearing_until = time.monotonic() + 2.5      # ear badge: someone's talking
        elif kind == 'speech_end':
            self.app.hearing_until = 0
        elif kind in ('listening', 'wake'):
            self.app.sounds.play('bell', 0.5, force=True, feedback=True)   # mic open / heard the name
            self.app.hearing_until = 0
            b.listening_cue()                                  # turns to you + live bubble
        elif kind == 'partial':
            self.app.listening_text(ev.get('text', ''))
        elif kind == 'thinking':
            self.app.listening_text(self.app.live_text or '…', done=True)
        elif kind == 'heard':
            self.command(ev.get('text', ''), source='voice', alt=ev.get('alt', ''))
        elif kind == 'nothing':
            if self.captions():
                self.app.caption('heard: (nothing)', '→ try again, a bit louder', 3)
            else:
                self.app.say('?', 1.5)
            b.heard_nothing()
        elif kind == 'error':
            print('desktop-cat voice:', ev.get('msg'), file=sys.stderr)
            self.app.say('?', 2)

    # ---------------------------------------------------------------- actions
    def listen(self):
        if not available():
            self.app.say_text('voice not set up', 3)
            return False
        if not self.ready:
            self.app.say_text('waking up my ears...', 10)
        return self.send('listen')

    def captions(self):
        return self.app.settings.get('captions', True)

    def wake_active(self):
        return bool(self.app.settings.get('wake_word') and self.proc and self.proc.poll() is None and self.ready)

    def set_wake(self, on):
        self.app.settings['wake_word'] = bool(on)
        if on:
            self.send('wake on')
        elif self.proc and self.proc.poll() is None:
            self.send('wake off')

    def command(self, text, source='typed', alt=''):
        (intent, arg), text = parse_best(text, alt)
        if source == 'voice':
            self.app.sounds.play('chirp', 0.5, force=True, feedback=True)
        result = self.app.brain.obey(intent, arg)
        heard = text.strip().strip('.!?') or '…'
        if self.captions():
            self.app.caption('heard: “%s”' % heard, '→ ' + result, 4.5)
        else:
            self.app.bubble = None                # the live bubble goes away once Gizmo acts
        print('desktop-cat heard (%s): %r -> %s' % (source, text, result), flush=True)
        return result

    def setup(self):
        """Install voice support in the background (from the menu)."""
        if self.setup_proc and self.setup_proc.poll() is None:
            return
        self.app.say('...', 4)
        env = dict(os.environ)
        pkg_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env['PYTHONPATH'] = pkg_parent + (':' + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        self.setup_proc = subprocess.Popen([sys.executable, '-m', 'desktop_cat', 'voice-setup'], env=env,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        def check():
            if self.setup_proc.poll() is None:
                return True
            self.app.say('heart' if available() else '?', 3)
            return False
        GLib.timeout_add_seconds(2, check)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write('quit\n')
                self.proc.stdin.flush()
            except OSError:
                pass


def setup_cli():
    """`desktop-cat voice-setup`: private venv with faster-whisper + the base.en model."""
    os.makedirs(DATA, exist_ok=True)
    if not os.path.exists(VENV_PY):
        print('Creating a private Python environment for voice in', VENV)
        subprocess.check_call([sys.executable, '-m', 'venv', VENV])
    print('Installing faster-whisper (about 400 MB)...')
    subprocess.check_call([VENV_PY, '-m', 'pip', 'install', '-q', '--upgrade', 'pip'])
    subprocess.check_call([VENV_PY, '-m', 'pip', 'install', '-q', 'faster-whisper==1.1.1', 'requests'])
    print('Downloading the %s speech model (about 145 MB)...' % MODEL)
    subprocess.check_call([VENV_PY, '-c',
                           "from faster_whisper import WhisperModel; WhisperModel(%r, device='cpu', "
                           "compute_type='int8', download_root=%r)" % (MODEL, MODELS)])
    print('Voice commands are ready. Middle-click Gizmo (or run: desktop-cat listen) and say e.g. "climb up".')
