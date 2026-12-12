"""Pressing F9 / F10 again while a selector is open must not stack another."""
import time
from unittest import mock


def _pump(app, seconds=0.35):
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds:   # let after(200, ...) fire
        app.update(); time.sleep(0.01)


def _fake_selector():
    made = []

    class Fake:
        def __init__(self, master, on_select, on_cancel=None):
            self.on_select, self.on_cancel = on_select, on_cancel
            made.append(self)
    return Fake, made


def test_second_snip_or_select_is_ignored_while_one_is_open(app):
    import gui.main_window as mw
    Fake, made = _fake_selector()
    with mock.patch.object(mw, "RegionSelector", Fake):
        app._snip_template()
        app._snip_template()        # F10 again
        app._select_region()        # F9 while snipping
        _pump(app)
        assert len(made) == 1

        made[0].on_cancel()         # Esc closes it...
        _pump(app, 0.05)
        app._select_region()        # ...so a new one may open
        _pump(app)
        assert len(made) == 2


def test_finishing_a_selection_allows_the_next_one(app):
    import gui.main_window as mw
    Fake, made = _fake_selector()
    with mock.patch.object(mw, "RegionSelector", Fake):
        app._select_region(); _pump(app)
        made[0].on_select(10, 10, 100, 80)
        _pump(app, 0.05)
        app._select_region(); _pump(app)
        assert len(made) == 2


def test_second_snip_does_not_change_pause_bookkeeping(app):
    import gui.main_window as mw
    Fake, made = _fake_selector()
    with mock.patch.object(mw, "RegionSelector", Fake):
        app._running = True
        app._snip_template()        # pauses, will resume afterwards
        app._snip_template()        # ignored: must not touch the pause state
        _pump(app)
        made[0].on_cancel(); _pump(app, 0.05)
        assert not app._paused      # resumed exactly once


def test_selector_that_fails_to_open_does_not_block_the_next(app):
    import gui.main_window as mw
    Fake, made = _fake_selector()
    def broken(*a, **k):
        raise RuntimeError("no display")
    with mock.patch.object(mw, "RegionSelector", broken):
        app._snip_template(); _pump(app)
    assert app.state() != "withdrawn"       # window came back
    with mock.patch.object(mw, "RegionSelector", Fake):
        app._snip_template(); _pump(app)
    assert len(made) == 1                   # F10 still works
