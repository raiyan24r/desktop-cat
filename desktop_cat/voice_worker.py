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
HALLUCINATIONS = {'thank you', 'thanks for watching', 'you', 'bye', 'thank you for watching', 'so', 'okay'}
PROMPT = ("Gizmo, climb up. Gizmo, follow me. Gizmo, come here. Sit. Go to sleep. "
          "Climb down. Eat. Play with the yarn. Go to the left screen.")


def wake_split(text):
    """If text starts with Gizmo's name (allowing near-misses and a leading 'hey'), return the rest; else None."""
    from difflib import SequenceMatcher
    words = list(re.finditer(r"[A-Za-z']+", text or ''))
    for i, w in enumerate(words[:3]):
        cands = [w.group().lower()]
        if i + 1 < len(words):                       # "giz mo", "gis mo"
            cands.append(cands[0] + words[i + 1].group().lower())
        known = ('gizmo', 'gismo', 'kismo', 'gizmoe', 'gizma', 'gisma', 'gizzmo', 'kizmo')
        scored = []
        for j, cand in enumerate(cands):
            c = cand[:-2] if cand.endswith("'s") else cand.rstrip('s') if cand != 'gizmos' else 'gizmo'
            score = 1.0 if c in known else SequenceMatcher(None, c, 'gizmo').ratio()
            scored.append((score, j))
        score, j = max(scored, key=lambda sj: (sj[0], sj[1]))
        if score >= 0.72:
            return text[words[i + j].end():].strip(' ,.!?:;-')
        if w.group().lower() not in ('hey', 'hi', 'ok', 'okay', 'oh', 'um', 'uh', 'so', 'yo'):
            break                                    # the name has to come first (after a greeting)
    return None


def emit(**kw):
    sys.stdout.write(json.dumps(kw) + '\n')
    sys.stdout.flush()


