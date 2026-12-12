"""The panel's mode, image order, scan interval and click method survive a restart."""
from unittest import mock

import pytest


@pytest.mark.parametrize("key,bad", [
    ("detection_mode", "image"), ("detection_mode", None),
    ("target_order", "Random"), ("target_order", ["Sequential"]),
    ("click_mode", "hardware"), ("click_mode", 1),
    ("detection_interval_ms", 33), ("detection_interval_ms", "50"),
    ("detection_interval_ms", True),
])
def test_sanitize_replaces_bad_panel_values(key, bad):
    from utils.config import DEFAULT_CONFIG, sanitize_config, _deep_merge
    cfg = _deep_merge(DEFAULT_CONFIG, {key: bad})
    assert sanitize_config(cfg)[key] == DEFAULT_CONFIG[key]


def test_sanitize_keeps_good_panel_values():
    from utils.config import DEFAULT_CONFIG, sanitize_config, _deep_merge
    good = {"detection_mode": "color", "target_order": "First Found",
            "click_mode": "normal", "detection_interval_ms": 200}
    clean = sanitize_config(_deep_merge(DEFAULT_CONFIG, good))
    assert {k: clean[k] for k in good} == good


def test_saved_panel_values_are_restored(make_app):
    app = make_app(detection_mode="color", target_order="First Found",
                   detection_interval_ms=20, click_mode="normal")
    sf = app._settings_frame
    assert sf.get_mode() == "Color Detection"
    assert sf.get_target_mode() == "First Found"
    assert sf.get_interval_ms() == 20
    assert sf.get_click_mode() == "normal"
    # The live objects follow the panel, not just the widgets.
    assert app._worker._interval_ms == 20
    assert app._click_ctrl.click_mode == "normal"


def test_panel_values_are_saved_on_close(app):
    import gui.main_window as mw
    sf = app._settings_frame
    sf.set_mode("Color Detection")
    sf.set_target_mode("First Found")
    sf.set_interval_ms(100)
    sf.set_click_mode("normal")

    saved = {}
    with mock.patch.object(mw, "save_config", lambda c: saved.update(c) or True):
        app._save_config_state()

    assert saved["detection_mode"] == "color"
    assert saved["target_order"] == "First Found"
    assert saved["detection_interval_ms"] == 100
    assert saved["click_mode"] == "normal"

