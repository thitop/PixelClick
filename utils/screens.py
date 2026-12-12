"""
utils/screens.py — The virtual desktop: the box that holds every monitor.

Windows puts the primary monitor's top-left at (0, 0). A monitor to its left
or above has negative coordinates, so the whole desktop can start at, say,
(-1920, 0). Capture, the area selector and the overlay all work in these
desktop coordinates, which are also what SetCursorPos / SendInput take.
"""

from __future__ import annotations
import ctypes

SM_XVIRTUALSCREEN  = 76
SM_YVIRTUALSCREEN  = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79


def virtual_screen(fallback: tuple[int, int] = (1920, 1080)) -> tuple[int, int, int, int]:
    """(left, top, width, height) of the desktop covering all monitors."""
    try:
        m = ctypes.windll.user32.GetSystemMetrics
        x, y = m(SM_XVIRTUALSCREEN), m(SM_YVIRTUALSCREEN)
        w, h = m(SM_CXVIRTUALSCREEN), m(SM_CYVIRTUALSCREEN)
        if w > 0 and h > 0:
            return x, y, w, h
    except Exception:
        pass
    return 0, 0, fallback[0], fallback[1]


def tk_geometry(box: tuple[int, int, int, int]) -> str:
    """A Tk geometry string for a desktop box; Tk wants "+-1920" for a negative x."""
    x, y, w, h = box
    return f"{w}x{h}+{x}+{y}"


def area_on_desktop(area: tuple[int, int, int, int],
                    desktop: tuple[int, int, int, int] | None = None) -> bool:
    """True if the (x, y, w, h) area lies inside the desktop. False when it
    was selected on a monitor that is no longer connected (or rearranged)."""
    dx, dy, dw, dh = desktop or virtual_screen()
    x, y, w, h = area
    return w > 0 and h > 0 and x >= dx and y >= dy and x + w <= dx + dw and y + h <= dy + dh
