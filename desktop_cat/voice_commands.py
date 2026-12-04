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
    # --- control
    (r'\b(be quiet|quiet|shush|shh+|hush|silence|stop meowing)\b', 'quiet'),
    (r'\b(stop|stay|freeze|halt|wait|enough|don\'?t move|stay there|hold on)\b', 'stay'),
    (r'\b(wake|wakey|rise and shine|good morning)\b', 'wake'),
    (r'\b(how are you|how\'?s it going|what\'?s up|how do you feel|are you ok(ay)?|you good)\b', 'status'),
    # --- tricks (before the generic words they contain)
    (r'\bsit pretty\b|\bbeg\b|\bsay please\b|\bpretty please\b', 'beg'),
    (r'\bhigh[\s-]?five\b|\bgive me five\b|\bup top\b', 'high_five'),
    (r'\b(wave|say (hi|hello|bye|goodbye))\b|\bwave (hello|bye|goodbye)\b', 'wave'),
    (r'\b(shake|give me (your |a )?paw|paw)\b', 'shake'),
    (r'\b(act|be|look)\s+(pretty|cute|adorable|fancy)\b|\bpose\b|\bstrike a pose\b|\bpretty\b|\bcute\b', 'act_pretty'),
    (r'\bplay(ing)? dead\b|\bbang\b|\bdie\b', 'play_dead'),
    (r'\b(take a )?bow\b|\bcurtsy\b', 'bow'),
    (r'\broll(\s+over|\s+around)?\b', 'roll_over'),
    (r'\bchase (your|ur) tail\b|\btail\b', 'chase_tail'),
    (r'\bblep\b|\btongue\b|\bmlem\b', 'blep'),
    (r'\bknead\b|\bmake (some )?biscuits\b|\bbiscuits\b', 'knead'),
    (r'\b(kiss|boop|nuzzle|head ?(bump|butt|bonk)|give me (a )?(kiss|bonk))\b', 'head_bonk'),
    (r'\b(do|show me|perform)\s+(a |some |your )?tricks?\b|\btricks?\b', 'trick'),
    # --- movement
    (r'\b(follow|chase|track|come with)\b', 'follow'),
    (r'\b(left|right|top|upper|bottom|lower|laptop|other|next|another|different)\s+(screen|display|monitor)\b'
     r'|\b(screen|display|monitor)\s+(above|below|on the left|on the right)\b', 'screen'),
    (r'\b(explore|go explore|wander|go somewhere|adventure|go for a walk)\b', 'explore'),
    (r'\b(climb|jump|hop|get|come|go)\w*\s+down\b|\bget off\b|\bdown from there\b|^down$', 'climb_down'),
    (r'\bhang\w*\b', 'hang'),
    (r'\b(climb|clamber|scale)\w*\b|\bjump\w*\s+up\b|\bget\s+(up\s+)?on(to)?\b|\bon\s+(the|that|this)\s+window\b'
     r'|\bgo\s+up\b|\bup there\b|^up$', 'climb_up'),
    (r'\b(go|walk|run|move|head|scoot)\s+(to\s+the\s+|over\s+|to\s+your\s+)?left\b|^left\b', 'go_left'),
    (r'\b(go|walk|run|move|head|scoot)\s+(to\s+the\s+|over\s+|to\s+your\s+)?right\b|^right\b', 'go_right'),
    (r'\bzoom\w*\b|\bgo\s+crazy\b|\brun\s+around\b|\bgo wild\b', 'zoomies'),
    (r'\b(hunt|get it|attack|pounce on|catch (it|the cursor|the mouse pointer))\b', 'hunt'),
    (r'\b(fetch|bring (me )?(a |the |your )?(toy|mouse|something))\b', 'fetch'),
    # --- sleep
    (r'\b(go (in|into|to) (the |your )?(box|bed)|get in (the|your) (box|bed)|go home)\b', 'go_bed'),
    (r'\b(sleep|nap|snooze|bed\s*time|go\s+to\s+bed|rest|good ?night|night night)\b', 'nap'),
    # --- food & toys
    (r'\b(treat|snack|fish|tuna|salmon|chicken|cream|creamy|churu|catnip|nip)\b', 'treat'),
    (r'\b(eat|food|dinner|breakfast|lunch|supper|hungry|feed|bowl|meal|nom)\b', 'feed'),
    (r'\blaser\b|\bred\s+dot\b', 'laser'),
    (r'\bfeather\b|\bwand\b', 'feather'),
    (r'\b(mouse|mice)\b', 'mouse_toy'),
    (r'\bjingle\b|\bbell\b', 'jingle'),
    (r'\b(yarn|ball|toy|play)\b', 'yarn'),
    (r'\b(come|here|over\s+here|come\s+back|this\s+way|to me)\b', 'come'),
    # --- simple poses & actions
    (r'\bsit\b', 'sit'),
    (r'\b(lie|lay)\s+down\b|\bloaf\b|\bsettle\b', 'lie_down'),
    (r'\bbelly\b|\bon your back\b', 'belly'),
    (r'\b(spin|twirl|dance|turn\s+around|boogie)\b', 'spin'),
    (r'\b(meow|speak|talk|sing|say\s+something|purr)\b', 'meow'),
    (r'\bstretch\b', 'stretch'),
    (r'\byawn\b', 'yawn'),
    (r'\b(wash|groom|clean|lick)\b', 'groom'),
    (r'\bscratch\b', 'scratch'),
    (r'\bstare\b|\blook\s+at\s+me\b', 'stare'),
    (r'\blook up\b', 'look_up'),
    (r'\bjump\b|\bpounce\b|\bhop\b', 'jump'),
    (r'\b(music|bop|vibe|groove|head ?bang)\b', 'music'),
    (r'\bhide\b|\bgo\s+away\b|\bleave me alone\b', 'hide'),
    (r'\b(good|clever|nice|sweet|smart|best)\s+(boy|girl|kitty|kitten|cat|gizmo|job|baby)\b'
     r'|\bgood\b|\bi\s+love\s+you\b|\bcutie\b|\bwell done\b|\bbravo\b', 'praise'),
    (r'\b(no|bad|naughty|stop\s+that|don\'?t)\b', 'scold'),
    (r'\b(hello|hi|hey|morning|evening|yo)\b', 'hello'),
]
_COMPILED = [(re.compile(p, re.I), name) for p, name in RULES]


