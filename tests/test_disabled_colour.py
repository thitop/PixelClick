"""Every greyed-out button uses the same disabled text colour."""
import customtkinter as ctk

from gui import theme as T


def _buttons(widget):
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkButton):
            yield child
        yield from _buttons(child)


def test_disabled_buttons_share_one_colour(app):
    app._templates.append({"path": "x.png", "pre_delay_ms": 0})
    app._worker.start = lambda: True
    app._build_detector = lambda: True
    app._start()                                   # greys out Select area, Reset and Start
    app.update_idletasks()
    disabled = [b for b in _buttons(app) if b.cget("state") == "disabled"]
    names = {b.cget("text").split()[0] for b in disabled if b.cget("text")}
    assert {"Select", "Reset", "Start"} <= names
    for b in disabled:
        assert b.cget("text_color_disabled") == T.DISABLED, b.cget("text")
