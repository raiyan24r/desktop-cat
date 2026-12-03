"""Needy and naughty behaviour."""
import random

from .common import clamp, wchoice


class Moods:
    def t_needy(self):
        """Escalates from gentle to dramatic until petted; sulks if ignored."""
        yield
        self.cooled('needy', random.uniform(60, 120))
        stage = self.needy_stage
        self.say('heart', 2.5)
        if stage == 0:
            yield from self.walk_to(self.cursor_x, 'trot', near=40 * self.app.scale / 3)
            self.sound('mew', 0.8)
            yield from self.play_for('plead_eyes', 'front', 6, until=self.pet_active)
        elif stage == 1:
            yield from self.walk_to(self.cursor_x, 'trot', near=30 * self.app.scale / 3)
            yield from self.play_for('paw_tap', self.front_view(), 3, until=self.pet_active)
            self.sound('meow')
            yield from self.play_once('loud_meow', self.side_view())
        elif stage == 2:
            ax = self.app.active_window_center_x()
            yield from self.walk_to(ax if ax is not None else self.cursor_x, 'trot')
            yield from self.play_for('plead_eyes', 'front', 4, until=self.pet_active)
            yield from self.play_once('belly_flop', self.side_view())
            yield from self.play_for('belly_rub', self.side_view(), 5, until=self.pet_active)
        else:
            self.say('...', 2.5)
            yield from self.play_for('sulk_back_turned', 'back', 25, until=self.pet_active)
        if not self.pet_active():
            self.needy_stage = min(3, stage + 1)

    def t_naughty(self):
        yield
        self.last_naughty = self.now
        acts = [('swat_cursor', 2), ('stare_down', 1.5), ('tail_flick_face', 1.5), ('fake_sleep_ambush', 1),
                ('hide_ears_only', 1), ('bite_cursor_run', 1), ('scratch_window', 1)]
        bowl = self.app.find_prop('bowl')
        if bowl and not bowl.tipped and self.needs['hunger'] > 70:
            acts.append(('tip_bowl', 1.5))
        if self.surface and self.app.props_on_surface(self.surface):
            acts.append(('push_off_edge_stare', 4))
        act = wchoice(acts)
        if act == 'swat_cursor' or act == 'bite_cursor_run':
            yield from self.walk_to(self.cursor_x, 'sneak_low', near=24 * self.app.scale / 3)
            yield from self.play_once('butt_wiggle', self.side_view())
            yield from self.play_once(act, self.side_view())
            if act == 'bite_cursor_run':
                left, right, _ = self.bounds()
                yield from self.walk_to(left if self.x > (left + right) / 2 else right, 'run')
        elif act == 'stare_down':
            yield from self.play_for('stare_down', 'front', random.uniform(5, 9))
            yield from self.play_once('slow_blink', 'front')
        elif act == 'tail_flick_face':
            cx = self.cursor_x()
            yield from self.walk_to(cx + random.choice((-1, 1)) * 80, 'walk')
            left, right, _ = self.bounds()
            tx = clamp(cx + (cx - self.x), left, right)
            yield from self.walk_to(tx, 'tail_flick_face')
        elif act == 'fake_sleep_ambush':
            self.play('sleep_curled', self.side_view())
            yield from self.wait(random.uniform(6, 12))
            if self.cursor_near(260):
                self.face_to(self.cursor_x())
                yield from self.play_once('fake_sleep_ambush', self.side_view())
                self.sound('chirp', 0.7)
        elif act == 'hide_ears_only':
            left, right, _ = self.bounds()
            yield from self.walk_to(random.choice((left, right)), 'sneak_low')
            yield from self.play_for('hide_ears_only', 'front', random.uniform(5, 10))
            yield from self.play_once('pounce', self.side_view())
        elif act == 'scratch_window':
            g = self.app.active_window_rect()
            if g and not self.surface:
                edge = g[0] - 6 * self.app.scale if self.x < g[0] + g[2] / 2 else g[0] + g[2] + 6 * self.app.scale
                yield from self.walk_to(edge, 'walk')
                self.face_to(g[0] + g[2] / 2)
            yield from self.play_for('scratch_window', self.side_view(), 3.5)
        elif act == 'tip_bowl':
            side = -1 if self.x < bowl.x else 1
            yield from self.walk_to(lambda: bowl.x + side * 15 * self.app.scale, 'walk')
            self.face_to(bowl.x)
            yield from self.play_once('tip_bowl', self.side_view())
            bowl.tipped = True
            bowl.food = 0.0
            bowl.win.queue_draw()
            self.sound('thump', 0.5)
            yield from self.play_once('guilty_freeze', 'front')
        elif act == 'push_off_edge_stare':
            prop = random.choice(self.app.props_on_surface(self.surface))
            side = -1 if self.x < prop.x else 1
            yield from self.walk_to(lambda: prop.x + side * 14 * self.app.scale, 'walk')
            self.face_to(prop.x)
            self.play('push_off_edge_stare', self.side_view(), restart=True)
            yield from self.wait(self.anim_len() * 0.8)
            prop.kick(-side * 160, -60)
            while self.anim_t < self.anim_len():
                yield
            yield from self.play_for('stare_down', 'front', 3)
