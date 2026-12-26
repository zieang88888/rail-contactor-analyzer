import traceback
from tkinter import ttk, filedialog, messagebox
from cangku import *
from tuxing import *

import customtkinter as ctk

CAIDAN = (
    "试验台账",
    "动作解析",
    "一致性评估",
    "高级图表",
    "复核清单",
    "评估设置",
)


def kuang(
    parent,
    color=BAI,
    side="top",
    fill="x",
    expand=False,
    pad=0,
    **kw,
):
    f = tk.Frame(parent, bg=color, **kw)
    f.pack(
        side=side,
        fill=fill,
        expand=expand,
        padx=pad,
        pady=pad,
    )
    return f


def zi(
    parent,
    text,
    size=11,
    c=MO,
    b=False,
    side="left",
    pad=8,
    py=6,
    **kw,
):
    f = (ZI, size, "bold" if b else "normal")
    w = tk.Label(
        parent,
        text=text,
        bg=parent["bg"],
        fg=c,
        font=f,
        bd=0,
        **kw,
    )
    w.pack(side=side, padx=pad, pady=py, anchor="w")
    return w


def an(parent, t, fn, active=False, side="left", w=None):
    if w is None:
        w = max(64, len(t) * 17 + 24)
    btn = ctk.CTkButton(
        parent,
        text=t,
        command=fn,
        height=34,
        width=w,
        corner_radius=0,
        border_width=0,
        fg_color=QING if active else DAN,
        hover_color=SHEN if active else "#c5e4dd",
        text_color=BAI if active else SHEN,
        font=ctk.CTkFont(
            family=ZI, size=14, weight="bold"
        ),
    )
    btn.pack(side=side, padx=3, pady=5)
    return btn


def xuan(parent, values, i, fn, width=14):
    cb = ttk.Combobox(
        parent,
        values=values,
        width=width,
        state="readonly",
        font=(ZI, 11),
    )
    cb.current(i)
    cb.pack(side="left", padx=7, pady=6, ipady=3)
    cb.bind(
        "<<ComboboxSelected>>",
        lambda e: fn(cb.current()),
    )
    return cb


def xian(parent):
    kuang(parent, XIANSE, height=1)


def qing(parent):
    for w in parent.winfo_children():
        w.destroy()


def yangshi():
    s = ttk.Style()
    s.theme_use("clam")
    s.configure(
        "Treeview",
        background=BAI,
        foreground=MO,
        font=(ZI, 11),
        rowheight=35,
        borderwidth=0,
        fieldbackground=BAI,
        indent=18,
    )
    s.configure(
        "Treeview.Heading",
        background=DAN,
        font=(ZI, 10, "bold"),
        foreground=SHEN,
        borderwidth=0,
        padding=(3, 9),
    )
    s.map(
        "Treeview",
        background=[("selected", QING)],
        foreground=[("selected", BAI)],
    )
    s.configure("TCombobox", padding=3, arrowsize=15)
    s.map(
        "TCombobox",
        fieldbackground=[("readonly", BAI)],
        foreground=[("readonly", MO)],
        selectbackground=[("readonly", BAI)],
        selectforeground=[("readonly", MO)],
    )


class Biaoge:
    def __init__(self, parent, names, widths=None, h=6):
        f = kuang(parent, fill="both", expand=True)
        cols = list(range(len(names)))
        t = self.tree = ttk.Treeview(
            f,
            columns=cols,
            show="headings",
            height=h,
            selectmode="browse",
        )
        f.rowconfigure(0, weight=1)
        f.columnconfigure(0, weight=1)
        t.grid(row=0, column=0, sticky="nsew")
        y = ttk.Scrollbar(
            f, orient="vertical", command=t.yview
        )
        y.grid(row=0, column=1, sticky="ns")
        sx = ttk.Scrollbar(
            f, orient="horizontal", command=t.xview
        )
        sx.grid(row=1, column=0, sticky="ew")
        t.configure(
            yscrollcommand=y.set, xscrollcommand=sx.set
        )
        for i, name in enumerate(names):
            size = (
                widths[i]
                if widths
                else max(74, len(name) * 16 + 17)
            )
            t.column(
                i,
                width=size,
                minwidth=size,
                anchor="center",
            )
            t.heading(
                i,
                text=name,
                command=lambda k=i: self.sort(k),
            )
        t.tag_configure("odd", background="#f3f9f8")
        t.tag_configure("warn", foreground="#9f5329")
        self.reverse = {}
        self.rows = {}

    def sort(self, col):
        t = self.tree
        rev = self.reverse.get(col, False)

        def val(i):
            s = t.set(i, col)
            try:
                return 0, float(s.rstrip("%"))
            except ValueError:
                return 1, s

        for j, i in enumerate(
            sorted(t.get_children(), key=val, reverse=rev)
        ):
            t.move(i, "", j)
        self.reverse[col] = not rev

    def add(
        self,
        values,
        data=None,
        warn=False,
        selected=False,
    ):
        tags = ["odd"] if len(self.rows) % 2 else []
        if warn:
            tags.append("warn")
        t = self.tree
        i = t.insert("", "end", values=values, tags=tags)
        self.rows[i] = data
        if selected:
            t.focus(i)
            t.selection_set(i)
            t.see(i)

    def click(self, fn, double=False):
        t = self.tree

        def keyboard(e):
            row = t.focus()
            if row in self.rows:
                fn(self.rows[row])

        if double:
            t.bind("<Return>", keyboard)
        else:
            t.bind("<KeyRelease>", keyboard)

        def go(e):
            row = t.identify_row(e.y)
            if row and row in self.rows:
                t.selection_set(row)
                fn(self.rows[row])

        t.bind(
            (
                "<Double-1>"
                if double
                else "<ButtonRelease-1>"
            ),
            go,
        )


