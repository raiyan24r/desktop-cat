"""Gizmo's behaviour: needs, schedule, personality, and every reaction.

Each behaviour is a generator ("task") that runs one step per frame and yields;
it receives the frame's dt from `yield`. Interactions interrupt the current task
by starting a new one. When a task ends, `decide()` picks the next one from
Gizmo's needs, traits, the time of day and the focused app.

The behaviour is split by feature into mixins, combined into `Brain` here:
  core       task runner, animation, walking/jumping, surfaces, physics, needs
  decide     choosing the next behaviour
  idle       idling, wandering, zoomies, following the cursor, music
  sleep      naps
  food       bowl, begging, treats
  play       toys, laser, feather
  moods      needy and naughty
  reactions  petting, pokes, boops, landing, typing, greetings
  windows    window tops, getting down, new windows, maximised windows
  displays   screen edges and travelling between monitors
  events     entry points called by the app
  commands   spoken/typed instructions (climb up, follow me, sit...)
"""
from .commands import Commands
from .core import Core
from .decide import Decide
from .displays import Displays
from .events import Events
from .food import Food
from .idle import Idle
from .moods import Moods
from .play import Play
from .reactions import Reactions
from .sleep import Sleep
from .windows import Windows


class Brain(Commands, Events, Reactions, Displays, Windows, Moods, Play, Food, Sleep, Idle, Decide, Core):
    """Gizmo."""


__all__ = ['Brain']
