"""Toys: yarn, mouse, jingle ball, laser pointer, feather wand."""
import random

from .. import config
from .common import SPEED, clamp


class Play:
    def t_play_toy(self, toy):
        yield
        t = 0.0
        dur = random.uniform(15, 40)
        P = self.app.scale
        while toy.alive and t < dur and self.needs['fun'] < 99:
            dt = yield
            t += dt
            if toy.carried:
                continue
            if toy.dragging:                       # you're holding it: just watch, ready to pounce
                self.face_to(toy.x)
                self.play('crouch_stalk', self.side_view())
                continue
            self.needs['fun'] = min(100, self.needs['fun'] + config.NEEDS['fun']['play_restores_per_s'] * dt)
            dx = toy.x - self.x
            if toy.airborne or abs(dx) > 26 * P:
                tx = toy.x - (1 if dx > 0 else -1) * 16 * P
                gait = 'run' if abs(dx) > 200 else 'trot' if abs(dx) > 60 else 'crouch_stalk'
                left, right, _ = self.bounds()
                tx = clamp(tx, left, right)
                if abs(tx - self.x) > 3:
                    self.facing = 1 if tx > self.x else -1
                    self.x += self.facing * min(abs(tx - self.x), SPEED[gait] * P / 3 * dt)
                    self.play(gait, self.side_view())
                else:
                    self.face_to(toy.x)
                    self.play('crouch_stalk', self.side_view())
                continue
            self.face_to(toy.x)
            r = random.random()
            if toy.kind == 'mouse' and r < 0.25:
                toy.carried = True
                toy.place()
                yield from self.walk_to(self.cursor_x, 'carry_toy_in_mouth', near=40 * P / 3)
                toy.x = self.x + self.facing * 14 * P
                toy.y = self.y
                self.play('bring_toy_drop', self.front_view(), restart=True)
                yield from self.wait(self.anim_len() * 0.5)
                toy.carried = False
                toy.place()
                while self.anim_t < self.anim_len():
                    yield
                self.say('heart', 2)
                self.sound('chirp', 0.7)
            elif toy.kind == 'yarn' and r < 0.15:
                toy.carried = True
                toy.place()
                yield from self.play_for('bunny_kick_on_back', self.side_view(), 3)
                if random.random() < 0.4:
                    yield from self.play_for('tangled_in_yarn', 'front', 3)
                toy.carried = False
                toy.place()
                toy.kick(self.facing * 200, -150)
            elif r < 0.35:
                yield from self.play_once('butt_wiggle', self.side_view())
                yield from self.play_once('pounce', self.side_view())
                toy.kick(self.facing * random.uniform(150, 300), -random.uniform(100, 300))
            else:
                self.play('bat_paw', self.side_view(), restart=True)
                yield from self.wait(0.15)
                toy.kick(self.facing * random.uniform(200, 480), -random.uniform(120, 380))
                while self.anim_t < self.anim_len():
                    yield
        if self.needs['fun'] > 90:
            yield from self.play_once('groom_paw', self.front_view())

    def t_laser(self):
        yield
        P = self.app.scale
        last_seen = self.now
        while True:
            dt = yield
            dot = self.app.find_prop('laser')
            if not dot:
                yield from self.play_once('look_around', self.front_view())
                return
            self.needs['fun'] = min(100, self.needs['fun'] + 5 * dt)
            left, right, floor = self.bounds()
            dx = clamp(dot.x, left, right) - self.x
            high = dot.y < floor - 140 * P / 3
            if high:
                self.face_to(dot.x)
                if abs(dx) > 120:
                    self.facing = 1 if dx > 0 else -1
                    self.x += self.facing * min(abs(dx), SPEED['trot'] * P / 3 * dt)
                    self.play('trot', self.side_view())
                else:
                    self.play('chatter', self.front_view() if self.anim != 'chatter' else self.view)
                    if random.random() < dt * 0.3:
                        self.sound('chatter', 0.6)
                continue
            if abs(dx) > 70 * P / 3:
                self.facing = 1 if dx > 0 else -1
                self.x += self.facing * min(abs(dx), SPEED['run'] * P / 3 * dt)
                self.play('run', self.side_view())
            else:
                self.face_to(dot.x)
                yield from self.play_once('butt_wiggle', self.side_view())
                self.play('pounce', self.side_view(), restart=True)
                x0, tx = self.x, clamp(dot.x, left, right)
                tt = 0.0
                L = self.anim_len()
                while tt < L:
                    tt += yield
                    self.x = x0 + (tx - x0) * min(1, tt / L)

    def t_feather(self):
        yield
        P = self.app.scale
        while True:
            dt = yield
            f = self.app.find_prop('feather')
            if not f:
                return
            self.needs['fun'] = min(100, self.needs['fun'] + 5 * dt)
            left, right, floor = self.bounds()
            dx = clamp(f.x, left, right) - self.x
            if abs(dx) > 30 * P:
                self.facing = 1 if dx > 0 else -1
                self.x += self.facing * min(abs(dx), SPEED['trot'] * P / 3 * dt)
                self.play('trot', self.side_view())
                continue
            self.face_to(f.x)
            height = floor - f.y
            if height > 70 * P:
                self.play('look_up', self.front_view())
            elif height > 30 * P:
                yield from self.play_once(random.choice(['hind_leg_stand_swat', 'double_paw_swat']), self.side_view())
            else:
                yield from self.play_once('pounce', self.side_view())
