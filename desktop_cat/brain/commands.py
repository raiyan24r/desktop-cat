"""Instructions from the user (voice or `desktop-cat say ...`): climb up, follow me, sit..."""
import random

from .common import clamp, SIDE  # noqa: F401  (SIDE kept for symmetry with other mixins)

ALWAYS = {'feed', 'treat', 'laser', 'feather', 'yarn', 'mouse_toy', 'jingle', 'hide', 'stay', 'wake', 'scold',
          'quiet', 'status'}
TRICKS = {  # intent -> (animation, view or None for a front-ish view)
    'sit': ('idle_sit', None), 'lie_down': ('loaf', None), 'belly': ('belly_flop', 'side'),
    'spin': ('happy_spin', 'front'), 'meow': ('meow', 'front'), 'stretch': ('stretch', 'side'),
    'yawn': ('yawn', 'front'), 'groom': ('wash_face', None), 'stare': ('stare_down', 'front'),
    'jump': ('pounce', 'side'), 'music': ('head_bob_music', 'front'),
    'high_five': ('high_five', 'front'), 'wave': ('wave', 'front'), 'shake': ('shake_paw', 'front'),
    'bow': ('bow', 'side'), 'beg': ('beg_sit_pretty', 'front'), 'roll_over': ('roll_over', 'side'),
    'chase_tail': ('chase_tail_spin', 'side'), 'blep': ('tongue_blep', 'front'), 'knead': ('purr_knead', 'front'),
    'head_bonk': ('head_bonk', 'side'), 'scratch': ('scratch_window', 'side'), 'look_up': ('look_up', 'front'),
}
DOING = {  # caption text: what Gizmo does for each intent
    'stay': 'staying put', 'quiet': 'being quiet for 30 min', 'wake': 'waking up', 'status': 'telling you',
    'come': 'coming over', 'follow': 'following your cursor', 'climb_up': 'climbing up', 'climb_down': 'climbing down',
    'hang': 'hanging from the edge', 'go_left': 'going left', 'go_right': 'going right', 'zoomies': 'zoomies!',
    'nap': 'going to sleep', 'feed': 'heading to the food bowl', 'treat': 'getting a treat', 'laser': 'chasing the laser',
    'feather': 'playing with the feather', 'yarn': 'playing with the yarn', 'mouse_toy': 'playing with the mouse',
    'jingle': 'playing with the jingle ball', 'hide': 'hiding for 30 min', 'praise': 'happy to hear it',
    'scold': 'sulking...', 'hello': 'saying hi', 'act_pretty': 'acting pretty', 'play_dead': 'playing dead',
    'hunt': 'hunting your cursor', 'fetch': 'fetching a toy', 'explore': 'exploring another display',
    'go_bed': 'going to bed', 'sit': 'sitting', 'lie_down': 'lying down', 'belly': 'showing the belly',
    'spin': 'spinning', 'meow': 'meowing', 'stretch': 'stretching', 'yawn': 'yawning', 'groom': 'grooming',
    'stare': 'staring at you', 'jump': 'pouncing', 'music': 'vibing', 'high_five': 'high five!', 'wave': 'waving',
    'shake': 'shaking paws', 'bow': 'taking a bow', 'beg': 'begging', 'roll_over': 'rolling over',
    'chase_tail': 'chasing the tail', 'blep': 'blep', 'knead': 'making biscuits', 'head_bonk': 'head bonk!',
    'scratch': 'scratching', 'look_up': 'looking up', 'trick': 'doing a trick',
}

# what shows in the menu's Tricks list (label, intent)
TRICK_MENU = [('Sit', 'sit'), ('Act pretty', 'act_pretty'), ('High five', 'high_five'), ('Wave', 'wave'),
              ('Shake paw', 'shake'), ('Beg', 'beg'), ('Roll over', 'roll_over'), ('Play dead', 'play_dead'),
              ('Bow', 'bow'), ('Spin', 'spin'), ('Jump', 'jump'), ('Speak', 'meow'), ('Chase your tail', 'chase_tail'),
              ('Blep', 'blep'), ('Make biscuits', 'knead'), ('Head bonk', 'head_bonk'), ('Lie down', 'lie_down'),
              ('Surprise me', 'trick')]


