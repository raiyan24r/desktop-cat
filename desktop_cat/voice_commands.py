"""Turn a spoken (or typed) instruction into an intent for Gizmo.

parse("Gizmo, could you climb up to the top screen?")  ->  ('screen', 'up')
Rules are tried in order; the first match wins. Unknown text -> (None, None).
"""
import re

_TREATS = {'fish': 'fish', 'tuna': 'fish', 'salmon': 'fish', 'chicken': 'chicken',
           'cream': 'creamy', 'creamy': 'creamy', 'churu': 'creamy', 'lick': 'creamy',
           'catnip': 'catnip', 'nip': 'catnip'}

_SCREENS = {'left': 'left', 'right': 'right', 'top': 'up', 'upper': 'up', 'above': 'up', 'up': 'up',
            'bottom': 'down', 'lower': 'down', 'below': 'down', 'down': 'down', 'laptop': 'down',
            'other': 'any', 'next': 'any', 'another': 'any', 'different': 'any'}

RULES = [
    (r'\b(stop|stay|freeze|halt|wait|enough)\b', 'stay'),
    (r'\b(wake|wakey|get up)\b', 'wake'),
    (r'\b(follow|chase|track)\b', 'follow'),
    (r'\b(left|right|top|upper|bottom|lower|laptop|other|next|another|different)\s+(screen|display|monitor)\b'
     r'|\b(screen|display|monitor)\s+(above|below|on the left|on the right)\b', 'screen'),
    (r'\b(climb|jump|hop|get|come)\w*\s+down\b|\bget off\b', 'climb_down'),
    (r'\bhang\w*\b', 'hang'),
    (r'\b(climb|clamber)\w*\b|\bjump\w*\s+up\b|\bget\s+(up\s+)?on(to)?\b|\bon\s+(the|that|this)\s+window\b', 'climb_up'),
    (r'\b(go|walk|run|move|head)\s+(to\s+the\s+|over\s+)?left\b|^left\b', 'go_left'),
    (r'\b(go|walk|run|move|head)\s+(to\s+the\s+|over\s+)?right\b|^right\b', 'go_right'),
    (r'\bzoom\w*\b|\bgo\s+crazy\b|\brun\s+around\b', 'zoomies'),
    (r'\b(sleep|nap|snooze|bed\s*time|go\s+to\s+bed|rest)\b', 'nap'),
    (r'\b(treat|snack|fish|tuna|salmon|chicken|cream|creamy|churu|catnip|nip)\b', 'treat'),
    (r'\b(eat|food|dinner|breakfast|lunch|supper|hungry|feed|bowl)\b', 'feed'),
    (r'\blaser\b|\bred\s+dot\b', 'laser'),
    (r'\bfeather\b|\bwand\b', 'feather'),
    (r'\b(mouse|mice)\b', 'mouse_toy'),
    (r'\bjingle\b|\bbell\b', 'jingle'),
    (r'\b(yarn|ball|toy|play)\b', 'yarn'),
    (r'\b(come|here|over\s+here|come\s+back|this\s+way)\b', 'come'),
    (r'\bsit\b', 'sit'),
    (r'\b(lie|lay)\s+down\b|\bloaf\b', 'lie_down'),
    (r'\broll\s+over\b|\bbelly\b|\bplay\s+dead\b', 'belly'),
    (r'\b(spin|twirl|dance|turn\s+around)\b', 'spin'),
    (r'\b(meow|speak|talk|sing|say\s+something)\b', 'meow'),
    (r'\bstretch\b', 'stretch'),
    (r'\b(yawn)\b', 'yawn'),
    (r'\b(wash|groom|clean|lick)\b', 'groom'),
    (r'\bstare\b|\blook\s+at\s+me\b', 'stare'),
    (r'\bjump\b|\bpounce\b', 'jump'),
    (r'\b(music|bop|vibe|groove)\b', 'music'),
    (r'\bhide\b|\bgo\s+away\b', 'hide'),
    (r'\b(good|clever|nice|sweet|smart|best)\s+(boy|girl|kitty|kitten|cat|gizmo|job|baby)\b'
     r'|\bgood\b|\bi\s+love\s+you\b|\bcutie\b', 'praise'),
    (r'\b(no|bad|naughty|stop\s+that|don\'?t)\b', 'scold'),
    (r'\b(hello|hi|hey|morning|evening)\b', 'hello'),
]
_COMPILED = [(re.compile(p, re.I), name) for p, name in RULES]


def parse(text):
    """-> (intent, arg) or (None, None)."""
    t = (text or '').lower().strip()
    t = re.sub(r"[^\w\s']", ' ', t)
    t = re.sub(r'^(hey\s+|ok\s+|okay\s+)?(gizmo|gismo)\b\s*', '', t).strip()
    t = re.sub(r'\b(please|could you|can you|would you|go and|kitty|little one)\b', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    if not t:
        return 'come', None                  # just the name: come over
    for rx, name in _COMPILED:
        if rx.search(t):
            arg = None
            if name == 'treat':
                arg = next((v for k, v in _TREATS.items() if re.search(r'\b%s\b' % k, t)), 'fish')
            elif name == 'screen':
                arg = next((v for k, v in _SCREENS.items() if re.search(r'\b%s\b' % k, t)), 'any')
            elif name == 'climb_up' and re.search(r'\b(screen|display|monitor)\b', t):
                name, arg = 'screen', 'up'
            elif name == 'climb_down' and re.search(r'\b(screen|display|monitor)\b', t):
                name, arg = 'screen', 'down'
            return name, arg
    return None, None
