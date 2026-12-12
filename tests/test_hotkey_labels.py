"""Buttons show the hotkeys set in settings.json, not hard-coded ones."""
import pytest


@pytest.mark.parametrize("raw,shown", [
    ("f10", "F10"), ("F9", "F9"), ("ctrl+shift+s", "Ctrl+Shift+S"),
    ("alt + f4", "Alt+F4"), ("esc", "Esc"),
])
def test_key_label(raw, shown):
    from gui.theme import key_label
    assert key_label(raw) == shown


def _button_texts(widget):
    import customtkinter as ctk
    out = []
    for c in widget.winfo_children():
        if isinstance(c, ctk.CTkButton):
            out.append(c.cget("text"))
        out += _button_texts(c)
    return out


def test_default_keys_shown(app):
    texts = _button_texts(app._settings_frame)
    assert "Snip screen  F10" in texts and "Select area  F9" in texts


def test_custom_keys_shown(make_app):
    app = make_app(hotkeys={"snip_template": "f2", "select_region": "ctrl+r",
                            "start": "f6", "stop": "f7", "pause": "f8"})
    texts = _button_texts(app._settings_frame)
    assert "Snip screen  F2" in texts and "Select area  Ctrl+R" in texts


def test_long_chord_left_off_narrow_button(make_app):
    app = make_app(hotkeys={"snip_template": "ctrl+shift+s", "select_region": "f9",
                            "start": "f6", "stop": "f7", "pause": "f8"})
    texts = _button_texts(app._settings_frame)
    assert "Snip screen" in texts                 # no key: it would not fit
    assert "Select area  F9" in texts
