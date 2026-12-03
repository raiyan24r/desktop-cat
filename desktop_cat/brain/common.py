"""Constants and helpers shared by the behaviour modules."""
import random

GRAVITY = 1800.0

SPEED = {'tiptoe': 24, 'walk': 40, 'sneak_low': 26, 'crouch_stalk': 22, 'trot': 95, 'run': 190,
         'zoomies': 320, 'carry_toy_in_mouth': 40, 'rub_figure_eight': 38, 'tail_flick_face': 40}

IDLE_ANIMS = [('idle_sit', 3.0), ('loaf', 2.0), ('tail_swish', 1.5), ('idle_stand', 1.0), ('look_around', 1.2),
              ('look_up', 0.6), ('ear_twitch', 0.8), ('head_tilt', 0.6), ('slow_blink', 0.8), ('blink', 0.6),
              ('groom_paw', 1.0), ('wash_face', 0.8), ('scratch_ear', 0.6), ('groom_back', 0.4),
              ('groom_belly_leg_up', 0.3), ('yawn', 0.6), ('stretch', 0.5), ('tongue_blep', 0.4),
              ('sniff', 0.5), ('purr_knead', 0.4), ('chatter', 0.3), ('shake_off', 0.2)]

SLEEP_ANIMS = [('sleep_curled', 3.0), ('sleep_loaf', 2.0), ('sleep_donut', 1.5), ('sleep_tail_over_nose', 1.2),
               ('sleep_paw_over_eyes', 1.0), ('sleep_side_stretched', 1.2), ('sleep_belly_up', 1.0),
               ('sleep_upside_down', 0.6), ('sleep_doze_sitting', 0.5)]

SIDE = ('right', 'left')

def clamp(v, a, b):
    return a if v < a else b if v > b else v

def wchoice(pairs):
    pairs = [(k, w) for k, w in pairs if w > 0]
    if not pairs:
        return None
    total = sum(w for _, w in pairs)
    r = random.uniform(0, total)
    for k, w in pairs:
        r -= w
        if r <= 0:
            return k
    return pairs[-1][0]
