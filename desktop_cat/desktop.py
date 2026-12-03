"""Desktop integration: where the floor is, which window is focused,
whether the user is typing, and how long they've been idle (X11)."""
import ctypes

import gi

gi.require_version('Gdk', '3.0')
gi.require_version('Wnck', '3.0')
from gi.repository import Gdk, Wnck  # noqa: E402


class _XSSInfo(ctypes.Structure):
    _fields_ = [('window', ctypes.c_ulong), ('state', ctypes.c_int), ('kind', ctypes.c_int),
                ('til_or_since', ctypes.c_ulong), ('idle', ctypes.c_ulong),
                ('eventMask', ctypes.c_ulong)]


class Desktop:
    def __init__(self):
        self.display = Gdk.Display.get_default()
        self.seat = self.display.get_default_seat()
        self.wnck = Wnck.Screen.get_default()
        self._x11 = self._xss = self._dpy = None
        try:
            self._x11 = ctypes.CDLL('libX11.so.6')
            self._x11.XOpenDisplay.restype = ctypes.c_void_p
            self._x11.XQueryKeymap.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
            self._x11.XDefaultRootWindow.restype = ctypes.c_ulong
            self._x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            self._dpy = ctypes.c_void_p(self._x11.XOpenDisplay(None))
            self._keys = (ctypes.c_char * 32)()
            self._prev_keys = bytes(32)
            self._xss = ctypes.CDLL('libXss.so.1')
            self._xss.XScreenSaverAllocInfo.restype = ctypes.POINTER(_XSSInfo)
            self._xss_info = self._xss.XScreenSaverAllocInfo()
            self._root = ctypes.c_ulong(self._x11.XDefaultRootWindow(self._dpy))
        except OSError:
            pass

    # --- geometry -------------------------------------------------------
    def pointer(self):
        _, x, y = self.seat.get_pointer().get_position()
        return x, y

    def area_at(self, x, y):
        """(left, top, right, floor) of the monitor work area containing x,y."""
        mon = self.display.get_monitor_at_point(int(x), int(y))
        wa = mon.get_workarea()
        return wa.x, wa.y, wa.x + wa.width, wa.y + wa.height

    def monitors(self):
        """[{'g': (l, t, r, b) full geometry, 'wa': (l, t, r, b) work area}, ...]"""
        out = []
        for i in range(self.display.get_n_monitors()):
            m = self.display.get_monitor(i)
            g, wa = m.get_geometry(), m.get_workarea()
            out.append({'g': (g.x, g.y, g.x + g.width, g.y + g.height),
                        'wa': (wa.x, wa.y, wa.x + wa.width, wa.y + wa.height),
                        'mm': m.get_width_mm() or g.width * 0.28})
        return out

    def primary_area(self):
        mon = self.display.get_primary_monitor() or self.display.get_monitor(0)
        wa = mon.get_workarea()
        return wa.x, wa.y, wa.x + wa.width, wa.y + wa.height

    # --- user activity --------------------------------------------------
    def key_presses(self):
        """Number of keys newly pressed since the last call (0 if unavailable)."""
        if not self._dpy:
            return 0
        self._x11.XQueryKeymap(self._dpy, self._keys)
        now = bytes(self._keys)
        new = sum(bin(n & ~p & 0xff).count('1') for n, p in zip(now, self._prev_keys))
        self._prev_keys = now
        return new

    def idle_seconds(self):
        if not self._xss:
            return 0.0
        self._xss.XScreenSaverQueryInfo(self._dpy, self._root, self._xss_info)
        return self._xss_info.contents.idle / 1000.0

    def active_window(self):
        """(app_class, title, (x, y, w, h)) of the focused window, or None."""
        self.wnck.force_update()
        w = self.wnck.get_active_window()
        if not w:
            return None
        return w.get_class_group_name() or '', w.get_name() or '', tuple(w.get_geometry())
