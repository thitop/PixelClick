""""In sequence" carries on from the same image when the list is edited mid-run."""
import threading

import pytest

from conftest import png
from detection.base_detector import DetectionResult
from detection.multi_template import MultiTemplateDetector
from detection_worker import DetectionWorker


class _Img:
    """Stands in for a loaded TemplateMatchDetector."""
    def is_ready(self):
        return True

    def find_target(self, image):
        return DetectionResult(found=True, x=5, y=5, width=4, height=4, confidence=1.0)


def _seq(entries, mode="Sequential"):
    det = MultiTemplateDetector([], mode=mode)
    det._detectors = [(_Img(), e) for e in entries]
    return det


A, B, C, D = ({"path": n, "pre_delay_ms": 0} for n in "abcd")


def _at(entries, index):
    det = _seq(entries)
    det._current_index = index
    return det


# ── the detector carries the position over ────────────────────────────────

@pytest.mark.parametrize("old_index,new_entries,expected", [
    (2, [A, B, C, D], C),   # an image added at the end: still on image 3
    (2, [B, C],       C),   # an image above removed: same image, new number
    (1, [A, C],       C),   # the current image removed: the one after it
    (2, [A, B],       A),   # the current (last) image removed: wraps to the first
    (1, [D, C, B, A], B),   # reordered: follows the image, not the number
])
def test_continue_from(old_index, new_entries, expected):
    new = _seq(new_entries)
    new.continue_from(_at([A, B, C], old_index))
    assert new.current_entry() is expected


def test_continue_from_nothing_left_starts_at_first():
    new = _seq([D])
    new.continue_from(_at([A, B, C], 1))
    assert new.current_entry() is D


def test_continue_from_other_kinds_starts_at_first():
    new = _seq([A, B, C])
    new.continue_from(object())                 # e.g. a ColorDetector
    assert new.current_entry() is A


# ── the worker swaps without losing a click ───────────────────────────────

class _Click:
    enabled = True
    click_count = 0

    def __init__(self, during_click=None):
        self.during_click = during_click

    def failsafe_tripped(self): return False
    def ready(self, override_delay_ms=None): return True

    def move_and_click(self, x, y, duration=0.03, override_delay_ms=None):
        self.click_count += 1
        if self.during_click:
            self.during_click()
        return True


class _Cap:
    def capture_screen(self):
        import numpy as np
        return np.zeros((20, 20, 3), np.uint8)


def test_swap_while_clicking_keeps_the_advance():
    """The list is edited while image 2 is being clicked: the new detector
    must move on to image 3, not click image 2 again."""
    old = _at([A, B, C], 1)
    new = _seq([A, B, C, D])
    w = DetectionWorker(_Cap(), None)
    w._click = _Click(during_click=lambda: w.set_detector(new, keep_position=True))
    w._detector, w._running, w._auto_click = old, True, True
    w._step()
    assert w._detector is new
    assert new.current_entry() is C


def test_swap_between_steps():
    old = _at([A, B, C], 1)
    new = _seq([A, B, C, D])
    w = DetectionWorker(_Cap(), _Click())
    w._detector = old
    w.set_detector(new, keep_position=True)
    assert new.current_entry() is B


def test_start_begins_at_first_image():
    """A fresh Start must not carry the last run's position."""
    w = DetectionWorker(_Cap(), _Click())
    w._detector = _at([A, B, C], 2)
    new = _seq([A, B, C])
    w.set_detector(new)
    assert new.current_entry() is A


# ── the app keeps the position when the list changes mid-run ──────────────

def _running_app(app, tmp_path, n=3):
    for i in range(n):
        app._templates.append({"path": png(tmp_path / f"{i}.png", i), "pre_delay_ms": 0})
    app._settings_frame.set_template_list(app._templates)
    app._worker.start = lambda: True
    app._start()
    assert app._running
    return app._worker


def test_snip_or_add_keeps_the_sequence_position(app, tmp_path):
    w = _running_app(app, tmp_path)
    w._detector.advance(); w._detector.advance()          # now on image 3
    third = app._templates[2]
    app._add_template(png(tmp_path / "new.png", 9))
    assert w._detector.current_entry() is third


def test_removing_an_earlier_image_keeps_the_sequence_position(app, tmp_path):
    w = _running_app(app, tmp_path)
    w._detector.advance(); w._detector.advance()          # on image 3
    third = app._templates[2]
    app._remove_template(0)
    assert w._detector.current_entry() is third


def test_changing_order_mode_keeps_the_position(app, tmp_path):
    w = _running_app(app, tmp_path)
    w._detector.advance()                                 # on image 2
    second = app._templates[1]
    app._on_target_mode_change("Sequential")
    assert w._detector.current_entry() is second
