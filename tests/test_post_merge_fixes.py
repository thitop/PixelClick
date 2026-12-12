"""Fixes from the review after merging #1-#12."""
import json
from unittest import mock

import pytest

from utils.config import sanitize_config, DEFAULT_CONFIG


# ── 1. Infinity / NaN in settings.json must not stop the app opening ───────

@pytest.mark.parametrize("bad", ["Infinity", "-Infinity", "NaN"])
@pytest.mark.parametrize("key", ["detection_interval_ms", "max_clicks_per_second",
                                 "confidence", "click_delay"])
def test_non_finite_numbers_fall_back_to_defaults(key, bad):
    cfg = json.loads(f'{{"{key}": {bad}}}')       # Python's json accepts these
    out = sanitize_config(cfg)
    assert out[key] == DEFAULT_CONFIG[key]


@pytest.mark.parametrize("bad", ["Infinity", "NaN"])
def test_non_finite_region_or_colour_is_dropped(bad):
    out = sanitize_config(json.loads(
        f'{{"region": [0, 0, {bad}, 100], "color_detection": {{"hue_min": {bad}}}}}'))
    assert out["region"] is None
    assert out["color_detection"]["hue_min"] == DEFAULT_CONFIG["color_detection"]["hue_min"]


# ── 2. Overlay follows a monitor plugged in while the app is open ──────────

def test_overlay_recomputes_desktop_when_shown(app):
    import gui.overlay as ov
    layout = [(0, 0, 1920, 1080)]
    with mock.patch.object(ov, "virtual_screen", lambda *a: layout[0]):
        overlay = ov.OverlayWindow(app)
        try:
            layout[0] = (-1920, 0, 3840, 1080)       # a monitor is plugged in on the left
            overlay.show()
            overlay.update_idletasks()
            assert overlay._desktop == (-1920, 0, 3840, 1080)
            assert overlay.geometry().startswith("3840x1080")
            overlay.update_target(True, -1820, 45, 10, 10)
            assert overlay._canvas.coords(overlay._rect) == [100.0, 45.0, 110.0, 55.0]
        finally:
            overlay.destroy()


# ── 3. Closing the selector some other way (Alt+F4) is a cancel ────────────

def test_closing_selector_window_counts_as_cancel(app):
    import gui.region_selector as rs
    calls = []
    sel = rs.RegionSelector(app, on_select=lambda *a: calls.append("select"),
                            on_cancel=lambda: calls.append("cancel"))
    sel.update()
    sel.tk.eval(sel.protocol("WM_DELETE_WINDOW"))  # what Alt+F4 / close sends
    app.update()
    assert calls == ["cancel"]
    assert not sel.winfo_exists()


def test_alt_f4_on_snip_brings_the_app_back_and_keeps_f10_working(app):
    import gui.main_window as mw
    import time
    opened = []
    real = mw.RegionSelector

    def track(*a, **k):
        s = real(*a, **k); opened.append(s); return s

    def pump(sec):
        t0 = time.monotonic()
        while time.monotonic() - t0 < sec:
            app.update(); time.sleep(0.01)

    with mock.patch.object(mw, "RegionSelector", track):
        app._snip_template(); pump(0.35)
        opened[0].tk.eval(opened[0].protocol("WM_DELETE_WINDOW"))  # Alt+F4
        pump(0.1)
        assert app.state() != "withdrawn"
        assert app._picking is False
        app._snip_template(); pump(0.35)
        assert len(opened) == 2                    # F10 still opens a selector
        opened[1]._on_escape(None); pump(0.1)
