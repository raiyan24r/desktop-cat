"""Entry points the app calls: input, desktop events, props, menu actions."""
import math
import random

from .. import config


class Events:
    def on_pet(self):
        self.last_pet = self.now
        if self.held or self.airborne or self.climbing:
            return
        if self.sleeping or self.busy_with('t_petted', 't_sleep'):
            return
        if self.busy_with('t_zoomies', 't_laser', 't_feather', 't_play_toy', 't_jump', 't_climb'):
            return
        self.start(self.t_petted(), 't_petted')

    def on_poke(self):
        if self.held or self.airborne or self.climbing:
            return
        if self.sleeping:
            if random.random() < 0.5:
                self.app.emit('z')
                return
            self.start(self.t_poke_sleeping(), 't_poke')
            return
        self.start(self.t_poke(), 't_poke')

    def on_boop(self):
        if not (self.held or self.airborne or self.climbing):
            self.start(self.t_boop(), 't_boop')

    def pick_up(self):
        self.held = True
        self.climbing = False
        self.sleeping = False
        self.app.sounds.purr(False)
        self.surface = None
        if self.task:
            self.task.close()
            self.task = None
        self.play('held_dangle', 'front', restart=True)
        self.say('?!', 1.0)
        self.sound('mew', 0.8)

    def drop(self, vx, vy):
        self.held = False
        self.vx, self.vy = vx, vy
        self.thrown = math.hypot(vx, vy) > 900
        self.airborne = True
        self.start(self.t_falling(), 'falling')

    def on_keys(self, count):
        now = self.now
        for _ in range(count):
            self.keys.append(now)
        self.keys = [t for t in self.keys if now - t < 1.0]
        if count:
            if now - self.last_key > 4:                 # a gap of 4 s ends a typing streak
                self.type_streak_start = now
            self.last_key = now
        if self.held or self.airborne or self.climbing or self.sleeping:
            return
        spec = config.SPEC['typing']
        if len(self.keys) > 8 and self.cooled('startle') and not self.meeting():
            self.start(self.t_startled(), 't_startled')
            return
        streak = now - (self.type_streak_start or now)
        if streak > 20 * 60:                        # spec: continuous typing for 20 minutes
            if self.cooled('jealous') and not self.meeting():
                self.type_streak_start = now
                self.start(self.t_jealous(), 't_jealous')
                return
        if count and streak > 3 and self.cooled('watch_typing') and \
                (self.task is None or self.busy_with('t_idle', 't_wander', 't_follow')):
            self.cooled('watch_typing', 40)
            if random.random() < self.effect('typing_watch_chance', spec['watch_and_paw']['chance']):
                self.start(self.t_watch_typing(), 't_watch_typing')

    def on_idle_time(self, idle_s):
        away_after = config.SPEC['schedule']['user_away']['idle_minutes'] * 60
        if not self.away and idle_s > away_after and not self.held and not self.airborne:
            self.away = True
            self.start(self.t_sleep(until_back=True), 't_sleep')
        elif self.away and idle_s < 3:
            self.away = False
            if self.busy_with('t_sleep'):
                self.sleeping = False
                self.start(self.t_greet(), 't_greet')

    def on_window_opened(self, rect):
        if self.held or self.airborne or self.climbing or self.sleeping:
            return
        spec = config.SPEC['windows']['investigate_new']
        if self.cooled('investigate') and random.random() < spec['chance']:
            self.cooled('investigate', spec['cooldown_s'])
            self.start(self.t_investigate(rect), 't_investigate')

    def on_food_ready(self, bowl):
        if not (self.held or self.airborne or self.climbing) and self.needs['hunger'] < 92:
            self.say('fish', 1.5)
            self.sound('chirp')
            self.start(self.t_eat(bowl), 't_eat')
        elif not (self.held or self.airborne or self.climbing):
            self.start(self.t_sniff_ignore(bowl), 't_sniff')

    def on_toy_thrown(self, toy):
        if not (self.held or self.airborne or self.climbing or self.sleeping) and not self.busy_with('t_play_toy'):
            self.start(self.t_play_toy(toy), 't_play_toy')

    def on_prop_added(self, prop):
        if self.held or self.airborne or self.climbing:
            return
        if prop.kind == 'bowl':
            self.on_food_ready(prop)
            return
        if prop.kind in ('laser', 'feather'):
            self.start(self.t_laser() if prop.kind == 'laser' else self.t_feather(),
                       't_laser' if prop.kind == 'laser' else 't_feather')
        elif prop.kind in ('fish', 'chicken', 'creamy', 'catnip'):
            self.sleeping = False
            self.start(self.t_treat(prop), 't_treat')
        elif prop.kind in ('yarn', 'mouse', 'jingle'):
            self.start(self.t_play_toy(prop), 't_play_toy')

    def call(self):
        if not (self.held or self.airborne or self.climbing):
            self.start(self.t_called(), 't_called')

    def nap(self):
        if not (self.held or self.airborne or self.climbing):
            self.start(self.t_nap(), 't_sleep')

    def wake(self):
        if self.sleeping:
            self.sleeping = False
            self.start(self.t_wake_up(), 't_wake_up')
