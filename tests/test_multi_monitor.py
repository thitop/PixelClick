"""Every monitor is scanned, and clicks / the overlay box land on the right one.

The test machine may have one monitor, so a desktop with a 1920x1080 monitor
LEFT of the primary is simulated: the desktop then starts at (-1920, 0).
"""
from unittest import mock

import numpy as np

from detection_worker import DetectionWorker
from tests.test_pre_delay import FakeClick, FakeDetector, _found
from utils.screens import area_on_desktop, tk_geometry

LEFT_MONITOR_DESKTOP = (-1920, 0, 3840, 1080)


# ── capture ────────────────────────────────────────────────────────────────

def test_capture_screen_grabs_all_monitors_and_reports_origin():
    import capture.screen_capture as sc
    grabbed = []

    class FakeSct:
        monitors = [{"left": -1920, "top": 0, "width": 3840, "height": 1080},   # 0 = all
                    {"left": 0, "top": 0, "width": 1920, "height": 1080},       # primary
                    {"left": -1920, "top": 0, "width": 1920, "height": 1080}]

        def grab(self, monitor):
            grabbed.append(monitor)

            class Raw:
                width, height = monitor["width"], monitor["height"]
                raw = bytes(width * height * 4)
            return Raw()

        def close(self): pass

    with mock.patch.object(sc, "_MSS", FakeSct):
        cap = sc.ScreenCapture()
        frame = cap.capture_screen()
        assert frame.shape == (1080, 3840, 3)        # both monitors, not just the primary
        assert cap.screen_origin() == (-1920, 0)
        assert grabbed[0]["left"] == -1920


# ── worker: click and overlay box in desktop coordinates ───────────────────

class DesktopCapture:
    """Whole-desktop capture whose top-left pixel is at (-1920, 0)."""
    def capture_screen(self):
        return np.zeros((50, 50, 3), np.uint8)

    def capture_region(self, x, y, w, h):
        return np.zeros((h, w, 3), np.uint8)

    def screen_origin(self):
        return (-1920, 0)


def _worker(results, statuses):
    click = FakeClick()
    w = DetectionWorker(DesktopCapture(), click, on_update=statuses.append)
    w._detector, w._running, w._auto_click = FakeDetector(results), True, True
    return w, click


def test_click_on_left_monitor_uses_desktop_coordinates():
    statuses = []
    w, click = _worker([_found(100, 50)], statuses)   # 100 px into the left monitor
    w._step()
    assert click.clicks == [(-1820, 50)]               # not (100, 50) on the primary
    assert (statuses[-1]["box_x"], statuses[-1]["box_y"]) == (-1820 - 5, 45)


def test_selected_area_is_still_offset_by_its_own_corner():
    statuses = []
    w, click = _worker([_found(10, 10)], statuses)
    w.set_region(-1000, 200, 300, 300)                 # an area on the left monitor
    w._step()
    assert click.clicks == [(-990, 210)]


def test_capture_without_origin_counts_from_zero():
    """Older / test captures without screen_origin() keep the old behaviour."""
    from tests.test_pre_delay import FakeCapture
    w = DetectionWorker(FakeCapture(), FakeClick())
    assert w._frame_origin() == (0, 0)


# ── selector and overlay span the desktop ──────────────────────────────────

def test_tk_geometry_handles_negative_offsets():
    assert tk_geometry(LEFT_MONITOR_DESKTOP) == "3840x1080+-1920+0"
    assert tk_geometry((0, -1080, 1920, 2160)) == "1920x2160+0+-1080"


def test_overlay_and_selector_cover_the_whole_desktop(app):
    import gui.overlay as ov
    import gui.region_selector as rs
    with mock.patch.object(ov, "virtual_screen", lambda *a: LEFT_MONITOR_DESKTOP), \
         mock.patch.object(rs, "virtual_screen", lambda *a: LEFT_MONITOR_DESKTOP):
        overlay = ov.OverlayWindow(app)
        sel = rs.RegionSelector(app, on_select=lambda *a: None)
        try:
            for win in (overlay, sel):
                win.update_idletasks()
                assert win._desktop == LEFT_MONITOR_DESKTOP
                assert win.geometry().startswith("3840x1080")
            # A box at desktop (-1820, 45) is drawn 100 px into the overlay window.
            overlay.show()
            overlay.update_target(True, -1820, 45, 10, 10)
            assert overlay._canvas.coords(overlay._rect) == [100.0, 45.0, 110.0, 55.0]
        finally:
            overlay.destroy(); sel.destroy()


# ── a saved area on a monitor that is gone ─────────────────────────────────

def test_area_on_desktop():
    assert area_on_desktop((-1000, 200, 300, 300), LEFT_MONITOR_DESKTOP)
    assert not area_on_desktop((-1000, 200, 300, 300), (0, 0, 1920, 1080))   # monitor unplugged
    assert not area_on_desktop((1800, 0, 300, 300), (0, 0, 1920, 1080))     # runs off the edge


def test_start_refuses_an_off_screen_area(app):
    import gui.main_window as mw
    errors = []
    app._templates.append({"path": "x.png", "pre_delay_ms": 0})
    app._region = (-1000, 200, 300, 300)
    with mock.patch.object(mw, "area_on_desktop", lambda *a: False), \
         mock.patch.object(app, "_show_error", lambda t, m: errors.append(t)):
        assert app._build_detector() is False
    assert errors == ["Area is off-screen"]
