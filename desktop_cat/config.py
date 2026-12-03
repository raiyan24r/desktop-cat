"""Gizmo's spec (gizmo.json) plus small helpers for reading it."""
import datetime
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gizmo.json')
with open(PATH) as f:
    SPEC = json.load(f)

TRAITS = SPEC['personality']['traits']
NEEDS = SPEC['needs']


def _mins(hhmm):
    h, m = hhmm.split(':')
    return int(h) * 60 + int(m)


def period(now=None):
    """The schedule period dict for the current time (or {})."""
    now = now or datetime.datetime.now()
    t = now.hour * 60 + now.minute
    for p in SPEC['schedule']['periods']:
        a, b = _mins(p['from']), _mins(p['to'])
        if (a <= t < b) if a < b else (t >= a or t < b):
            return p
    return {}


def app_mood(app_class, title):
    """The per-app rule matching the focused window, or None."""
    app_class = (app_class or '').lower()
    title = title or ''
    for rule in SPEC['windows']['per_app']:
        if any(c.lower() in app_class for c in rule.get('match_class', [])):
            return rule
        if any(t in title for t in rule.get('match_title', [])):
            return rule
    return None
