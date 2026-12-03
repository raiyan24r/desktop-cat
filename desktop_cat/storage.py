"""Persist Gizmo's needs and settings between runs (~/.config/desktop-cat/state.json)."""
import json
import os
import time

CONFIG_DIR = os.path.join(os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config')), 'desktop-cat')
PATH = os.path.join(CONFIG_DIR, 'state.json')

DEFAULTS = {
    'version': 2,
    'needs': {'hunger': 80.0, 'energy': 85.0, 'affection': 70.0, 'fun': 70.0},
    'pos': None,                         # [x, y] of Gizmo's feet
    'settings': {'scale': 3, 'sound': True, 'volume': 0.45},
    'treats_given': [],                  # timestamps, for the hourly treat limit
    'saved_at': None,
}


def load():
    data = json.loads(json.dumps(DEFAULTS))
    try:
        with open(PATH) as f:
            saved = json.load(f)
        if saved.get('version') == 2:
            for k, v in saved.items():
                if isinstance(v, dict) and isinstance(data.get(k), dict):
                    data[k].update(v)
                else:
                    data[k] = v
    except (OSError, ValueError):
        pass
    # Time away: needs decay at half speed, never below 20; a long absence means a full nap.
    if data['saved_at']:
        away_min = max(0.0, min(8 * 60, (time.time() - data['saved_at']) / 60))
        n = data['needs']
        rates = {'hunger': 100 / (3.0 * 60), 'affection': 100 / 60, 'fun': 100 / 40}
        for k, r in rates.items():
            n[k] = max(min(n[k], 20.0), n[k] - away_min * r * 0.5)
        if away_min > 30:
            n['energy'] = 100.0
    return data


def save(data):
    data['saved_at'] = time.time()
    os.makedirs(CONFIG_DIR, exist_ok=True)
    tmp = PATH + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, PATH)
