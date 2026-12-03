"""The pet's home on the desktop: a transparent, always-on-top, borderless
window that only catches clicks where the sprite is, and moves around the
screen each frame.

Override-redirect (POPUP) windows on X11 sit in Mutter's top layer, never take
focus, never show in the taskbar/alt-tab, and can be moved freely every frame.
"""
import cairo
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_foreign('cairo')
from gi.repository import Gdk, GLib, Gtk  # noqa: E402


FPS = 30
GRAVITY = 1800.0          # px/s^2
PIXEL = 3                 # screen pixels per art pixel


class PetWindow(Gtk.Window):
    def __init__(self, w, h, on_draw):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_visual(self.get_screen().get_rgba_visual())
        self.set_app_paintable(True)
        self.resize(w, h)
        self.w, self.h = w, h
        self._on_draw = on_draw
        self._shape = None
        self.pos = (None, None)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK
                        | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        self.connect('draw', self._draw)

    def _draw(self, _w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        self._on_draw(cr)
        return True

    def place(self, x, y):
        p = (int(round(x)), int(round(y)))
        if p != self.pos:
            self.pos = p
            self.move(*p)

    def clear_hit(self):
        """Make the whole window click-through."""
        if self._shape != 'none':
            self._shape = 'none'
            self.input_shape_combine_region(cairo.Region())

    def set_hit_rect(self, x, y, w, h):
        """Only this rectangle (window coords) receives the mouse; the rest is click-through."""
        r = (int(x), int(y), max(1, int(w)), max(1, int(h)))
        if r != self._shape:
            self._shape = r
            self.input_shape_combine_region(cairo.Region(cairo.RectangleInt(*r)))
