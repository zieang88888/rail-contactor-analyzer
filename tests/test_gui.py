"""对话框、波形与导入回归检查。只用内存数据库及临时导出目录。"""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import jiemian as ui
from tkinter import ttk


def widgets(frame):
    for w in frame.winfo_children():
        yield w
        yield from widgets(w)


def check(app):
    root = app.root
    root.update()
    assert len(app.items) == 116
    initial = app.items[:]
    app.filter_by(2)
    assert app.x.warn and app.matches(app.x)
    app.filter_by(3)
    assert app.x.errors
    app.choose(initial[0])
    assert app.filter == 0
    app.show(4)
    assert app.x is initial[0]
    app.choose(initial[82], 1)
    app.set_zoom(1)
    root.update()
    x, w = app.x, app.wave
    w.inspect_edge(x.he[2])
    assert w.bounds == (44.5, 52.5)
    assert x.t[w.pin] == 46.5 and "ABC 111" in app.msg.get()
    w.step(1)
    assert x.t[w.pin] == 47 and "ABC 110" in app.msg.get()
    app.samples()
    root.update()
    t = next(v for v in widgets(app.modal.body) if isinstance(v, ttk.Treeview))
    assert float(t.item(t.selection()[0], "values")[0]) == 47
    app.modal.win.destroy()
    w.lock(SimpleNamespace(x=w.fx(50.48)))
    assert x.t[w.pin] == 50.5
    w.draw()
    assert w.find_withtag("cursor")
    w.reset(None)
    assert w.edge is w.pin is None and w.bounds == (7, 100)
    for i in range(7):
        app.change_chart(i)
        root.update()
    app.switch(1)
    assert not app.items
    app.show(5)
    threshold = 42.0489239876
    app.set_form(app.p | dict(he=threshold))
    app.save()
    app.modal.confirm()
    assert app.p["he"] == threshold and app.x is None
    assert float(app.form["he"].get()) == threshold
    app.preview(ui.DEMO)
    app.modal.confirm()
    assert len(app.items) == 116 and app.p["he"] == threshold
    app.filter_by(2)
    key = app.x.key
    app.remove()
    app.modal.confirm()
    assert len(app.items) == 115 and key not in app.ids
    for i in range(4):
        app.export()
        modal = app.modal
        kinds = [v for v in widgets(modal.body) if isinstance(v, ttk.Combobox)]
        kinds[0].current(i)
        kinds[1].current(1)
        e = next(v for v in widgets(modal.body) if v.winfo_class() == "TEntry")
        e.delete(0, "end")
        e.insert(0, "gui" + str(i))
        modal.confirm()
        assert not modal.error.get(), modal.error.get()
    assert len(list(ui.OUT.glob("*"))) == 4
    app.db.add("导入", [next(v for v in initial if v.key == key)])
    assert len(app.db.load("导入", app.p)) == 116
    assert app.db.sql("pragma integrity_check")[0][0] == "ok"


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        ui.OUT = Path(temp)
        app = ui.Jiemian(ui.tk.Tk(), ui.Ku(":memory:"))
        errors = []
        app.root.report_callback_exception = lambda *err: errors.append(err)
        try:
            check(app)
            assert not errors, errors
            print("GUI tests passed")
        finally:
            app.close()
