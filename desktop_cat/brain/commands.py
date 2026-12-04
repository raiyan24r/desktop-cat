"""Instructions from the user (voice or `desktop-cat say ...`): climb up, follow me, sit..."""
import random

from .common import clamp, SIDE  # noqa: F401  (SIDE kept for symmetry with other mixins)

ALWAYS = {'feed', 'treat', 'laser', 'feather', 'yarn', 'mouse_toy', 'jingle', 'hide', 'stay', 'wake', 'scold'}
TRICKS = {  # intent -> (animation, view or None for a front-ish view)
    'sit': ('idle_sit', None), 'lie_down': ('loaf', None), 'belly': ('belly_flop', 'side'),
    'spin': ('happy_spin', 'front'), 'meow': ('meow', 'front'), 'stretch': ('stretch', 'side'),
    'yawn': ('yawn', 'front'), 'groom': ('wash_face', None), 'stare': ('stare_down', 'front'),
    'jump': ('pounce', 'side'), 'music': ('head_bob_music', 'front'),
}


class Commands:
    def obey(self, intent, arg=None):
        """Carry out an instruction. Returns a short description of what Gizmo does."""
        if self.held or self.airborne:
            return 'busy'
        app = self.app
        if intent is None:
            self.start(self.t_confused(), 't_confused')
            return "didn't understand"
        if self.sleeping and intent not in ('wake', 'feed', 'treat', 'stay', 'hide'):
            self.start(self.t_sleepy_ignore(), 't_poke')
            return 'asleep'
        last = getattr(self, 'last_ignored', (None, -99.0))
        repeated = last[0] == intent and self.now - last[1] < 30
        if intent not in ALWAYS and not repeated and random.random() < 0.12:   # being a cat
            self.last_ignored = (intent, self.now)
            self.start(self.t_ignore(), 't_ignore')
            return 'ignored you (cat) - say it again'
        if repeated:                                # asked twice: fine, fine...
            self.last_ignored = (None, -99.0)
            self.sound('mew', 0.6)
        self.ignored_since = self.now
        if intent == 'stay':
            self.start(self.t_stay(), 't_stay')
        elif intent == 'wake':
            self.wake() if self.sleeping else self.start(self.t_trick('stretch', 'side'), 't_trick')
        elif intent == 'come':
            self.call()
        elif intent == 'follow':
            self.say('!', 1)
            self.start(self.t_follow(dur=random.uniform(25, 40)), 't_follow')
        elif intent == 'climb_up':
            return self.obey_climb_up()
        elif intent == 'climb_down':
            return self.obey_climb_down()
        elif intent == 'hang':
            if self.maximized_window():
                self.start(self.t_hang_top(), 't_hang_top')
            else:
                return self.obey_climb_up()
        elif intent == 'screen':
            return self.obey_screen(arg)
        elif intent in ('go_left', 'go_right'):
            self.start(self.t_go(-1 if intent == 'go_left' else 1), 't_go')
        elif intent == 'zoomies':
            self.start(self.t_zoomies(), 't_zoomies')
        elif intent == 'nap':
            self.nap()
        elif intent == 'feed':
            app.add_prop('bowl')
        elif intent == 'treat':
            app.add_prop(arg or 'fish')
        elif intent in ('laser', 'feather', 'yarn', 'jingle'):
            app.add_prop(intent)
        elif intent == 'mouse_toy':
            app.add_prop('mouse')
        elif intent == 'hide':
            app.hide(30 * 60)
        elif intent == 'praise':
            self.start(self.t_praised(), 't_boop')
        elif intent == 'scold':
            self.start(self.t_scolded(), 't_scolded')
        elif intent == 'hello':
            self.start(self.t_hello(), 't_hello')
        elif intent in TRICKS:
            name, view = TRICKS[intent]
            self.start(self.t_trick(name, view), 't_trick')
        return intent

    # -------------------------------------------------- climbing / screens
    def obey_climb_up(self):
        if not self.surface and self.app.climbable_window(self.x, self.y):
            self.start(self.t_climb(), 't_climb')
            return 'climbing onto a window'
        if any(k == 'up' for k, _, _ in self.neighbors()):
            return self.obey_screen('up')
        if self.maximized_window():
            self.start(self.t_hang_top(), 't_hang_top')
            return 'climbing the window edge'
        self.start(self.t_confused(), 't_confused')
        return 'nothing to climb'

    def obey_climb_down(self):
        if self.climbing:
            self.climbing = False
            self.airborne = True                   # let go and drop
            return 'dropping down'
        if self.surface:
            self.start(self.t_hop_down(), 't_hop_down')
            return 'getting down'
        if any(k == 'down' for k, _, _ in self.neighbors()):
            return self.obey_screen('down')
        self.start(self.t_trick('loaf', None), 't_trick')
        return 'already down'

    def obey_screen(self, where):
        """Go to the display in a direction, routing through another display if needed."""
        def matches(opt):
            kind, side, _ = opt
            if where in ('left', 'right'):
                return kind == 'side' and side == (-1 if where == 'left' else 1)
            if where in ('up', 'down'):
                return kind == where
            return True
        cur = self.current_monitor()
        if not cur:
            return 'lost'
        route = None
        direct = [o for o in self.neighbors(cur) if matches(o)]
        if direct:
            route = [(cur, random.choice(direct))]
        else:                                       # one hop via another display (e.g. up, then left)
            for first in self.neighbors(cur):
                second = [o for o in self.neighbors(first[2]) if matches(o) and o[2]['g'] != cur['g']]
                if second:
                    route = [(cur, first), (first[2], second[0])]
                    break
        if not route:
            self.start(self.t_confused(), 't_confused')
            return 'no display that way'

        def go():
            yield
            if self.surface:
                yield from self.t_hop_down_inner()
            for src, (kind, side, mon) in route:
                yield from self.travel_to(kind, side, src, mon)
        self.start(go(), 't_travel')
        names = {'up': 'the display above', 'down': 'the display below', 'left': 'the left display',
                 'right': 'the right display', 'any': 'another display'}
        return 'going to %s%s' % (names.get(where, 'another display'), ' (via %d hops)' % len(route)
                                  if len(route) > 1 else '')

    # -------------------------------------------------- small behaviours
    def t_go(self, direction):
        yield
        left, right, _ = self.bounds()
        target = clamp(self.x + direction * random.uniform(250, 500), left, right)
        yield from self.walk_to(target, 'trot')
        yield from self.play_for('idle_sit', self.front_view(), 2)

    def t_stay(self):
        yield
        yield from self.play_for('idle_sit', 'front', random.uniform(20, 40),
                                 until=lambda: self.pet_active())

    def t_trick(self, name, view):
        yield
        v = self.side_view() if view == 'side' else (view or self.front_view())
        if self.app.meta[name]['loop']:
            yield from self.play_for(name, v, 4)
        else:
            yield from self.play_once(name, v)
        if random.random() < 0.5:
            self.say('heart', 1.5)
        yield from self.play_for('idle_sit', 'front', 1.5)

    def t_praised(self):
        yield
        self.say('heart', 2)
        self.sound('chirp', 0.8)
        self.needs['affection'] = min(100, self.needs['affection'] + 5)
        yield from self.play_once('slow_blink', 'front')
        yield from self.play_once(random.choice(['boop_reaction', 'happy_spin', 'purr_leaning']), 'front')

    def t_scolded(self):
        yield
        yield from self.play_once('ears_back', 'front')
        yield from self.play_once('guilty_freeze', 'front')
        left, right, _ = self.bounds()
        yield from self.walk_to(clamp(self.x + random.choice((-1, 1)) * 200, left, right), 'walk')
        yield from self.play_for('sulk_back_turned', 'back', 5)

    def t_hello(self):
        yield
        self.sound('chirp', 0.8)
        self.say('heart', 1.5)
        yield from self.play_once('mew_tiny', 'front')
        yield from self.play_once('head_tilt', 'front')

    def t_ignore(self):
        yield
        yield from self.play_once('ear_twitch', self.front_view())
        yield from self.play_for('tail_swish', self.side_view(), 2.5)
        yield from self.play_once('groom_paw', self.front_view())

    def t_sleepy_ignore(self):
        yield
        self.say('...', 1.5)
        self.app.emit('z')
        yield from self.wait(1.5)

    def listening_cue(self, loading=False):
        """Ears perk up while the mic is open."""
        self.app.say('...' if loading else 'ear', 8 if loading else 6)
        if not (self.held or self.airborne or self.climbing or self.sleeping):
            self.start(self.t_listening(), 't_listening')

    def heard_nothing(self):
        self.app.say('?', 1.2)
        if self.busy_with('t_listening'):
            self.task = None

    def t_listening(self):
        yield
        yield from self.play_once('ear_twitch', 'front')
        yield from self.play_for('look_up', 'front', 6)

    def t_confused(self):
        yield
        self.say('?', 1.5)
        yield from self.play_once('head_tilt', 'front')
