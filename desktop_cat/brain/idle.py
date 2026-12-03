"""Everyday behaviour: idling, wandering, zoomies, following the cursor, music."""
import random

from .common import SPEED, IDLE_ANIMS, clamp, wchoice


class Idle:
    def t_idle(self):
        yield
        name = wchoice(IDLE_ANIMS)
        view = self.front_view() if random.random() < 0.75 else self.side_view()
        if self.app.meta[name]['loop']:
            yield from self.play_for(name, view, random.uniform(3, 8))
        else:
            yield from self.play_once(name, view)
            yield from self.play_for('idle_sit', view, random.uniform(1, 3))

    def t_wander(self):
        yield
        left, right, _ = self.bounds()
        span = right - left
        if span < 10:
            return
        tx = random.uniform(left, right)
        gait = wchoice([('walk', 6), ('trot', 2), ('tiptoe', 0.5), ('sneak_low', 0.5)])
        yield from self.walk_to(tx, gait)
        if gait == 'trot' and random.random() < 0.3:
            yield from self.play_once('skid_stop', self.side_view())

    def t_zoomies(self):
        yield
        self.say('!', 0.8)
        left, right, _ = self.bounds()
        for i in range(random.randint(3, 7)):
            tx = right if self.x < (left + right) / 2 else left
            tx += random.uniform(-60, 60)
            yield from self.walk_to(tx, 'zoomies', near=8)
            self.needs['fun'] = min(100, self.needs['fun'] + 6)
            self.needs['energy'] -= 2.5
            if random.random() < 0.35:
                yield from self.play_once('skid_stop', self.side_view())
            if random.random() < 0.15:
                yield from self.play_once('trip_and_tumble', self.side_view())
        # pretend nothing happened
        yield from self.play_once(random.choice(['shake_off', 'groom_paw', 'lick_lips']), self.front_view())

    def t_zoomies_inner(self, n):
        left, right, _ = self.bounds()
        for _ in range(n):
            tx = right if self.x < (left + right) / 2 else left
            yield from self.walk_to(tx, 'zoomies', near=8)

    def t_follow(self, dur=None):
        yield
        t = 0.0
        dur = dur or random.uniform(8, 16)
        still_since = None
        last = None
        swat_after = self.effect('swat_cursor_when_still_s', 0) or 0
        while t < dur:
            dt = yield
            t += dt
            cx = self.cursor_x()
            if abs(cx - self.x) > 50 * self.app.scale / 3:
                left, right, _ = self.bounds()
                tx = clamp(cx - self.facing * 30 * self.app.scale / 3, left, right)
                self.facing = 1 if tx > self.x else -1
                gait = 'trot' if abs(tx - self.x) > 200 else 'walk'
                step = min(abs(tx - self.x), SPEED[gait] * self.app.scale / 3 * dt)
                self.x += self.facing * step
                self.play(gait, self.side_view())
                still_since = None
            else:
                self.face_to(cx)
                self.play('watch_typing' if random.random() < 0.01 else self.anim if self.anim in (
                    'idle_sit', 'watch_typing') else 'idle_sit', 'front_right' if self.facing > 0 else 'front_left')
                p = self.app.desk.pointer()
                if p == last:
                    still_since = still_since or self.now
                    if swat_after and self.now - still_since > swat_after and self.cursor_near(90):
                        yield from self.play_once('swat_cursor', self.side_view())
                        still_since = None
                else:
                    still_since = None
                last = p

    def t_music(self):
        yield
        yield from self.play_for('head_bob_music', 'front', random.uniform(6, 12))
        for _ in range(3):
            self.app.emit('note')
            yield from self.wait(0.6)
