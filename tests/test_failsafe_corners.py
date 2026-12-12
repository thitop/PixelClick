"""The emergency stop is the desktop's top-left corner, wherever the monitors are."""
from unittest import mock

import pytest

from utils.screens import top_left_corners

PRIMARY = (0, 0, 1920, 1080)                    # (left, top, right, bottom)


@pytest.mark.parametrize("monitors,expected", [
    # one monitor
    ([PRIMARY], [(0, 0)]),
    # second monitor to the LEFT, tops aligned: the corner is the left monitor's
    ([PRIMARY, (-1920, 0, 0, 1080)], [(-1920, 0)]),
    # second monitor to the RIGHT: the primary's (0, 0) is still the corner
    ([PRIMARY, (1920, 0, 3840, 1080)], [(0, 0)]),
    # second monitor ABOVE
    ([PRIMARY, (0, -1080, 1920, 0)], [(0, -1080)]),
    # left monitor set LOWER than the primary: both top-lefts are real corners
    ([PRIMARY, (-1920, 300, 0, 1380)], [(-1920, 300), (0, 0)]),
    # left monitor set HIGHER: only its corner (the primary's left side is covered)
    ([PRIMARY, (-1920, -200, 0, 880)], [(-1920, -200)]),
])
def test_top_left_corners(monitors, expected):
    assert sorted(top_left_corners(monitors)) == sorted(expected)


def _controller_with(monitors):
    import mouse.click_controller as cc
    with mock.patch.object(cc, "monitor_rects", lambda: monitors):
        cc.refresh_failsafe_points()
    return cc, cc.ClickController()


@pytest.fixture(autouse=True)
def _restore_points():
    import mouse.click_controller as cc
    saved = list(cc.pyautogui.FAILSAFE_POINTS)
    yield
    cc.pyautogui.FAILSAFE_POINTS[:] = saved


def test_left_monitor_corner_stops_the_run():
    cc, c = _controller_with([PRIMARY, (-1920, 0, 0, 1080)])
    c._last_failsafe_refresh = float("inf")          # keep the patched layout
    with mock.patch.object(cc.pyautogui, "position", return_value=(-1920, 0)):
        assert c.failsafe_tripped() is True and not c.enabled


def test_primary_origin_still_stops_the_run():
    cc, c = _controller_with([PRIMARY, (-1920, 0, 0, 1080)])
    c._last_failsafe_refresh = float("inf")
    with mock.patch.object(cc.pyautogui, "position", return_value=(0, 0)):
        assert c.failsafe_tripped() is True


def test_other_corners_do_not_stop_the_run():
    cc, c = _controller_with([PRIMARY, (-1920, 0, 0, 1080)])
    c._last_failsafe_refresh = float("inf")
    for pos in [(-1920, 1079), (1919, 0), (1919, 1079), (-1, 0)]:
        with mock.patch.object(cc.pyautogui, "position", return_value=pos):
            assert c.failsafe_tripped() is False and c.enabled, pos


def test_pyautogui_uses_the_same_points():
    """pyautogui's own check (inside moveTo / click) reads FAILSAFE_POINTS too."""
    cc, _ = _controller_with([PRIMARY, (-1920, 0, 0, 1080)])
    assert (-1920, 0) in cc.pyautogui.FAILSAFE_POINTS
    assert (0, 0) in cc.pyautogui.FAILSAFE_POINTS


def test_layout_is_reread_while_running():
    """A monitor plugged in mid-run: its corner works within about a second."""
    import mouse.click_controller as cc
    layout = [[PRIMARY]]
    with mock.patch.object(cc, "monitor_rects", lambda: layout[0]):
        cc.refresh_failsafe_points()
        c = cc.ClickController()
        layout[0] = [PRIMARY, (-1920, 0, 0, 1080)]
        c._last_failsafe_refresh = 0.0               # the refresh interval has passed
        with mock.patch.object(cc.pyautogui, "position", return_value=(-1920, 0)):
            assert c.failsafe_tripped() is True


def test_no_monitor_info_keeps_the_primary_corner():
    cc, _ = _controller_with([])
    assert cc.pyautogui.FAILSAFE_POINTS == [(0, 0)]