class Chuang:
    def __init__(self, app, title, width=570, height=390):
        self.app = app
        win = self.win = tk.Toplevel(app.root, bg=BAI)
        win.title(title)
        win.transient(app.root)
        win.resizable(False, False)
        x = (app.root.winfo_screenwidth() - width) // 2
        y = (app.root.winfo_screenheight() - height) // 2
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.grab_set()
        win.bind("<Escape>", lambda e: win.destroy())
        zi(
            kuang(win, MO),
            title,
            14,
            BAI,
            True,
            pad=20,
            py=14,
        )
        self.bar = kuang(win, BEI, "bottom")
        an(self.bar, "取消", win.destroy, side="right")
        self.body = kuang(
            win, pad=15, fill="both", expand=True
        )
        self.error = tk.StringVar()
        zi(
            self.body,
            "",
            10,
            SE[2],
            side="bottom",
            textvariable=self.error,
        )
        app.modal = self

    def ok(self, name, fn):
        def run():
            try:
                fn()
            except (
                ValueError,
                OSError,
                sqlite3.Error,
                csv.Error,
            ) as e:
                self.error.set(str(e)[:46])
                jilu(str(e))
                return
            self.win.destroy()

        self.confirm = run
        an(self.bar, name, run, True, "right")

    def line(self, label, val):
        r = kuang(self.body)
        zi(r, label, 10, HUI, pad=5)
        zi(r, val, 11, MO, True, "right")


