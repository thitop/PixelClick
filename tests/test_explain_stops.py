"""When the app ignores or stops something, it says why, where the user is looking."""
import time


def _pump(app, seconds):
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds:
        app.update(); time.sleep(0.01)


def _run(app):
    """Mark the app as running without starting the real worker thread."""
    app._templates.append({"path": "x.png", "pre_delay_ms": 0})
    app._worker.start = lambda: True
    app._build_detector = lambda: True
    app._start()
    assert app._running


# ── #6: emergency stop in compact view ─────────────────────────────────────

def test_emergency_stop_reason_shows_in_compact_hud(app):
    _run(app)
    app._enter_mini_hud()
    app._apply_status({"failsafe": True})
    hud = app._mini_hud
    assert hud._status.cget("text") == "Stopped"
    assert hud._detail.cget("text") == "Emergency stop"          # not just "Ready"
    assert app._status_text.cget("text").startswith("Emergency stop")


def test_emergency_note_clears_on_next_start(app):
    _run(app)
    app._apply_status({"failsafe": True})
    app._start()
    app._stop()
    assert app._mini_hud._detail.cget("text") == "Ready"


# ── #7: Select area while running ──────────────────────────────────────────

def test_area_buttons_greyed_out_while_running(app):
    buttons = app._settings_frame._area_row.grid_slaves(row=0)
    assert len(buttons) == 2                                       # Select area + Reset
    assert {b.cget("state") for b in buttons} == {"normal"}
    _run(app)
    assert {b.cget("state") for b in buttons} == {"disabled"}
    app._stop()
    assert {b.cget("state") for b in buttons} == {"normal"}


def test_f9_while_running_explains_then_restores_status(app):
    _run(app)
    app._select_region()                                          # F9
    assert app._status_text.cget("text") == "Stop first to change the area"
    assert app.state() != "withdrawn"                             # no selector opened
    _pump(app, 2.7)
    assert app._status_text.cget("text") == "Running"


def test_f9_while_running_in_compact_view_flashes_hud(app):
    _run(app)
    app._enter_mini_hud()
    app._select_region()
    hud = app._mini_hud
    assert hud._detail.cget("text") == "Stop to change area"
    hud.update_status(True, 3)                                    # a status tick mid-flash
    assert hud._detail.cget("text") == "Stop to change area"
    assert hud._toggle.cget("text").startswith("Stop")            # button still updated
    _pump(app, 2.7)
    assert hud._detail.cget("text") == "3 clicks"


def test_f9_message_restores_the_skipping_note(app):
    """After the F9 message, the status goes back to the full running text,
    including the unreadable-image note, not just "Running"."""
    _run(app)
    app._templates.append({"path": "y.png", "pre_delay_ms": 0})
    app._unreadable = {1}
    app._set_running_status()
    running_text = app._status_text.cget("text")
    assert running_text.startswith("Running, ")
    app._select_region()
    _pump(app, 2.7)
    assert app._status_text.cget("text") == running_text