class Commands:
    def obey(self, intent, arg=None):
        """Carry out an instruction. Returns a short description of what Gizmo does."""
        result = self._obey(intent, arg)
        if result == intent or result is None:
            result = DOING.get(intent, intent or "didn't understand")
            if intent == 'treat' and arg:
                result = 'getting a %s treat' % arg
        return result

    def _obey(self, intent, arg=None):
        if self.held or self.airborne:
            return 'busy'
        app = self.app
        if intent is None:
            self.start(self.t_confused(), 't_confused')
            return "didn't understand"
        if self.sleeping and intent not in ('nap', 'quiet', 'hide', 'stay'):
            self.sleeping = False                  # spoken to: wakes up and does it
            self.sound('yawn', 0.4)
        last = getattr(self, 'last_ignored', (None, -99.0))
        repeated = last[0] == intent and self.now - last[1] < 30
        if intent not in ALWAYS and not repeated and random.random() < 0.12:   # being a cat
            self.last_ignored = (intent, self.now)
            self.start(self.t_ignore(), 't_ignore')
            return 'ignoring you (cat) - say it again'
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
        elif intent == 'act_pretty':
            self.start(self.t_act_pretty(), 't_trick')
        elif intent == 'play_dead':
            self.start(self.t_play_dead(), 't_trick')
        elif intent == 'trick':
            choice = random.choice([i for _, i in TRICK_MENU if i not in ('trick', 'sit', 'lie_down')])
            return 'trick: ' + self.obey(choice)
        elif intent == 'hunt':
            self.start(self.t_hunt(), 't_hunt')
        elif intent == 'fetch':
            self.start(self.t_fetch(), 't_fetch')
        elif intent == 'explore':
            return self.obey_screen('any')
        elif intent == 'go_bed':
            spot = app.find_any(('bed', 'box'))
            if not spot:
                app.add_prop('bed')
            self.start(self.t_sleep(), 't_sleep')
        elif intent == 'status':
            self.start(self.t_status(), 't_status')
        elif intent == 'quiet':
            app.quiet_until = self.now + 30 * 60
            app.sounds.purr(False)
            app.say_text('ok... quiet for 30 min', 3)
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

    def t_act_pretty(self):
        yield
        self.app.sounds.play('mew', 0.5)
        self.play('act_pretty', 'front')
        t = 0.0
        while t < 6:
            t += yield
            if random.random() < 0.08:
                self.app.emit('heart')
        yield from self.play_once('slow_blink', 'front')

    def t_play_dead(self):
        yield
        self.say('!', 0.8)
        yield from self.play_once('startled', self.side_view())
        yield from self.play_for('play_dead', self.side_view(), 5)
        yield from self.play_once('shake_off', 'front')
        self.say('heart', 1.5)

    def t_hunt(self):
        yield
        P = self.app.scale
        yield from self.walk_to(self.cursor_x, 'crouch_stalk', near=28 * P / 3, give_up=12)
        self.face_to(self.cursor_x())
        yield from self.play_once('butt_wiggle', self.side_view())
        yield from self.play_once('pounce', self.side_view())
        if self.cursor_near(90):
            yield from self.play_once('swat_cursor', self.side_view())

    def t_fetch(self):
        yield
        P = self.app.scale
        toy = self.app.find_prop('mouse')
        if not toy:
            left, right, floor = self.bounds()
            from ..props_win import Prop
            toy = Prop(self.app, 'mouse', clamp(self.x + self.facing * 120 * P, left, right), floor - 60)
            self.app.props.append(toy)
            while toy.airborne:
                yield
        yield from self.walk_to(lambda: toy.x - self.facing * 14 * P, 'trot', near=6)
        self.face_to(toy.x)
        toy.carried = True
        toy.place()
        yield from self.walk_to(self.cursor_x, 'carry_toy_in_mouth', near=40 * P / 3)
        toy.x, toy.y = self.x + self.facing * 14 * P, self.y
        self.play('bring_toy_drop', self.front_view(), restart=True)
        yield from self.wait(self.anim_len() * 0.5)
        toy.carried = False
        toy.place()
        yield from self.wait(self.anim_len() * 0.5)
        self.say('heart', 2)
        self.sound('chirp', 0.7)

    def t_status(self):
        yield
        mood = self.mood_text()
        self.sound('mew' if mood in ('content', 'very happy') else 'meow', 0.7)
        self.app.say_text("I'm %s" % mood, 3)
        anim = {'very happy': 'happy_spin', 'content': 'slow_blink', 'hungry': 'point_at_bowl',
                'very hungry': 'hungry_meow_long', 'sleepy': 'yawn', 'wants attention': 'plead_eyes',
                'bored': 'sulk_back_turned'}.get(mood, 'meow')
        yield from self.play_once(anim, 'back' if anim == 'sulk_back_turned' else 'front')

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

    def listening_cue(self):
        """Mic is open: turn to the user, ears up, listening bubble until something is heard.
        Works while asleep too: Gizmo wakes at its name."""
        self.app.listening_text('')
        if not (self.held or self.airborne or self.climbing):
            was_asleep = self.sleeping or self.busy_with('t_sleep')
            self.sleeping = False
            self.away = False
            self.start(self.t_listening(was_asleep), 't_listening')

    def heard_nothing(self):
        if self.busy_with('t_listening'):
            self.task = None

    def t_listening(self, woke=False):
        yield
        if woke:                                   # heard its name in its sleep
            self.play('wake_up', 'front', restart=True)
            yield from self.wait(min(0.8, self.anim_len()))
        yield from self.play_once('ear_twitch', 'front')
        yield from self.play_for('watch_typing', 'front', 8)

    def t_confused(self):
        yield
        self.say('?', 1.5)
        yield from self.play_once('head_tilt', 'front')