class Jiemian:
    def __init__(self, root, ku):
        self.root = root
        self.db = ku
        self.src = "仿真"
        self.page = self.chart = self.zoom = (
            self.filter
        ) = self.stat = 0
        self.base = None
        self.pick = None
        self.msg = tk.StringVar(value="就绪")
        self.root.title(MING + "  " + BAN)
        root.minsize(1100, 720)
        try:
            root.state("zoomed")
        except tk.TclError:
            # 一些窗口管理器不支持 Tk 的 zoomed 状态。
            root.geometry("1100x720")
        root.configure(bg=BEI)
        root.report_callback_exception = self.error
        yangshi()
        self.head()
        self.layout()
        self.reload()
        root.bind(
            "<Control-o>", lambda e: self.open_file()
        )
        root.bind("<Control-e>", lambda e: self.export())
        root.protocol("WM_DELETE_WINDOW", self.close)

    def error(self, kind, e, tb):
        jilu(
            "".join(
                traceback.format_exception(kind, e, tb)
            )
        )
        self.msg.set(str(e))
        messagebox.showerror(
            "无法完成操作", str(e), parent=self.root
        )

    def head(self):
        top = kuang(self.root, MO)
        mark = tk.Canvas(
            top,
            width=50,
            height=48,
            bg=MO,
            highlightthickness=0,
        )
        mark.pack(side="left", padx=(14, 0))
        for y in (13, 24, 35):
            mark.create_line(
                5,
                y,
                16,
                y,
                31,
                y - 7,
                fill="#9fded0",
                width=2,
            )
            mark.create_line(
                32, y, 44, y, fill=BAI, width=2
            )
        zi(top, MING, 16, BAI, True, py=14)
        zi(top, BAN, 10, "#a1d7cc")
        an(
            top,
            "导出结果",
            self.export,
            True,
            "right",
            105,
        )
        an(
            top,
            "导入 CSV",
            self.open_file,
            side="right",
            w=105,
        )
        self.nav = kuang(self.root, BAI)
        self.foot = kuang(self.root, SHEN, "bottom")
        zi(
            self.foot,
            "",
            10,
            BAI,
            pad=14,
            textvariable=self.msg,
        )
        zi(
            self.foot,
            "离线分析   /   初始限值仅供演示",
            10,
            DAN,
            side="right",
            pad=16,
        )

    def layout(self):
        pane = self.pane = tk.PanedWindow(
            self.root,
            orient="horizontal",
            bg=XIANSE,
            bd=0,
            sashwidth=6,
            showhandle=False,
            opaqueresize=True,
        )
        pane.pack(
            fill="both", expand=True, padx=10, pady=10
        )
        self.left = tk.Frame(pane, bg=BAI)
        self.mid = tk.Frame(pane, bg=BAI)
        self.right = tk.Frame(pane, bg=BAI)
        w = self.root.winfo_screenwidth()
        pane.add(
            self.left,
            width=int(w * 0.15),
            minsize=165,
            stretch="never",
        )
        pane.add(self.mid, minsize=590, stretch="always")
        pane.add(
            self.right,
            width=int(w * 0.18),
            minsize=225,
            stretch="never",
        )
        bar = kuang(self.left, BEI)
        zi(bar, "数据源", 11, MO, True)
        self.source = xuan(
            bar, ["仿真", "导入"], 0, self.switch, 6
        )
        self.search = tk.StringVar()
        f = kuang(self.left, pad=6)
        inp = ttk.Entry(
            f,
            textvariable=self.search,
            font=(ZI, 10),
            width=9,
        )
        inp.pack(
            side="left", fill="x", expand=True, ipady=5
        )
        an(f, "定位", self.find, w=54)
        inp.bind("<Return>", lambda e: self.find())

        def search(e):
            inp.focus_set()
            inp.selection_range(0, "end")

        self.root.bind("<Control-f>", search)
        self.count = zi(
            self.left, "", 10, HUI, side="top", pad=14
        )
        self.tree = ttk.Treeview(
            self.left, show="tree", selectmode="browse"
        )
        s = ttk.Scrollbar(
            self.left, command=self.tree.yview
        )
        s.pack(side="right", fill="y")
        self.tree.column("#0", width=148, minwidth=120)
        self.tree.configure(yscrollcommand=s.set)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind(
            "<<TreeviewSelect>>", self.select_tree
        )
        self.tree.tag_configure(
            "bad", foreground="#9f5329"
        )
        self.tree.tag_configure(
            "group",
            font=(ZI, 11, "bold"),
            foreground=SHEN,
        )

    def switch(self, i):
        self.src = ("仿真", "导入")[i]
        self.source.current(i)
        self.page = self.filter = self.stat = 0
        self.base = None
        self.reload()

    def reload(self, key=None):
        self.p = self.db.params(self.src)
        self.items = self.db.load(self.src, self.p)
        self.notes = self.db.notes(self.src)
        self.groups = fenzu(self.items, self.p)
        self.x = next(
            (v for v in self.items if v.key == key),
            None,
        )
        if not self.x and self.items:
            self.x = self.items[0]
        self.make_tree()
        self.show(self.page)

    def make_tree(self):
        t = self.tree
        t.delete(*t.get_children())
        self.map = {}
        self.ids = {}
        batches = {}
        for (b, u), g in self.groups.items():
            if b not in batches:
                batches[b] = t.insert(
                    "",
                    "end",
                    text="批次  " + b,
                    open=True,
                    tags=("group",),
                )
                self.map[batches[b]] = g.all[0]
            j = t.insert(
                batches[b],
                "end",
                text=f"{u}    {len(g.all)} 次",
                open=self.x in g.all,
                tags=("group",),
            )
            self.map[j] = g.all[0]
            for x in g.all:
                tags = (
                    ("bad",) if x.warn or x.errors else ()
                )
                r = t.insert(
                    j,
                    "end",
                    text=f"{x.no:03d}    {x.status}",
                    tags=tags,
                )
                self.ids[x.key] = r
                self.map[r] = x
        self.count.configure(
            text=f"{len(self.groups)} 组   /   {len(self.items)} 次循环"
        )
        if self.x:
            self.focus()

    def focus(self):
        i = self.ids[self.x.key]
        self.tree.focus(i)
        self.tree.selection_set(i)
        self.tree.see(i)

    def find(self):
        q = self.search.get().strip().lower()
        if not q:
            self.msg.set("输入批次、接触器编号或循环号")
            return
        arr = [
            x
            for x in self.items
            if q
            in f"{x.batch} {x.unit} {x.no:03d}".lower()
        ]
        if not arr:
            self.msg.set("未找到匹配的循环")
            return
        j = arr.index(self.x) + 1 if self.x in arr else 0
        self.choose(arr[j % len(arr)])
        self.msg.set(
            f"匹配 {len(arr)} 次，继续定位将查找下一条"
        )

    def select_tree(self, e):
        sel = self.tree.selection()
        if sel and sel[0] in self.map:
            x = self.map[sel[0]]
            if x is not self.x:
                self.choose(x)

    def choose(self, x, page=None):
        self.x = x
        self.focus()
        target = self.page if page is None else page
        if target == 0 and not self.matches(x):
            self.filter = 0
        self.show(target)

    def show(self, i):
        self.page = i
        for f in (self.mid, self.right, self.nav):
            qing(f)
        for j, name in enumerate(CAIDAN):
            an(
                self.nav,
                name,
                lambda n=j: self.show(n),
                i == j,
                w=118,
            )
        if not self.x:
            if i == 5:
                self.msg.set(
                    "可在导入前设置本数据源的参数"
                )
                self.settings()
            else:
                self.empty()
            return
        self.g = self.groups[self.x.key[:2]]
        if (
            i == 0
            and not self.matches(self.x)
            and any(map(self.matches, self.items))
        ):
            self.filter = 0
        x = self.x
        self.msg.set(
            f"{self.src}数据    /    {x.batch}    /    {x.unit}    /    第 {x.no} 次"
        )
        self.detail()
        actions = (
            self.home,
            self.action,
            self.stats,
            self.plots,
            self.review,
            self.settings,
        )
        actions[i]()

    def empty(self):
        self.msg.set("当前数据源没有记录")
        self.title("导入一份完整的试验波形")
        for s in (
            "准备 UTF-8 编码的 CSV 文件，每行一个采样点。",
            "字段顺序为 " + ", ".join(LIE),
            "同一循环的时间递增，指令先断开，再通电，最后断电。",
            "三路触点以 1 表示闭合。时间单位为 ms，电流单位为 A。",
            "单击上方“导入 CSV”选择文件，核对预检信息后写入。",
        ):
            zi(
                self.mid,
                s,
                11,
                side="top",
                pad=20,
                py=10,
            )
        zi(self.right, "文件格式", 13, MO, True, "top")
        zi(
            self.right,
            "参照 data 内的示例波形.csv",
            10,
            HUI,
            side="top",
        )

    def title(self, name, note=""):
        f = kuang(self.mid)
        zi(f, name, 15, MO, True, pad=18, py=13)
        if note:
            zi(f, note, 10, HUI, side="right", pad=14)
        xian(self.mid)

    def pairs(self, rows):
        for label, value in rows:
            f = kuang(self.right)
            zi(f, label, 10, HUI, pad=13, py=4)
            zi(
                f,
                value,
                10,
                MO,
                True,
                "right",
                pad=13,
                py=4,
            )

    def section(self, s):
        zi(
            kuang(self.right, BEI),
            s,
            11,
            SHEN,
            True,
            pad=13,
            py=9,
        )

    def detail(self):
        x, g = self.x, self.g
        self.section("循环详情    /    " + self.src)
        zi(
            self.right,
            x.unit,
            17,
            MO,
            True,
            "top",
            13,
            8,
        )
        self.pairs(
            [
                ("批次", x.batch),
                ("循环", f"{x.no:03d}  ·  {x.status}"),
                ("采样点", str(len(x.t))),
            ]
        )
        if self.page == 1:
            self.section("线圈电流")
            self.pairs(x.dianliu())
        else:
            self.section("动作指标")
            values = []
            for k in XIANG:
                name, u = XIANG[k]
                if k in x.warn:
                    name += " ↑"
                values.append(
                    (
                        name,
                        xianshi(x.val.get(k)) + " " + u,
                    )
                )
            self.pairs(values)
        self.section("组内评估    /    " + g.status)
        self.pairs(
            [
                ("可用次数", f"{g.n} / {len(g.all)}"),
                (
                    "复核意见",
                    beizhu(self.notes.get(x.key), self.p),
                ),
            ]
        )
        lines = (
            x.reasons(self.p)
            or g.problems
            or ["各项结果均在当前限值内"]
        )
        zi(
            self.right,
            "\n".join(lines),
            10,
            SE[2] if x.errors or g.problems else QING,
            side="top",
            pad=12,
            py=9,
            justify="left",
            wraplength=206,
        )

    def cards(self, items):
        f = kuang(self.mid, pad=9)
        for name, val, u in items:
            k = kuang(f, BEI, "left", "both", True, 4)
            zi(
                k,
                name,
                10,
                HUI,
                side="top",
                pad=14,
                py=7,
            )
            zi(
                k,
                str(val) + " " + u,
                16,
                SHEN,
                True,
                "top",
                14,
                6,
            )

    def close(self):
        self.db.db.close()
        self.root.destroy()

    def home(self):
        self.title("试验台账", "双击循环查看动作解析")
        a = self.items
        overs = sum(bool(x.warn) for x in a)
        bad = sum(bool(x.errors) for x in a)
        ok = sum(
            g.status == "一致"
            for g in self.groups.values()
        )
        self.cards(
            [
                ("组内一致", ok, "组"),
                ("动作完整", len(a) - bad, "次"),
                ("单次超限", overs, "次"),
                ("待补测", bad, "次"),
            ]
        )
        f = kuang(self.mid, BEI)
        zi(f, "循环筛选", 10, HUI)
        xuan(
            f,
            [
                "所有循环",
                "当前组",
                "超限",
                "待补测",
                "范围内",
            ],
            self.filter,
            self.filter_by,
            10,
        )
        if not any(map(self.matches, a)):
            self.msg.set(
                "没有符合筛选条件的记录，请切换筛选范围"
            )
            zi(
                self.mid,
                "没有符合条件的循环",
                side="top",
            )
            return
        an(f, "评估本组", lambda: self.show(2))
        an(f, "查看波形", lambda: self.show(1))
        if self.src == "导入":
            an(
                f,
                "移除选中循环",
                self.remove,
                side="right",
            )
        names = [
            "批次",
            "接触器",
            "循环",
            "吸合 ms",
            "释放 ms",
            "合跳 ms",
            "合差 ms",
            "峰值 A",
            "结果",
            "复核意见",
        ]
        table = Biaoge(self.mid, names)
        for x in a:
            if not self.matches(x):
                continue
            vals = [
                xianshi(x.val.get(k))
                for k in (
                    "he",
                    "fen",
                    "tan",
                    "cha",
                    "feng",
                )
            ]
            table.add(
                [
                    *x.key,
                    *vals,
                    x.status,
                    beizhu(self.notes.get(x.key), self.p),
                ],
                x,
                x.status != "范围内",
                x == self.x,
            )
        table.click(self.select_row)
        table.click(lambda x: self.choose(x, 1), True)
        zi(
            kuang(self.mid, BEI),
            "合跳为吸合弹跳时长，合差为吸合同步差。单击表头排序。",
            10,
            HUI,
        )

    def select_row(self, x):
        self.x = x
        self.g = self.groups[x.key[:2]]
        self.focus()
        qing(self.right)
        self.detail()
        self.msg.set(
            f"选中 {x.batch} / {x.unit} / 第 {x.no} 次"
        )

    def matches(self, x):
        if self.filter == 0:
            return True
        if self.filter == 1:
            return x.key[:2] == self.x.key[:2]
        return (
            x.status
            == ("超限", "待补测", "范围内")[
                self.filter - 2
            ]
        )

    def filter_by(self, i):
        self.filter = i
        if not self.matches(self.x):
            self.x = next(
                filter(self.matches, self.items), self.x
            )
            self.focus()
        self.show(0)

    def action(self):
        x = self.x
        self.title(
            "动作解析",
            ("" if x.errors else "双击触点行放大   /   ")
            + f"{x.unit}   /   循环 {x.no:03d}",
        )
        f = kuang(self.mid, BEI)
        for i, t in enumerate(
            ("整段波形", "吸合段", "释放段")
        ):
            an(
                f,
                t,
                lambda j=i: self.set_zoom(j),
                self.zoom == i,
            )
        an(f, "采样明细", self.samples, side="right")
        if x.errors:
            zi(
                self.mid,
                " / ".join(x.errors),
                10,
                SE[2],
                side="top",
            )
        else:
            area = kuang(
                self.mid, side="bottom", height=178
            )
            area.pack_propagate(False)
            names = [
                "触点",
                "首次 ms",
                "稳定 ms",
                "延迟 ms",
                "弹跳 ms",
                "反跳次数",
                "回退 ms",
                "末段 ms",
            ]
            table = Biaoge(area, names, h=3)
            close = self.zoom != 2
            for name, edge in zip(
                JIYI, x.he if close else x.fen
            ):
                table.add(
                    [
                        name
                        + (" 吸合" if close else " 释放"),
                        *[f"{v:g}" for v in edge.row()],
                    ],
                    edge,
                )
            table.click(
                lambda e: self.wave.inspect_edge(e),
                True,
            )
        self.wave = Hua(self.mid, self, "wave")

    def set_zoom(self, i):
        self.zoom = i
        self.show(1)

    def samples(self):
        x = self.x
        d = Chuang(
            self, "采样明细   /   " + x.unit, 880, 590
        )
        f = kuang(d.body)
        zi(f, "跳到采样时间 ms", 10)
        ip = ttk.Entry(f, width=12)
        ip.pack(side="left", ipady=4)
        b = Biaoge(
            d.body,
            [
                "时间 ms",
                "指令",
                "原始 A",
                "处理 A",
                "A 极",
                "B 极",
                "C 极",
            ],
        )
        rows = []
        for i, (t, c, a, *poles) in enumerate(x.points):
            b.add(
                [
                    t,
                    c,
                    a,
                    xianshi(x.filtered[i], 4),
                    *poles,
                ],
                i,
            )
        rows = b.tree.get_children()

        def jump():
            try:
                v = shuzhi(ip.get(), x.t[0], x.t[-1])
            except ValueError as e:
                d.error.set(str(e))
                return
            d.error.set("")
            j = bisect_left(x.t, v)
            b.tree.focus(rows[j])
            b.tree.see(rows[j])
            b.tree.selection_set(rows[j])

        an(f, "跳转", jump, True)
        ip.bind("<Return>", lambda e: jump())
        if self.wave.pin is not None:
            ip.insert(0, str(x.t[self.wave.pin]))
            jump()
        ip.focus_set()
        ip.selection_range(0, "end")

    def stats(self):
        self.title(
            "一致性评估",
            self.x.batch + " / " + self.x.unit,
        )
        g = self.g

        def cv(k):
            return xianshi(g.tj[k]["cv"]) if g.n else "—"

        self.cards(
            [
                ("组内判定", g.status, ""),
                ("可用循环", g.n, "次"),
                ("吸合 CV", cv("he"), "%"),
                ("释放 CV", cv("fen"), "%"),
            ]
        )
        f = kuang(self.mid, BEI)
        for i, name in enumerate(
            (
                "组内统计",
                "跨组对照",
                "偏差排序",
                "各组结论",
            )
        ):
            an(
                f,
                name,
                lambda j=i: self.set_stat(j),
                i == self.stat,
            )
        s = (
            "  /  ".join(g.problems)
            or "样本数、单次指标及两项时间变异系数均满足当前条件"
        )
        zi(
            self.mid,
            s,
            10,
            SE[2] if g.problems else SHEN,
            side="top",
            pad=13,
            py=10,
            wraplength=600,
        )
        if self.stat == 3:
            self.summary()
        elif not g.n:
            zi(
                self.mid,
                "无完整循环，无法计算。请检查采样记录。",
                side="top",
            )
        else:
            (self.group_stats, self.compare, self.rank)[
                self.stat
            ]()

    def set_stat(self, i):
        self.stat = i
        self.show(2)

    def group_stats(self):
        fields = (
            "mu",
            "sd",
            "cv",
            "mid",
            "lo",
            "hi",
            "span",
            "p95",
        )
        table = Biaoge(
            self.mid,
            [
                "指标",
                "单位",
                "均值",
                "标准差",
                "CV %",
                "中位数",
                "最小",
                "最大",
                "极差",
                "P95",
            ],
        )
        for k, (label, u) in XIANG.items():
            s = self.g.tj[k]
            vals = [xianshi(s[t], 3) for t in fields]
            table.add(
                [label, u, *vals],
                warn=k in JI
                and s["cv"] is not None
                and s["cv"] > self.p["cv"],
            )
        zi(
            kuang(self.mid, BEI),
            "样本标准差采用 n − 1 分母。P95 取排序后相邻两点的线性插值。",
            10,
            HUI,
        )

    def compare(self):
        keys = [
            k
            for k, g in self.groups.items()
            if g.n and g != self.g
        ]
        if not keys:
            zi(
                self.mid,
                "另需一组含完整循环的记录作为参照",
                side="top",
            )
            return
        if self.base not in keys:
            self.base = keys[0]
        f = kuang(self.mid)
        zi(f, "参照组", 10)

        def choose_base(j):
            self.base = keys[j]
            self.set_stat(1)

        xuan(
            f,
            [" / ".join(k) for k in keys],
            keys.index(self.base),
            choose_base,
            26,
        )
        table = Biaoge(
            self.mid,
            [
                "指标",
                "单位",
                "当前均值",
                "参照均值",
                "差值",
                "相对偏差 %",
            ],
        )
        for name, u, *vals in self.g.bijiao(
            self.groups[self.base]
        ):
            table.add(
                [
                    name,
                    u,
                    *[xianshi(v, 3) for v in vals],
                ]
            )
        zi(
            kuang(self.mid, BEI),
            "差值取当前组减参照组。请先核对两组试验条件是否一致。",
            10,
            HUI,
        )

    def rank(self):
        f = kuang(self.mid)
        zi(f, "按偏离组内中位数的幅度排序", 10)
        keys = list(XIANG)
        k = self.pick or "he"

        def switch(j):
            self.pick = keys[j]
            self.set_stat(2)

        xuan(
            f,
            [XIANG[j][0] for j in keys],
            keys.index(k),
            switch,
        )
        table = Biaoge(
            self.mid,
            [
                "循环",
                "实测或仿真值",
                "单位",
                "组内中位数",
                "带符号偏差",
                "单次判定",
            ],
        )
        for x in self.g.paiming(k):
            delta = self.g.piancha(x, k)
            table.add(
                [
                    x.no,
                    xianshi(x.val[k], 3),
                    XIANG[k][1],
                    xianshi(self.g.tj[k]["mid"], 3),
                    xianshi(delta, 3),
                    x.status,
                ],
                x,
            )
        table.click(lambda x: self.choose(x, 1), True)

    def summary(self):
        table = Biaoge(
            self.mid,
            [
                "批次",
                "接触器",
                "可用",
                "补测",
                "超限",
                "吸合 CV %",
                "释放 CV %",
                "结论",
            ],
        )
        for key, g in self.groups.items():
            vals = [
                xianshi(g.tj[k]["cv"]) if g.n else "—"
                for k in JI
            ]
            table.add(
                [
                    *key,
                    g.n,
                    g.bad,
                    g.over,
                    *vals,
                    g.status,
                ],
                g,
                g.status != "一致",
                g == self.g,
            )

        def select(g):
            self.stat = 0
            self.choose(g.all[0])

        table.click(select, True)
        zi(
            kuang(self.mid, BEI),
            "双击一组查看统计明细",
            10,
            HUI,
        )

    def plots(self):
        g = self.g
        self.title(
            "高级图表",
            f"{self.x.unit}    /    可用 {g.n} 次",
        )
        bar = kuang(self.mid, BEI)
        for i, s in enumerate(YE):
            an(
                bar,
                s,
                lambda j=i: self.change_chart(j),
                self.chart == i,
                w=84,
            )
        Hua(self.mid, self, "chart")

    def change_chart(self, i):
        self.chart = i
        self.show(3)

    def in_review(self, x):
        return bool(
            self.groups[x.key[:2]].problems
            or x.key in self.notes
        )

    def review(self):
        self.title(
            "复核清单", "单击记录查看原因，双击追溯波形"
        )
        f = kuang(self.mid, BEI)
        zi(
            f,
            "含需复核组、样本不足组及已有意见的循环",
            10,
        )
        an(f, "填写复核意见", self.edit, True, "right")
        an(
            f,
            "追溯波形",
            lambda: self.show(1),
            side="right",
        )
        self.memo = kuang(
            self.mid, BEI, "bottom", height=168
        )
        self.memo.pack_propagate(False)
        table = Biaoge(
            self.mid,
            [
                "批次",
                "接触器",
                "循环",
                "单次结果",
                "组内结果",
                "主要原因",
                "复核意见",
            ],
            [86, 100, 70, 90, 90, 250, 100],
        )
        for x in self.items:
            g = self.groups[x.key[:2]]
            r = self.notes.get(x.key)
            if self.in_review(x) or x is self.x:
                why = (
                    x.reasons(self.p)
                    or g.problems
                    or [
                        (
                            "保留意见"
                            if r
                            else "当前选中，无需复核"
                        )
                    ]
                )
                table.add(
                    [
                        *x.key,
                        x.status,
                        g.status,
                        why[0],
                        beizhu(r, self.p),
                    ],
                    x,
                    bool(x.errors or x.warn),
                    x == self.x,
                )

        def read(x):
            self.select_row(x)
            self.fill_memo()

        table.click(read)
        table.click(lambda x: self.choose(x, 1), True)
        self.fill_memo()
        if not any(map(self.in_review, self.items)):
            self.msg.set(
                "暂无需要复核的循环，仅显示当前选中项"
            )

    def fill_memo(self):
        qing(self.memo)
        x = self.x
        r = self.notes.get(x.key)
        title = f"{x.batch}  /  {x.unit}  /  第 {x.no} 次"
        zi(self.memo, title, 12, MO, True, "top", 14, 6)
        reason = (
            "，".join(
                x.reasons(self.p) or self.g.problems
            )
            or "当前循环无超限"
        )
        box = tk.Text(
            self.memo,
            bg=BEI,
            fg=MO,
            font=(ZI, 11),
            wrap="char",
            bd=0,
            padx=14,
        )
        box.pack(fill="both", expand=True)
        box.insert("end", reason + "\n")
        if r:
            box.insert(
                "end",
                f'{r["stamp"]}    {beizhu(r,self.p)}\n{r["body"]}',
            )
        else:
            box.insert("end", "尚无复核意见")
        box.configure(state="disabled")

    def edit(self):
        x = self.x
        d = Chuang(self, "填写复核意见", 600, 430)
        d.line("接触器", f"{x.batch} / {x.unit} / {x.no}")
        d.line("单次结果", x.status)
        zi(
            d.body,
            "记录采样条件、复查情况和后续处置。保存后替换原意见。",
            10,
            HUI,
            side="top",
        )
        inp = tk.Text(
            d.body,
            font=(ZI, 11),
            height=7,
            wrap="char",
            bg=BEI,
            relief="flat",
            padx=9,
            pady=8,
        )
        inp.pack(fill="both", expand=True)
        if x.key in self.notes:
            inp.insert("end", self.notes[x.key]["body"])

        def save():
            self.db.note(
                self.src,
                x.key,
                inp.get("1.0", "end-1c"),
                self.p,
            )
            self.notes = self.db.notes(self.src)
            self.show(4)
            self.msg.set("已保存复核意见，原判定保留")

        d.inp = inp
        d.ok("保存意见", save)

    def settings(self):
        self.title("评估设置", "当前数据源独立保存")
        bar = kuang(self.mid, BEI)
        an(bar, "保存并重算", self.save, True)
        an(
            bar,
            "填入初始值",
            lambda: self.set_form(moren()),
        )
        an(
            bar,
            "撤销修改",
            lambda: self.set_form(self.p),
        )
        an(bar, "操作记录", self.history, side="right")
        self.form = {}
        for k, (
            name,
            u,
            default,
            lo,
            hi,
        ) in SHE.items():
            f = kuang(self.mid)
            zi(
                f,
                name,
                11,
                MO,
                pad=14,
                py=5,
                width=19,
                anchor="w",
            )
            inp = ttk.Entry(f, width=11, font=(ZI, 11))
            inp.pack(side="left", ipady=2)
            self.form[k] = inp
            zi(f, u, 10, HUI, width=5)
            zi(f, f"{lo:g}  至  {hi:g}", 10, HUI)
            zi(
                f,
                f"初始  {default:g}",
                10,
                SHEN,
                side="right",
                pad=18,
            )
            xian(self.mid)
        self.set_form(self.p)
        zi(
            self.mid,
            "中值窗限奇数，取 1 保留原电流。稳定时长按末次变位后的连续采样计算。",
            10,
            HUI,
            side="top",
            pad=14,
        )
        zi(
            self.mid,
            "初始参数仅供演示。请根据试验方案设置，切换页面会放弃未保存的输入。",
            10,
            SE[2],
            side="top",
            pad=14,
        )

    def set_form(self, p):
        for k, entry in self.form.items():
            entry.delete(0, "end")
            entry.insert(
                0,
                (
                    str(int(p[k]))
                    if int(p[k]) == p[k]
                    else str(p[k])
                ),
            )

    def save(self):
        p = canshu(
            {k: e.get() for k, e in self.form.items()}
        )
        d = Chuang(self, "确认评估参数", 580, 350)
        d.line(
            "重算范围",
            f"{self.src}数据  /  {len(self.items)} 次",
        )
        diff = [
            f"{SHE[k][0]}  {self.p[k]} → {p[k]}"
            for k in p
            if self.p[k] != p[k]
        ]
        zi(
            d.body,
            "，".join(diff)
            or "参数未变化，将重新计算当前数据。",
            10,
            side="top",
            wraplength=510,
            justify="left",
        )

        def apply():
            self.db.save(self.src, p)
            self.reload(self.x.key if self.x else None)
            self.msg.set(
                "参数已保存，全部循环已重算"
                if self.x
                else "参数已保存，将用于下一次导入"
            )

        d.ok("确认保存", apply)

    def history(self):
        d = Chuang(
            self, "操作记录   /   最近 80 项", 890, 540
        )
        t = Biaoge(
            d.body,
            ["操作时间", "操作", "内容"],
            [180, 110, 555],
        )
        for row in self.db.history(self.src):
            t.add(tuple(row))

    def open_file(self):
        name = filedialog.askopenfilename(
            parent=self.root,
            title="选择试验波形",
            initialdir=DATA,
            filetypes=[("波形 CSV", "*.csv")],
        )
        if name:
            self.preview(Path(name))

    def preview(self, path):
        a = duqu(path, self.db.params("导入"))
        d = Chuang(self, "导入预检", 570, 410)
        d.line("文件", path.name)
        d.line("批次数", len(set(x.batch for x in a)))
        d.line("循环数", len(a))
        d.line("采样点", sum(len(x.t) for x in a))
        d.line("需补测", sum(bool(x.errors) for x in a))
        zi(
            d.body,
            "写入“导入”数据源。编号冲突将取消整批写入。",
            10,
            HUI,
            side="top",
        )

        def add():
            self.db.add("导入", a)
            self.switch(1)
            self.choose(
                next(
                    x
                    for x in self.items
                    if x.key == a[0].key
                )
            )
            self.msg.set(f"已写入 {len(a)} 次循环")

        d.ok("写入波形", add)

    def remove(self):
        x = self.x
        if (
            not x
            or self.src != "导入"
            or not self.matches(x)
        ):
            self.msg.set("请先选中导入台账中可见的循环")
            return
        d = Chuang(self, "移除循环", 540, 300)
        d.line(
            "选中循环", f"{x.batch} / {x.unit} / {x.no}"
        )
        d.line("采样点", len(x.t))
        zi(
            d.body,
            "原波形及复核意见将从库中删除，源文件保留。",
            10,
            SE[2],
            side="top",
        )

        def yes():
            self.db.remove(self.src, x.key)
            self.filter = 0
            self.reload()

        d.ok("确认移除", yes)

    def export(self):
        if not self.x:
            self.msg.set("请先导入数据")
            return
        d = Chuang(self, "导出结果", 600, 400)
        d.line("数据源", self.src)
        f = kuang(d.body)
        zi(f, "内容", 10)
        kind = xuan(
            f,
            [
                "评估报告 HTML",
                "指标明细 CSV",
                "原始波形 CSV",
                "变位明细 CSV",
            ],
            0,
            lambda i: None,
            24,
        )
        f = kuang(d.body)
        zi(f, "范围", 10)
        span = xuan(
            f,
            ["当前组", "当前数据源全部循环"],
            0,
            lambda i: None,
            24,
        )
        f = kuang(d.body)
        zi(f, "名称", 10)
        entry = ttk.Entry(f, font=(ZI, 11), width=33)
        entry.pack(side="left", ipady=4)
        entry.insert(
            0,
            self.src
            + "_"
            + datetime.now().strftime("%Y%m%d_%H%M%S"),
        )
        zi(
            d.body,
            "结果保存至 exports 文件夹，同名文件不会覆盖。",
            10,
            HUI,
            side="top",
        )
        zi(
            d.body,
            "导出范围独立于台账筛选，报告保留样本不足提示。",
            10,
            HUI,
            side="top",
        )

        def write():
            i = kind.current()
            arr = (
                self.items
                if span.current()
                else self.g.all
            )
            name = bianhao(entry.get().strip())
            OUT.mkdir(exist_ok=True)
            ext = ".html" if i == 0 else ".csv"
            path = OUT / (name + ext)
            if path.exists():
                raise ValueError("名称已存在，请更改名称")
            if i == 0:
                body = baogao(
                    self.src, arr, self.p, self.notes
                )
            elif i == 1:
                body = csv_text(
                    mingxi(
                        self.src,
                        arr,
                        self.p,
                        self.notes,
                    )
                )
            elif i == 2:
                body = csv_text(yuanshi(arr))
            else:
                body = csv_text(
                    bianwei(self.src, arr, self.p)
                )
            xiechu(path, body)
            self.msg.set(
                "已完成导出    exports / " + path.name
            )

        d.ok("确认导出", write)
