"""Gizmo's ears: a standalone speech-to-text worker (runs in the voice venv).

Reads control lines on stdin:  listen | wake on | wake off | quit
Writes JSON lines on stdout:   {"event": "ready" | "listening" | "heard" | "nothing" | "error", ...}

Audio comes from the default microphone via parec/pw-record (16 kHz mono s16le).
In push-to-talk the mic is opened only for one utterance; with the wake word on it
stays open and only utterances that start with "Gizmo" are passed on.
Must not import anything from the desktop_cat package (no GTK in the venv).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import numpy as np

RATE = 16000
CHUNK = 1600                     # 0.1 s of samples
WAKE = re.compile(r"^\W*(hey\W+|okay\W+|ok\W+)?(gizmo|gismo|gizmos|gizmo's|kismo|gizmoe|gisma|gizma)\b[\s,.!?:-]*", re.I)
PROMPT = ("Gizmo, climb up. Gizmo, follow me. Gizmo, come here. Sit. Go to sleep. "
          "Climb down. Eat. Play with the yarn. Go to the left screen.")


def emit(**kw):
    sys.stdout.write(json.dumps(kw) + '\n')
    sys.stdout.flush()


class Mic:
    """Raw 16 kHz mono audio from the default source, read on a thread."""

    def __init__(self):
        self.proc = None
        self.buf = []
        self.lock = threading.Lock()

    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        if shutil.which('parec'):
            cmd = ['parec', '--format=s16le', '--rate=%d' % RATE, '--channels=1', '--latency-msec=60']
        else:
            cmd = ['pw-record', '--format=s16', '--rate=%d' % RATE, '--channels=1', '-']
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        proc = self.proc
        while proc.poll() is None:
            data = proc.stdout.read(CHUNK * 2)
            if not data:
                break
            with self.lock:
                self.buf.append(np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0)

    def chunks(self):
        with self.lock:
            out, self.buf = self.buf, []
        return out

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
        self.proc = None
        with self.lock:
            self.buf = []


def rms(x):
    return float(np.sqrt(np.mean(x * x))) if len(x) else 0.0


class Ears:
    def __init__(self, model):
        self.model = model
        self.mic = Mic()
        self.wake = False
        self.noise = 0.004            # running noise-floor estimate
        self.last_use = time.monotonic()

    def transcribe(self, audio):
        segs, _ = self.model.transcribe(audio, language='en', beam_size=1, vad_filter=False,
                                        initial_prompt=PROMPT, condition_on_previous_text=False)
        return ' '.join(s.text for s in segs).strip()

    def utterance(self, max_wait=4.0, max_len=7.0, tail=0.8):
        """Collect one spoken utterance (None if nobody spoke within max_wait)."""
        got, speaking, silent, waited = [], False, 0.0, 0.0
        pre = []                                   # a little audio from before speech started
        while True:
            chunks = self.mic.chunks()
            if not chunks:
                time.sleep(0.03)
                if not speaking:
                    waited += 0.03
                    if max_wait and waited > max_wait:
                        return None
                if self.mic.proc is None or self.mic.proc.poll() is not None:
                    return None
                continue
            for c in chunks:
                level = rms(c)
                loud = level > max(0.012, self.noise * 3.0)
                if not speaking:
                    self.noise = 0.95 * self.noise + 0.05 * level
                    pre = (pre + [c])[-3:]
                    waited += len(c) / RATE
                    if loud:
                        speaking, got = True, pre[:]
                    elif max_wait and waited > max_wait:
                        return None
                else:
                    got.append(c)
                    silent = 0.0 if loud else silent + len(c) / RATE
                    if silent > tail or sum(len(g) for g in got) / RATE > max_len:
                        return np.concatenate(got)

    def listen_once(self):
        emit(event='listening')
        self.mic.start()
        audio = self.utterance()
        if not self.wake:
            self.mic.stop()
        self.last_use = time.monotonic()
        if audio is None or len(audio) < RATE * 0.3:
            emit(event='nothing')
            return
        text = self.transcribe(audio)
        text = WAKE.sub('', text).strip() if WAKE.match(text) else text
        emit(event='heard', text=text, wake=False) if text else emit(event='nothing')

    def wake_loop_step(self):
        audio = self.utterance(max_wait=0.5)
        if audio is None or len(audio) < RATE * 0.35:
            return
        text = self.transcribe(audio)
        m = WAKE.match(text)
        if not m:
            return
        rest = text[m.end():].strip(' .,!?')
        self.last_use = time.monotonic()
        if rest:
            emit(event='heard', text=rest, wake=True)
        else:
            emit(event='wake')                     # just "Gizmo!": listen for the actual command
            self.listen_once()


def main():
    model_name = sys.argv[1] if len(sys.argv) > 1 else 'base.en'
    root = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/.local/share/desktop-cat/models')
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(model_name, device='cpu', compute_type='int8', download_root=root,
                             cpu_threads=min(8, os.cpu_count() or 4))
    except Exception as e:
        emit(event='error', msg='could not load Whisper: %s' % e)
        return
    ears = Ears(model)
    cmds = []

    def read_stdin():
        for line in sys.stdin:
            cmds.append(line.strip())
        cmds.append('quit')
    threading.Thread(target=read_stdin, daemon=True).start()
    emit(event='ready')
    while True:
        while cmds:
            c = cmds.pop(0)
            if c == 'quit':
                ears.mic.stop()
                return
            if c == 'listen':
                ears.listen_once()
            elif c == 'wake on':
                ears.wake = True
                ears.mic.start()
            elif c == 'wake off':
                ears.wake = False
                ears.mic.stop()
        if ears.wake:
            ears.wake_loop_step()
        else:
            time.sleep(0.05)
            if time.monotonic() - ears.last_use > 15 * 60:
                return                             # idle: free the memory; the app restarts us on demand


if __name__ == '__main__':
    main()
