import time
from PIL import ImageGrab
from cangku import ROOT, DEMO


def caiji(app):
    root = app.root
    root.attributes("-topmost", True)
    root.update()
    w = root.winfo_width()
    h = root.winfo_height() - 42
    root.state("normal")
    root.overrideredirect(True)
    root.geometry(f"{w}x{h}+0+0")
    dest = ROOT / "screenshots"
    dest.mkdir(exist_ok=True)

    def wait():
        end = time.monotonic() + 0.28
        while time.monotonic() < end:
            root.update()
            time.sleep(0.025)

    def grab(name):
        wait()
        x = root.winfo_rootx()
        y = root.winfo_rooty()
        w = root.winfo_width()
        h = root.winfo_height()
        pic = ImageGrab.grab((x, y, x + w, y + h))
        pic.save(dest / (name + ".png"))

    def jump(i, page):
        app.choose(app.items[i], page)

    def cancel():
        app.modal.win.destroy()
        wait()

    wait()
    grab("taizhang_01")
    app.filter_by(2)
    jump(19, 0)
    grab("taizhang_02")
    app.preview(DEMO)
    grab("taizhang_03")
    app.modal.confirm()
    wait()
    app.remove()
    grab("taizhang_04")
    app.modal.confirm()
    wait()
    app.switch(0)
    jump(2, 1)
    grab("dongzuo_01")
    jump(82, 1)
    app.set_zoom(1)
    wait()
    app.wave.inspect_edge(app.x.he[2])
    grab("dongzuo_02")
    jump(65, 1)
    app.set_zoom(2)
    grab("dongzuo_03")
    app.wave.inspect_edge(app.x.fen[0])
    app.samples()
    grab("dongzuo_04")
    cancel()
    app.zoom = 0
    jump(96, 1)
    grab("dongzuo_05")
    jump(99, 1)
    app.set_zoom(2)
    grab("dongzuo_06")
    app.zoom = 0
    jump(17, 2)
    for i in range(4):
        app.set_stat(i)
        grab(f"pinggu_{i+1:02d}")
    jump(51, 3)
    for i in range(7):
        if i == 2:
            jump(35, 3)
        if i == 3:
            jump(66, 3)
        if i == 4:
            jump(82, 3)
        if i == 5:
            jump(19, 3)
        if i == 6:
            jump(49, 3)
        app.change_chart(i)
        grab(f"tubiao_{i+1:02d}")
    jump(4, 3)
    app.change_chart(2)
    grab("tubiao_08")
    jump(19, 4)
    grab("fuhe_01")
    app.edit()
    app.modal.inp.insert(
        "end",
        "核对指令上升沿及三极首次闭合时刻。保留本次记录，安排同条件复测。",
    )
    grab("fuhe_02")
    app.modal.confirm()
    grab("fuhe_03")
    app.export()
    grab("fuhe_04")
    cancel()
    jump(65, 5)
    grab("shezhi_01")
    p = app.p.copy()
    p["chuang"] = 5
    p["cv"] = 5
    app.set_form(p)
    app.save()
    grab("shezhi_02")
    app.modal.confirm()
    grab("shezhi_03")
    app.history()
    grab("shezhi_04")
    cancel()
    app.close()
