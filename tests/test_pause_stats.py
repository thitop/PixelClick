"""While paused the stats say so, and Elapsed counts only running time."""
from unittest import mock


def _run(app):
    """Mark the app as running without starting the real worker thread."""
    app._templates.append({"path": "x.png", "pre_delay_ms": 0})
    app._worker.start = lambda: True
    app._worker.pause = lambda: None
    app._worker.resume = lambda: None
    app._build_detector = lambda: True
    app._start()
    assert app._running


def _status(**kw):
    return {"found": True, "confidence": 0.9, "clicks": 4, "fps": 18.0, **kw}


def test_elapsed_does_not_count_paused_time(app):
    import gui.main_window as mw
    now = [1000.0]
    with mock.patch.object(mw.time, "monotonic", lambda: now[0]):
        _run(app)
        now[0] += 60                      # 1 min running
        app._pause_toggle()
        now[0] += 300                     # 5 min paused
        assert app._elapsed_text() == "01:00"
        app._pause_toggle()
        now[0] += 5
        app._apply_status(_status())
        assert app._stats["Elapsed"]._val.cget("text") == "01:05"   # not 06:05


def test_two_pauses_both_excluded(app):
    import gui.main_window as mw
    now = [0.0]
    with mock.patch.object(mw.time, "monotonic", lambda: now[0]):
        _run(app)
        for _ in range(2):
            now[0] += 10; app._pause_toggle()
            now[0] += 100; app._pause_toggle()
        now[0] += 10
        assert app._elapsed_text() == "00:30"


def test_restart_resets_paused_time(app):
    import gui.main_window as mw
    now = [0.0]
    with mock.patch.object(mw.time, "monotonic", lambda: now[0]):
        _run(app)
        app._pause_toggle(); now[0] += 100
        app._stop()                       # stopped while paused
        app._start(); now[0] += 7
        assert app._elapsed_text() == "00:07"


def test_pause_updates_stats_straight_away(app):
    _run(app)
    app._apply_status(_status())
    assert app._stats["Target"]._val.cget("text") == "Found"
    app._pause_toggle()
    st = app._stats
    assert st["Target"]._val.cget("text") == "Paused"
    assert st["Scans/s"]._val.cget("text") == "0"
    assert st["Confidence"]._val.cget("text") == "—"
    assert st["Clicks"]._val.cget("text") == "4"            # kept


def test_late_status_after_pause_does_not_show_found(app):
    _run(app)
    app._pause_toggle()
    app._apply_status(_status(clicks=5))  # posted by the worker just before it paused
    st = app._stats
    assert st["Target"]._val.cget("text") == "Paused"
    assert st["Scans/s"]._val.cget("text") == "0"
    assert st["Clicks"]._val.cget("text") == "5"            # its last click still counts