VOCAB = sorted(set(_TREATS) | set('''
    stop stay freeze wait quiet shush wake follow chase climb down hang left right top bottom screen display
    monitor explore zoomies hunt attack fetch bring toy sleep nap snooze bed box treat snack dinner food eat
    hungry feed laser feather mouse jingle yarn ball play come here sit lie loaf belly roll over spin dance
    twirl meow speak stretch yawn wash groom scratch stare look jump pounce music hide good girl boy kitty
    naughty hello high five wave shake paw pretty cute pose dead bang bow beg please tail blep tongue knead
    biscuits kiss boop trick tricks window
'''.split()))


def correct(text):
    """Snap near-miss words to Gizmo's vocabulary ("high fime" -> "high five", "act ready" -> "act pretty")."""
    from difflib import get_close_matches
    out = []
    for w in re.findall(r"[a-z']+", (text or '').lower()):
        if len(w) >= 3 and w not in VOCAB and w not in COMMON:
            m = get_close_matches(w, VOCAB, n=1, cutoff=0.72)
            w = m[0] if m else w
        out.append(w)
    return ' '.join(out)


COMMON = set('''
    the and you your what that this with have has had are was were for not but can will just how why when where
    who which there their they them then than time its it's i'm im is it to of in on at be do does did get got
    now one two out all any some very too much many more most also only into from about over after before
    again here there yes yeah okay ok well think know want need make made going gonna said say says tell told
'''.split()) - {'over', 'here'}


def parse_best(*texts):
    """Try each transcript as heard, then with near-miss words corrected; first understood wins."""
    texts = [t for t in texts if t]
    for t in texts:
        r = _parse(t)
        if r[0]:
            return r, t
    for t in texts:
        r = _parse(correct(t))
        if r[0]:
            return r, t
    return (None, None), (texts[0] if texts else '')


def parse(text):
    return _parse(text)


def _parse(text):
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
