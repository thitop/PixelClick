"""Images that cannot be read are flagged, not silently skipped."""
from conftest import png


def test_detector_reports_unreadable_positions(tmp_path):
    from detection.multi_template import MultiTemplateDetector
    good = png(tmp_path / "a.png", 1)
    junk = tmp_path / "junk.png"
    junk.write_bytes(b"not an image")
    det = MultiTemplateDetector([{"path": good}, {"path": tmp_path / "gone.png"},
                                 {"path": junk}, {"path": good}])
    assert det.failed_indices == [1, 2]
    assert det.is_ready()                 # the readable ones still run


def _labels(widget):
    out = []
    for c in widget.winfo_children():
        try:
            out.append(str(c.cget("text")))
        except Exception:
            pass
        out += _labels(c)
    return out


def test_unreadable_row_is_marked_and_status_warns(app, tmp_path):
    good = png(tmp_path / "a.png", 1)
    app._add_template(good)
    app._add_template(tmp_path / "gone.png")
    assert app._unreadable == [1]
    assert "can't read" in _labels(app._settings_frame._tmpl_list)
    assert app._status_text.cget("text") == "Skipping image 2 (can't read it)"

    app._remove_template(1)                # fixing the list clears the warning
    assert app._unreadable == []
    assert "can't read" not in _labels(app._settings_frame._tmpl_list)
    assert app._status_text.cget("text") == "Stopped"


def test_start_says_which_image_is_skipped(app, tmp_path):
    good = png(tmp_path / "a.png", 1)
    app._add_template(good)
    app._add_template(tmp_path / "b.png")
    png(tmp_path / "b.png", 2)
    app._on_templates_changed()           # b.png now exists
    (tmp_path / "b.png").unlink()          # ...and is deleted before Start
    app._worker.start = lambda: True       # do not run the real worker thread
    app._start()
    assert app._unreadable == [1]
    assert app._status_text.cget("text") == "Running, skipping image 2 (can't read it)"


def test_color_mode_does_not_warn_about_images(app, tmp_path):
    app._add_template(tmp_path / "gone.png")
    app._settings_frame.set_mode("Color Detection")
    app._on_mode_change("Color Detection")
    assert app._status_text.cget("text") == "Stopped"


def test_missing_saved_image_is_kept_and_marked(make_app, tmp_path):
    good = png(tmp_path / "a.png", 1)
    app = make_app()
    app._config["templates"] = [{"path": str(good)}, {"path": str(tmp_path / "gone.png")}]
    app._templates.clear()
    app._restore_state()
    assert len(app._templates) == 2       # not dropped from the list
    assert app._unreadable == [1]
