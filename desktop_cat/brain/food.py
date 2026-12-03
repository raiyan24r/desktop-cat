"""Eating from the bowl, begging, treats."""
import random
import time

from .. import config
from .common import SPEED


class Food:
    def t_eat(self, bowl):
        yield
        if self.surface and not bowl.y == self.y:
            yield from self.t_hop_down_inner()
        side = -1 if self.x < bowl.x else 1
        far = abs(bowl.x - self.x) > 300
        yield from self.walk_to(lambda: bowl.x + side * 15 * self.app.scale, 'trot' if far else 'walk', near=4)
        self.face_to(bowl.x)
        hungry = self.needs['hunger'] < 15
        name = 'gobble_hungry' if hungry else random.choice(['eat', 'eat_head_lowered', 'eat', 'chew_with_head_tilt'])
        self.play(name, self.side_view())
        crunch = 0.0
        while bowl.alive and bowl.food > 0.02 and self.needs['hunger'] < 100 and not bowl.tipped:
            dt = yield
            rate = config.NEEDS['hunger']['meal_restores'] / config.NEEDS['hunger']['eating_time_s']
            self.needs['hunger'] = min(100, self.needs['hunger'] + rate * dt)
            bowl.food = max(0.0, bowl.food - dt / config.NEEDS['hunger']['eating_time_s'])
            bowl.win.queue_draw()
            crunch -= dt
            if crunch <= 0:
                crunch = 1.4
                self.app.sounds.play('crunch', 0.5, force=True)
            if name == 'chew_with_head_tilt' and self.anim_t > 2.5:
                self.play('eat', self.side_view())
        yield from self.play_once('lick_lips', self.front_view())
        yield from self.play_for('groom_paw', self.front_view(), 3.0)

    def t_beg_food(self):
        yield
        self.cooled('beg', random.uniform(90, 160))
        yield from self.walk_to(self.cursor_x, 'trot', near=40 * self.app.scale / 3)
        bowl = self.app.find_prop('bowl')
        if bowl and (bowl.food < 0.05 or bowl.tipped):
            self.face_to(bowl.x)
            self.say('fish', 3)
            yield from self.play_once('point_at_bowl', self.front_view())
        self.say('fish', 3)
        self.sound('meow_long')
        yield from self.play_once('hungry_meow_long', 'front')
        yield from self.play_for('plead_eyes', 'front', 6, until=lambda: self.app.find_prop('bowl') and
                                 self.app.find_prop('bowl').food > 0.5)
        if self.needs['hunger'] < config.NEEDS['hunger']['begs_below']:
            self.sound('meow')
            yield from self.play_once('loud_meow', self.side_view())

    def t_treat(self, treat):
        yield
        if self.treats_this_hour() >= config.SPEC['props']['treats']['limit_per_hour']:
            yield from self.walk_to(lambda: treat.x, 'walk', near=40)
            yield from self.play_once('sniff_food_refuse', self.side_view())
            treat.destroy()
            self.app.remove_prop(treat)
            return
        self.say('!', 1)
        self.sound('chirp', 0.8)
        P = self.app.scale
        t = 0.0
        while treat.alive and treat.held_by_cursor and t < 10:
            dt = yield
            t += dt
            dx = treat.x - self.x
            if abs(dx) > 24 * P:
                self.facing = 1 if dx > 0 else -1
                self.x += self.facing * min(abs(dx) - 20 * P, SPEED['trot'] * P / 3 * dt)
                self.play('trot', self.side_view())
                continue
            self.face_to(treat.x)
            dy = self.y - treat.y
            if dy < 34 * P:
                break
            self.play('beg_sit_pretty', 'front_right' if self.facing > 0 else 'front_left')
        if not treat.alive:
            return
        if treat.held_by_cursor and abs(treat.x - self.x) < 30 * P and self.y - treat.y < 40 * P:
            treat.destroy()
            self.app.remove_prop(treat)
            yield from self.play_once('eat_treat_from_cursor', 'front_right' if self.facing > 0 else 'front_left')
        else:
            treat.held_by_cursor = False
            treat.airborne = True
            while treat.alive and treat.airborne:
                yield
            yield from self.walk_to(lambda: treat.x - self.facing * 16 * P, 'trot', near=4)
            self.face_to(treat.x)
            treat.destroy()
            self.app.remove_prop(treat)
            if treat.kind == 'creamy':
                yield from self.play_for('lick_creamy_treat', self.side_view(), 4)
            else:
                yield from self.play_once('eat_treat_from_floor', self.side_view())
        self.app.data['treats_given'].append(time.time())
        effects = {'fish': (15, 0), 'chicken': (10, 5), 'creamy': (5, 10), 'catnip': (2, 3)}
        h, a = effects[treat.kind]
        self.needs['hunger'] = min(100, self.needs['hunger'] + h)
        self.needs['affection'] = min(100, self.needs['affection'] + a)
        if treat.kind == 'catnip':
            yield from self.play_for('catnip_roll', self.side_view(), 5)
            yield from self.t_zoomies_inner(4)
            self.needs['energy'] = max(0, self.needs['energy'] - 30)
        else:
            yield from self.play_once('lick_lips', self.front_view())
            if random.random() < 0.5:
                yield from self.play_once('happy_spin', 'front')

    def treats_this_hour(self):
        cutoff = time.time() - 3600
        given = [t for t in self.app.data['treats_given'] if t > cutoff]
        self.app.data['treats_given'] = given
        return len(given)

    def t_sniff_ignore(self, bowl):
        yield
        yield from self.walk_to(lambda: bowl.x - self.facing * 15 * self.app.scale, 'walk')
        yield from self.play_once('sniff_food_refuse', self.side_view())
