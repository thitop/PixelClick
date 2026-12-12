"""A delay typed into a row (no Enter, no focus-out) survives a list change."""
import customtkinter as ctk
from conftest import png


def _widgets(w, kind):
    out = []
    for c in w.winfo_children():
        if isinstance(c, kind):
            out.append(c)
        out += _widgets(c, kind)
    return out


def _x_buttons(frame):
    return [b for b in _widgets(frame._tmpl_list, ctk.CTkButton) if not b.cget("text")]


def _three(app, tmp_path):
    paths = [png(tmp_path / f"{n}.png", i) for i, n in enumerate("abc")]
    for p in paths:
        app._add_template(p)
    return paths


def test_typed_delay_kept_when_removing_an_earlier_row(app, tmp_path):
    a, b, c = _three(app, tmp_path)
    sf = app._settings_frame
    entry = _widgets(sf._tmpl_list, ctk.CTkEntry)[2]       # row 3 (c.png)
    entry.delete(0, "end"); entry.insert(0, "1.5")         # typed, never committed
    _x_buttons(sf)[0].invoke()                             # remove row 1 (a.png)
    by_path = {t["path"]: t["pre_delay_ms"] for t in app._templates}
    assert by_path == {b: 0, c: 1500}                      # c kept its delay, b untouched


def test_typed_delay_kept_when_removing_a_later_row(app, tmp_path):
    a, b, c = _three(app, tmp_path)
    sf = app._settings_frame
    entry = _widgets(sf._tmpl_list, ctk.CTkEntry)[0]       # row 1 (a.png)
    entry.delete(0, "end"); entry.insert(0, "2")
    _x_buttons(sf)[1].invoke()                             # remove row 2 (b.png)
    by_path = {t["path"]: t["pre_delay_ms"] for t in app._templates}
    assert by_path == {a: 2000, c: 0}


def test_typed_delay_kept_when_adding_an_image(app, tmp_path):
    a, b, c = _three(app, tmp_path)
    sf = app._settings_frame
    entry = _widgets(sf._tmpl_list, ctk.CTkEntry)[1]
    entry.delete(0, "end"); entry.insert(0, "0.5")
    app._add_template(png(tmp_path / "d.png", 9))           # Add image / Snip rebuilds the list
    assert app._templates[1]["pre_delay_ms"] == 500