class Mic:
    """Raw 16 kHz mono audio from the default source, read on a thread."""

    def __init__(self):
        self.proc = None
        self.buf = []
        self.dc = None
        self.lock = threading.Lock()

    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        test = os.environ.get('GIZMO_VOICE_TEST_FILE')     # raw 16 kHz s16le, for testing without a mic
        if test:                                           # replay it at real-time speed
            script = ('import sys,time\nd=open(sys.argv[1],"rb").read()\n'
                      'for i in range(0,len(d),3200):\n sys.stdout.buffer.write(d[i:i+3200]);'
                      'sys.stdout.flush();time.sleep(0.1)\ntime.sleep(30)')
            self.proc = subprocess.Popen([sys.executable, '-c', script, test], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, bufsize=0)
            threading.Thread(target=self._read, daemon=True).start()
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
            x = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
            # some built-in mics sit at a big constant (DC) offset: track it and take it out
            self.dc = 0.98 * self.dc + 0.02 * float(x.mean()) if self.dc is not None else float(x.mean())
            with self.lock:
                self.buf.append(x - self.dc)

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
        self.noise = None             # running noise-floor estimate (AC level of the room)
        self.last_use = time.monotonic()

    def thresholds(self):
        n = self.noise or 0.01
        return max(0.018, n * 2.6), max(0.012, n * 1.7)     # (start speaking, still speaking)

    def quick(self, audio):
        """Fast, rough transcript of the words so far (for the live bubble)."""
        segs, _ = self.model.transcribe(audio, language='en', beam_size=1, vad_filter=False,
                                        initial_prompt='Gizmo.', condition_on_previous_text=False,
                                        without_timestamps=True)
        text = ' '.join(s.text for s in segs).strip()
        return '' if text.lower().strip(' .!?') in HALLUCINATIONS else text

    def transcribe(self, audio):
        segs, _ = self.model.transcribe(audio, language='en', beam_size=2, vad_filter=True,
                                        vad_parameters={'min_silence_duration_ms': 300},
                                        initial_prompt=PROMPT, condition_on_previous_text=False)
        segs = [s for s in segs if s.no_speech_prob < 0.6]
        text = ' '.join(s.text for s in segs).strip()
        if text.lower().strip(' .!?') in HALLUCINATIONS:
            return ''
        return text

    def utterance(self, max_wait=5.0, max_len=7.0, tail=0.8, live=False, on_start=None, on_progress=None):
        """Collect one spoken utterance (None if nobody spoke within max_wait).
        on_start() runs when speech begins; on_progress(audio_so_far) runs about every 0.6 s while speaking."""
        got, speaking, silent = [], False, 0.0
        began = time.monotonic()
        self.last_partial = time.monotonic()
        self.hot = 0
        pre = []                                   # a little audio from before speech started
        while True:
            chunks = self.mic.chunks()
            if not chunks:
                time.sleep(0.03)
                if not speaking and max_wait and time.monotonic() - began > max_wait:
                    return None
                if self.mic.proc is None or self.mic.proc.poll() is not None:
                    return None
                continue
            for c in chunks:
                level = rms(c)
                start_t, keep_t = self.thresholds()
                if not speaking:
                    self.noise = level if self.noise is None else 0.93 * self.noise + 0.07 * min(level, start_t)
                    pre = (pre + [c])[-4:]
                    self.hot = self.hot + 1 if level > start_t else 0
                    if self.hot >= 2:                       # two loud chunks in a row: speech
                        speaking, got, self.hot = True, pre[:], 0
                        self.last_partial = time.monotonic() - 0.3
                        if on_start:
                            on_start()
                    elif max_wait and time.monotonic() - began > max_wait:
                        return None
                else:
                    got.append(c)
                    silent = 0.0 if level > keep_t else silent + len(c) / RATE
                    if silent > tail or sum(len(g) for g in got) / RATE > max_len:
                        return np.concatenate(got)
            if speaking and (live or on_progress) and time.monotonic() - self.last_partial > 0.6:
                self.last_partial = time.monotonic()
                so_far = np.concatenate(got)
                if len(so_far) > RATE * 0.5:
                    if on_progress:
                        on_progress(so_far)
                    else:
                        partial = self.quick(so_far)
                        if partial:
                            self.last_live = partial
                            emit(event='partial', text=partial)

    def listen_once(self):
        self.last_live = ''
        emit(event='listening')
        self.mic.start()
        audio = self.utterance(live=True)
        if not self.wake:
            self.mic.stop()
        self.last_use = time.monotonic()
        if audio is None or len(audio) < RATE * 0.3:
            emit(event='nothing')
            return
        emit(event='thinking')
        text = self.transcribe(audio)
        rest = wake_split(text)
        text = rest if rest is not None else text
        alt = wake_split(self.last_live)
        alt = alt if alt is not None else self.last_live
        emit(event='heard', text=text, alt=alt, wake=False) if (text or alt) else emit(event='nothing')

    def wake_loop_step(self):
        """Always-on mode: react the moment an utterance starts with "Gizmo"."""
        state = {'woke': False, 'live': ''}

        def on_start():
            emit(event='speech')                  # someone is talking: the ear badge reacts

        def on_progress(so_far):
            secs = len(so_far) / RATE
            if not state['woke'] and secs > 3.0:
                return                            # long chatter that didn't start with the name: stop checking
            text = self.quick(so_far)
            if not state['woke']:
                rest = wake_split(text)
                if rest is not None:
                    state['woke'] = True
                    emit(event='wake')            # chime + live bubble right away
                    if rest:
                        state['live'] = rest
                        emit(event='partial', text=rest)
            else:
                rest = wake_split(text)
                state['live'] = rest if rest is not None else text
                emit(event='partial', text=state['live'])

        audio = self.utterance(max_wait=0.5, max_len=8.0, on_start=on_start, on_progress=on_progress)
        if audio is None:
            return
        if len(audio) < RATE * 0.35:
            emit(event='speech_end')
            return
        if state['woke']:
            emit(event='thinking')
        text = self.transcribe(audio)
        rest = wake_split(text)
        if rest is None and state['woke']:
            rest = ''                             # the quick pass heard the name; trust it
        if rest is None:
            emit(event='speech_end')
            return
        self.last_use = time.monotonic()
        if not state['woke']:
            emit(event='wake')
        if rest or state['live']:
            emit(event='heard', text=rest, alt=state['live'], wake=True)
        else:
            self.listen_once()                    # just "Gizmo!": now listen for the actual command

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
