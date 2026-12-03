"""Responses to the user: petting, pokes, boops, landing, typing, greetings, being called."""
import random

from .. import config
from ..config import TRAITS
from .common import SIDE, clamp


class Reactions:
    def t_falling(self):
        yield
        while self.airborne:
            yield

    def t_landed(self, impact):
        yield
        thrown = self.thrown
        self.thrown = False
        yield from self.play_once('land', self.view if self.view in SIDE else self.side_view())
        if thrown or impact > 1400:
            self.say('!', 1)
            yield from self.play_once('shake_off', 'front')
            if TRAITS['sassy'] > 0.5:
                yield from self.play_once('annoyed_tail_lash', self.side_view())
        elif random.random() < 0.5:
            yield from self.play_for('groom_paw', self.front_view(), 2)

    def t_petted(self):
        yield
        self.app.sounds.purr(True)
        if self.anim in ('sleep_belly_up', 'belly_flop', 'belly_rub'):
            name = 'belly_rub'
        else:
            name = random.choice(['being_petted', 'chin_scratch', 'being_petted', 'purr_leaning'])
        view = 'front' if name != 'belly_rub' else self.side_view()
        self.play(name, view)
        long_pet = 0.0
        while self.pet_active(1.2):
            dt = yield
            long_pet += dt
            self.app.sounds.purr(True)
            self.needs['affection'] = min(100, self.needs['affection'] + config.NEEDS['affection']['pet_restores_per_s'] * dt)
            if random.random() < dt * 2.5:
                self.app.emit('heart')
            if name == 'belly_rub' and long_pet > 2.5 and random.random() < dt * 0.3:
                self.app.sounds.purr(False)
                yield from self.play_once('belly_trap_grab', view)
                return
            if long_pet > config.NEEDS['affection']['overstimulated_after_s'] and random.random() < TRAITS['sassy'] * dt:
                self.app.sounds.purr(False)
                yield from self.play_once('ears_back', 'front')
                left, right, _ = self.bounds()
                yield from self.walk_to(clamp(self.x + random.choice((-1, 1)) * 200, left, right), 'trot')
                return
            if self.anim_done():
                self.play(name, view)
        self.app.sounds.purr(False)
        self.needy_stage = 0
        self.ignored_since = self.now
        yield from self.play_once('slow_blink', 'front')

    def t_poke(self):
        yield
        now = self.now
        self.pokes = [t for t in self.pokes if now - t < 4] + [now]
        if now - self.last_naughty < 4:
            self.say('?', 1)
            yield from self.play_once('guilty_freeze', 'front')
            left, right, _ = self.bounds()
            yield from self.walk_to(clamp(self.x + random.choice((-1, 1)) * 220, left, right), 'run')
            return
        if len(self.pokes) >= 3:
            self.pokes = []
            self.face_to(self.cursor_x())
            yield from self.play_once('swat_cursor', self.side_view())
            return
        self.sound(random.choice(['chirp', 'mew']), 0.8)
        r = random.random()
        if r < 0.35:
            yield from self.play_once('ear_twitch', self.front_view())
        elif r < 0.65:
            yield from self.play_once('mew_tiny', 'front')
        else:
            yield from self.play_once('startled', self.view if self.view in SIDE else 'front')
        yield from self.play_for('idle_sit', 'front', 1.5)

    def t_poke_sleeping(self):
        yield
        self.say('...', 1.5)
        yield from self.play_once('ears_back', 'front')
        yield from self.play_once('yawn', 'front')

    def t_boop(self):
        yield
        self.say('heart', 2)
        self.sound('chirp', 0.7)
        self.needs['affection'] = min(100, self.needs['affection'] + 3)
        yield from self.play_once('boop_reaction', 'front')
        yield from self.play_for('idle_sit', 'front', 1.5)

    def t_startled(self):
        yield
        self.cooled('startle', config.SPEC['typing']['startle']['cooldown_s'])
        self.say('!', 1.2)
        yield from self.play_once('startled', self.front_view())
        yield from self.play_once(random.choice(['groom_paw', 'lick_lips', 'shake_off']), self.front_view())

    def t_watch_typing(self):
        yield
        ax = self.app.active_window_center_x()
        if ax is not None and not self.surface and abs(ax - self.x) > 400:
            yield from self.walk_to(ax + random.uniform(-150, 150), 'walk')
        t_idle = 0.0
        while t_idle < 2.5:
            dt = yield
            typing = self.now - self.last_key < 0.6
            t_idle = 0.0 if typing else t_idle + dt
            if typing and random.random() < dt * 1.2:
                self.play('paw_at_typing', 'front')
            elif self.anim != 'paw_at_typing' or self.anim_done():
                self.play('watch_typing', 'front')

    def t_jealous(self):
        yield
        self.cooled('jealous', config.SPEC['typing']['jealous']['cooldown_minutes'] * 60)
        ax = self.app.active_window_center_x()
        if self.surface:
            yield from self.t_hop_down_inner()
        yield from self.walk_to(ax if ax is not None else self.cursor_x(), 'trot')
        self.say('heart', 3)
        self.sound('meow')
        yield from self.play_once('loud_meow', self.side_view())
        yield from self.play_for('plead_eyes', 'front', 30, until=self.pet_active)

    def t_greet(self):
        yield
        if self.anim.startswith('sleep'):
            yield from self.play_once('wake_up', self.side_view())
        yield from self.play_once('stretch', self.side_view())
        yield from self.walk_to(self.cursor_x, 'trot', near=40)
        self.sound('chirp')
        self.say('heart', 2)
        yield from self.play_once('happy_spin', 'front')

    def t_called(self):
        yield
        if random.random() < 0.15:                 # being a cat
            yield from self.play_once('ear_twitch', self.front_view())
            yield from self.play_for('tail_swish', self.side_view(), 2)
            return
        self.say('!', 1)
        if self.surface:
            yield from self.t_hop_down_inner()
        yield from self.walk_to(self.cursor_x, 'trot', near=30)
        self.sound('meow')
        yield from self.play_once('meow', 'front')
