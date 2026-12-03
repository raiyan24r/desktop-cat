"""Napping, waking up."""
import random

from .common import SLEEP_ANIMS, wchoice


class Sleep:
    def t_sleep(self, until_back=False):
        yield
        if self.surface and random.random() < 0.45:
            name = 'sleep_off_window_edge'
        else:
            box, bed = self.app.find_prop('box'), self.app.find_prop('bed')
            spot = bed or box
            if spot and random.random() < 0.7 and not self.surface:
                yield from self.walk_to(spot.x, 'walk', near=6)
                spot.carried = True
                spot.place()
                name = 'sleep_on_bed' if spot.kind == 'bed' else 'sleep_in_box'
            else:
                spot = None
                name = wchoice(SLEEP_ANIMS)
            if name in ('sleep_curled', 'sleep_donut', 'sleep_tail_over_nose', 'sleep_paw_over_eyes'):
                yield from self.play_once('fall_asleep', self.side_view())
        self.sound('yawn', 0.6)
        view = random.choice([self.side_view(), self.front_view()])
        self.sleeping = True
        self.play(name, view)
        min_t = random.uniform(60, 120)
        t = 0.0
        while True:
            dt = yield
            t += dt
            if until_back:
                if not self.away:
                    break
            elif t > min_t and (self.needs['energy'] >= 98 or t > 25 * 60):
                break
            if self.pet_active():
                self.app.sounds.purr(True)
                if random.random() < dt * 2:
                    self.app.emit('heart')
                self.needs['affection'] = min(100, self.needs['affection'] + 4 * dt)
            else:
                self.app.sounds.purr(False)
            if random.random() < dt * 0.02 and name == 'sleep_side_stretched':
                self.play('dream_twitch', view)
        self.sleeping = False
        self.app.sounds.purr(False)
        box_or_bed = self.app.find_any(('box', 'bed'))
        if box_or_bed and box_or_bed.carried:
            box_or_bed.carried = False
            box_or_bed.place()
        if name in ('sleep_curled', 'sleep_donut', 'sleep_tail_over_nose', 'sleep_paw_over_eyes', 'sleep_loaf'):
            yield from self.play_once('wake_up', view)
        yield from self.play_once('stretch', self.side_view())
        yield from self.play_once('yawn', self.front_view())

    def t_nap(self):
        yield
        self.needs['energy'] = min(self.needs['energy'], 40)
        yield from self.t_sleep()

    def t_wake_up(self):
        yield
        yield from self.play_once('stretch', self.side_view())
        yield from self.play_once('yawn', 'front')
