"""Picking the next behaviour from needs, traits, schedule and the focused app."""
import random

from .. import config
from ..config import TRAITS
from .common import wchoice


class Decide:
    def decide(self):
        n = self.needs
        p = config.period()
        quiet_night = p.get('sound') is False
        meeting = self.meeting()
        bowl = self.app.find_prop('bowl')
        toys = self.app.props_of(('yarn', 'mouse', 'jingle'))

        if self.app.find_prop('laser'):
            return self.t_laser(), 't_laser'
        if self.app.find_prop('feather'):
            return self.t_feather(), 't_feather'
        treat = self.app.find_any(('fish', 'chicken', 'creamy', 'catnip'))
        if treat:
            return self.t_treat(treat), 't_treat'
        if bowl and bowl.food > 0.05 and not bowl.tipped and n['hunger'] < 70:
            return self.t_eat(bowl), 't_eat'
        if n['energy'] < config.NEEDS['energy']['seeks_nap_below']:
            return self.t_sleep(), 't_sleep'
        if n['hunger'] < config.NEEDS['hunger']['asks_below'] and self.cooled('beg'):
            return self.t_beg_food(), 't_beg_food'

        traits = TRAITS
        on_window = self.surface is not None
        w = {}
        w['idle'] = 3.0
        w['wander'] = 2.4
        w['sleep'] = (0.25 + (2.5 if n['energy'] < 50 else 0)) * self.effect('nap_weight', 1.0) * (0.6 + traits['lazy'])
        w['zoomies'] = 0 if meeting or n['energy'] < 45 else \
            (0.25 + (2.0 if n['fun'] < 35 else 0)) * traits['playful'] * self.effect('zoomies_weight', 1.0)
        w['play_toy'] = (2.5 if n['fun'] < 60 else 0.8) * len(toys) * traits['playful']
        w['follow'] = 0.7 * traits['curious'] * self.effect('follow_cursor_weight', 1.0)
        w['needy'] = (4.0 if n['affection'] < 35 else 0.15) * traits['cuddly'] * self.effect('interrupt_weight', 1.0) \
            * self.effect('affection_ask_weight', 1.0)
        w['naughty'] = 0 if (meeting or quiet_night) else 0.5 * traits['naughty'] * self.effect('naughty_weight', 1.0) \
            * (1.6 if n['fun'] < 40 else 1.0)
        w['climb'] = 0 if on_window or not self.cooled('climb') else 0.6 * traits['curious']
        w['hop_down'] = 1.2 if on_window else 0
        w['travel'] = 0 if (meeting or not self.cooled('travel') or not self.neighbors()) else 0.45 * traits['curious']
        w['hang_top'] = 0 if (meeting or quiet_night or on_window or not self.cooled('hang_top')
                              or not self.maximized_window()) else 0.3 * traits['playful']
        w['music'] = 0.8 if (self.mood() or {}).get('name') == 'video & music' else 0
        if quiet_night:
            w['zoomies'] = 0
            w['sleep'] *= 3
        if not self.cooled('needy'):
            w['needy'] = 0
        kind = wchoice(list(w.items()))
        if kind == 'idle':
            return self.t_idle(), 't_idle'
        if kind == 'wander':
            return self.t_wander(), 't_wander'
        if kind == 'sleep':
            return self.t_sleep(), 't_sleep'
        if kind == 'zoomies':
            return self.t_zoomies(), 't_zoomies'
        if kind == 'play_toy':
            return self.t_play_toy(random.choice(toys)), 't_play_toy'
        if kind == 'follow':
            return self.t_follow(), 't_follow'
        if kind == 'needy':
            return self.t_needy(), 't_needy'
        if kind == 'naughty':
            return self.t_naughty(), 't_naughty'
        if kind == 'climb':
            return self.t_climb(), 't_climb'
        if kind == 'hop_down':
            return self.t_hop_down(), 't_hop_down'
        if kind == 'music':
            return self.t_music(), 't_music'
        if kind == 'travel':
            return self.t_travel(), 't_travel'
        if kind == 'hang_top':
            return self.t_hang_top(), 't_hang_top'
        return self.t_idle(), 't_idle'
