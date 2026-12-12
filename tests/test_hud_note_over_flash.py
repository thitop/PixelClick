"""A stop reason in the compact bar is shown at once, not after a flash ends."""


def _running_compact(app):
    app._templates.append({"path": "x.png", "pre_delay_ms": 0})
    app._worker.start = lambda: True
    app._build_detector = lambda: True
    app._start()
    app._enter_mini_hud()
    return app._mini_hud


def test_emergency_stop_replaces_a_flash_straight_away(app):
    hud = _running_compact(app)
    app._select_region()                              # F9 while running: a 2.5 s flash
    assert hud._detail.cget("text") == "Stop to change area"
    app._apply_status({"failsafe": True})             # then the corner is hit
    assert hud._status.cget("text") == "Stopped"
    assert hud._detail.cget("text") == "Emergency stop"
    assert hud._flash_job is None                     # the flash will not come back


def test_stopping_clears_a_flash(app):
    """The flash is about the run ("Stop to change area"): once stopped it is stale."""
    hud = _running_compact(app)
    app._select_region()
    app._stop()
    assert hud._detail.cget("text") == "Ready"
    assert hud._flash_job is None


def test_flash_still_survives_a_status_tick(app):
    """Unchanged: a normal update while running keeps the flash up."""
    hud = _running_compact(app)
    app._select_region()
    hud.update_status(True, 3)
    assert hud._detail.cget("text") == "Stop to change area"
