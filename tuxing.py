import tkinter as tk
from math import sin, cos, pi
from bisect import bisect_right
from dongzuo import *

MO = "#153e3c"
QING = "#087b72"
SHEN = "#125952"
DAN = "#e1f2ed"
HUI = "#567370"
BEI = "#f2f7f6"
BAI = "#ffffff"
XIANSE = "#dbe8e5"
SE = (QING, "#4e82ae", "#bb703e", "#8562a7")
ZI = "Microsoft YaHei UI"
YE = (
    "动作序列",
    "时间分布",
    "限值热图",
    "时延关联",
    "动作时序",
    "特性雷达",
    "累计分布",
)
EN = (
    "Run sequence",
    "Box plot",
    "Limit heatmap",
    "Scatter plot",
    "Timing diagram",
    "Radar chart",
    "Empirical distribution",
)
REF = (
    "Run-Sequence Plot",
    "Box Plot",
    "Measures of Scale",
    "Scatter Plot",
    "Run-Sequence Plot",
    "Measures of Location",
    "Measures of Location",
)
TITLE = (
    "吸合与释放延迟",
    "动作时间分位区间",
    "指标占上限比例",
    "吸合与释放配对",
    "三极首次动作至稳定",
    "平均水平与最坏值",
    "动作时间累计占比",
)
TIP = (
    "横轴为循环号，跳过待补测记录。",
    "箱体覆盖中间 50%，须线连接最小值与最大值。",
    "颜色越深越接近或超过限值。橙色表示超限。",
    "每个点对应一次循环，标签为循环号。重合点沿用同一坐标。",
    "条带从指令边沿开始，深色段为首次变位到末次变位。",
    "各轴按本项上限归一，虚线为上限。",
    "阶梯每次上升代表该时间及以下的累计比例增加。",
)


def dengfen(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def kuoda(seq):
    a, b = min(seq), max(seq)
    pad = max(0.1, (b - a) * 0.16)
    return a - pad, b + pad


class Hua(tk.Canvas):
    def __init__(self, parent, app, mode):
        super().__init__(
            parent,
            bg=BAI,
            highlightthickness=0,
            width=300,
            height=180,
        )
        self.app = app
        self.mode = mode
        self.pack(fill="both", expand=True)
        self.bind("<Configure>", self.draw)
        if mode == "wave":
            self.pin = self.edge = None
            self.hint = app.msg.get()
            self.bind("<Motion>", self.move)
            self.bind("<Leave>", self.leave)
            self.bind("<Button-1>", self.lock)
            self.bind("<Left>", lambda e: self.step(-1))
            self.bind("<Right>", lambda e: self.step(1))
            self.bind("<Escape>", self.reset)

    def txt(
        self,
        x,
        y,
        text,
        c=HUI,
        sz=10,
        anchor="center",
        bold=False,
        **kw,
    ):
        f = (ZI, sz, "bold" if bold else "normal")
        self.create_text(
            x,
            y,
            text=text,
            font=f,
            fill=c,
            anchor=anchor,
            **kw,
        )

    def line(self, pts, c=XIANSE, w=1, **kw):
        if len(pts) > 1:
            self.create_line(*pts, fill=c, width=w, **kw)

    def box(self, a, b, c, d, color, border=""):
        self.create_rectangle(
            a, b, c, d, fill=color, outline=border
        )

    def dot(self, x, y, i, r=4):
        self.create_oval(
            x - r,
            y - r,
            x + r,
            y + r,
            fill=SE[i],
            outline=BAI,
            width=1,
        )

    def draw(self, event=None):
        self.delete("all")
        self.w = self.winfo_width()
        self.h = self.winfo_height()
        if self.w < 200 or self.h < 120:
            return
        self.l = 94
        self.r = self.w - 54
        self.top = 92
        self.bot = self.h - 88
        self.x = self.app.x
        self.g = self.app.g
        self.p = self.app.p
        if self.mode == "wave":
            self.wave()
            return
        i = self.app.chart
        self.txt(
            24,
            30,
            TITLE[i] + "   /   " + EN[i],
            MO,
            13,
            "w",
            True,
        )
        self.txt(24, 58, TIP[i], anchor="w")
        self.txt(
            22,
            self.h - 18,
            "Method reference   ·   NIST / " + REF[i],
            sz=9,
            anchor="w",
        )
        if not self.g.n or i == 4 and self.x.errors:
            self.txt(
                self.w / 2,
                self.h / 2,
                "采样不完整，请核对触点或改选循环",
            )
            return
        fs = (
            self.seq,
            self.boxplot,
            self.heat,
            self.scatter,
            self.timing,
            self.radar,
            self.cdf,
        )
        fs[i]()

    def xy(self, a, b, c, d):
        self.fx = lambda v: self.l + (v - a) * (
            self.r - self.l
        ) / (b - a)
        self.fy = lambda v: self.bot - (v - c) * (
            self.bot - self.top
        ) / (d - c)

    def axes(self, xname, yname, xt, yt):
        for v in yt:
            y = self.fy(v)
            self.line([(self.l, y), (self.r, y)])
            self.txt(
                self.l - 10, y, f"{v:.2f}", anchor="e"
            )
        for v in xt:
            x = self.fx(v)
            self.line([(x, self.top), (x, self.bot)], BEI)
            self.txt(x, self.bot + 16, f"{v:.5g}")
        self.line(
            [
                (self.l, self.top),
                (self.l, self.bot),
                (self.r, self.bot),
            ],
            HUI,
        )
        self.txt(
            (self.r + self.l) / 2,
            self.bot + 46,
            xname,
            MO,
        )
        self.txt(
            21,
            (self.top + self.bot) / 2,
            yname,
            MO,
            angle=90,
        )

    def legend(self, names):
        for i, name in enumerate(names):
            x = self.w - 120 * (len(names) - i)
            self.line([(x, 32), (x + 22, 32)], SE[i], 3)
            self.txt(
                x + 30,
                32,
                name,
                SE[i],
                anchor="w",
                bold=True,
            )

    def path(self, pts, j, labels=None):
        self.line(pts, SE[j], 2)
        skip = max(1, len(pts) // 12)
        for i, (x, y) in enumerate(pts):
            self.dot(x, y, j)
            if labels and i % skip == 0:
                self.txt(x, y - 15, labels[i], SE[j], 9)

    def seq(self):
        ids = [x.no for x in self.g.good]
        a, b = kuoda(
            self.g.values("he") + self.g.values("fen")
        )
        self.xy(ids[0] - 0.3, ids[-1] + 0.3, a, b)
        self.axes(
            "循环号 / Cycle",
            "时间 / ms",
            ids[:: max(1, len(ids) // 14)],
            dengfen(a, b, 6),
        )
        self.legend(["吸合", "释放"])
        for j, k in enumerate(JI):
            vals = self.g.values(k)
            pts = [
                (self.fx(i), self.fy(v))
                for i, v in zip(ids, vals)
            ]
            self.path(pts, j, [f"{x:g}" for x in vals])

    def boxplot(self):
        a, b = kuoda(
            self.g.values("he") + self.g.values("fen")
        )
        self.xy(0, 3, a, b)
        self.axes(
            "动作阶段 / Stage",
            "时间 / ms",
            [],
            dengfen(a, b, 6),
        )
        for i, k in enumerate(JI):
            d = self.g.tj[k]
            x = self.fx(i + 1)
            ys = [
                self.fy(d[t])
                for t in ("lo", "q1", "mid", "q3", "hi")
            ]
            lo, q1, mid, q3, hi = ys
            w = min(70, self.w / 14)
            self.line([(x, lo), (x, hi)], SE[i], 2)
            self.box(x - w, q3, x + w, q1, DAN, SE[i])
            self.line(
                [(x - w, mid), (x + w, mid)], SE[i], 4
            )
            for y in (lo, hi):
                self.line(
                    [(x - w / 2, y), (x + w / 2, y)],
                    SE[i],
                    2,
                )
            self.txt(x, self.bot + 19, XIANG[k][0], SE[i])
            for j, t in enumerate(
                ("hi", "q3", "mid", "q1", "lo")
            ):
                name = (
                    "最大",
                    "Q3",
                    "中位",
                    "Q1",
                    "最小",
                )[j]
                y = max(
                    self.top + 42,
                    min(mid, self.bot - 42),
                )
                self.txt(
                    x + w + 8,
                    y + 21 * (j - 2),
                    f"{name}  {d[t]:.2f}",
                    SE[i],
                    9,
                    "w",
                )

    def heat(self):
        data = self.g.good
        n = min(18, max(1, (self.bot - self.top) // 26))
        start = sum(x.no < self.x.no for x in data)
        start = max(0, min(start - n // 2, len(data) - n))
        data = data[start : start + n]
        dx = (self.r - self.l) / len(XIAN)
        dy = (self.bot - self.top) / len(data)
        self.txt(
            self.l - 10, self.top, "循环", anchor="e"
        )
        for j, k in enumerate(XIAN):
            x = self.l + dx * j
            self.txt(
                x + dx / 2, self.top, XIANG[k][0], MO, 9
            )
            for i, v in enumerate(data):
                y = self.top + dy * i + 16
                if j == 0:
                    self.txt(
                        x - 10,
                        y + dy / 2,
                        str(v.no),
                        anchor="e",
                    )
                t = v.val[k] / self.p[k]
                c = (
                    "#e7f5f0",
                    "#b8e2d7",
                    "#76beaf",
                    "#318f81",
                    SHEN,
                )[max(0, min(4, int(t * 5)))]
                if k in v.warn:
                    c = SE[2]
                self.box(
                    x + 1,
                    y + 1,
                    x + dx - 1,
                    y + dy - 1,
                    c,
                )
                self.txt(
                    x + dx / 2,
                    y + dy / 2,
                    f"{t:.1%}",
                    BAI if t >= 0.6 else MO,
                    10,
                )
        self.txt(
            self.w / 2,
            self.bot + 46,
            "按当前循环定位   /   Value as % of limit",
        )

    def scatter(self):
        a, b = kuoda(self.g.values("he"))
        c, d = kuoda(self.g.values("fen"))
        self.xy(a, b, c, d)
        self.axes(
            "吸合 / Closing (ms)",
            "释放 / Opening (ms)",
            dengfen(a, b, 5),
            dengfen(c, d, 5),
        )
        pts = defaultdict(list)
        for x in self.g.good:
            pts[x.val["he"], x.val["fen"]].append(x.no)
        for (h, f), ids in pts.items():
            x, y = self.fx(h), self.fy(f)
            self.dot(x, y, 0, 6)
            s = ",".join(map(str, ids[:3]))
            if len(ids) > 3:
                s += "…"
            self.txt(x, y - 16, "#" + s, MO)

    def timing(self):
        items = self.x.he + self.x.fen
        ma = max(1, max(e.final for e in items))
        self.xy(0, ma * 1.24, 0, 6)
        self.axes(
            "指令后的时间 / Delay (ms)",
            "",
            dengfen(0, ma, 5),
            [],
        )
        for i, e in enumerate(items):
            y = self.fy(5.5 - i)
            a = self.fx(e.delay)
            b = self.fx(e.final)
            self.txt(
                self.l - 10,
                y,
                ("合 " if i < 3 else "分 ") + JIYI[i % 3],
                anchor="e",
            )
            self.box(self.l, y - 11, a, y + 11, "#acdcd1")
            self.box(
                a, y - 11, max(a + 2, b), y + 11, SHEN
            )
            self.txt(
                b + 6,
                y,
                f"{e.delay:g} + {e.span:g}",
                MO,
                10,
                "w",
            )

    def radar(self):
        self.legend(["均值", "最大"])
        a = [self.g.tj[k]["mu"] / self.p[k] for k in XIAN]
        b = [self.g.tj[k]["hi"] / self.p[k] for k in XIAN]
        r = min(
            self.w * 0.35, (self.bot - self.top) * 0.42
        )
        cx, cy = (
            self.w / 2,
            (self.top + self.bot) / 2 + 8,
        )
        ma = max(1, max(b))

        def point(i, v):
            t = 2 * pi * i / len(XIAN)
            return (
                cx + sin(t) * v * r / ma,
                cy - cos(t) * v * r / ma,
            )

        for v in (0.25, 0.5, 0.75, 1):
            ps = [point(i, v) for i in range(len(a))]
            self.line(
                ps + [ps[0]],
                HUI if v == 1 else XIANSE,
                1,
                dash=(4, 4),
            )
        for i, k in enumerate(XIAN):
            self.line([(cx, cy), point(i, ma)])
            x, y = point(i, ma * (1 + 32 / max(1, r)))
            self.txt(
                x,
                y,
                f"{XIANG[k][0]}\n{a[i]:.0%} / {b[i]:.0%}",
                MO,
                10,
                justify="center",
            )
        for i, vs in enumerate([a, b]):
            ps = [point(j, v) for j, v in enumerate(vs)]
            self.path(ps + [ps[0]], i)

    def cdf(self):
        self.legend(["吸合", "释放"])
        a, b = kuoda(
            self.g.values("he") + self.g.values("fen")
        )
        self.xy(a, b, 0, 105)
        self.axes(
            "动作时间 / Time (ms)",
            "累计占比 / %",
            dengfen(a, b, 6),
            range(0, 101, 20),
        )
        for j, k in enumerate(JI):
            vs = sorted(self.g.values(k))
            y = self.bot
            pts = [(self.l, y)]
            for i, v in enumerate(vs):
                x = self.fx(v)
                pts.append((x, y))
                y = self.fy(100 * (i + 1) / len(vs))
                pts.append((x, y))
            pts.append((self.r, y))
            self.line(pts, SE[j], 2)
            m = self.g.tj[k]["mid"]
            self.txt(
                self.fx(m),
                self.fy(50) - 22,
                f"P50  {m:g}",
                SE[j],
            )

    def wave(self):
        x = self.x
        a, b = x.t[0], x.t[-1]
        m = self.app.zoom
        if m:
            start = x.on if m == 1 else x.off
            end = x.off if m == 1 else len(x.t) - 1
            a = min(
                x.t[start - 1], max(a, x.t[start] - 3)
            )
            b = x.t[end]
        if self.edge:
            pad = max(x.dt * 4, self.edge.span / 2)
            a = max(a, self.edge.first - pad)
            b = min(b, self.edge.last + pad)
        self.top = 54
        self.bot = self.h - 50
        self.xy(a, b, 0, 1)
        self.txt(
            20,
            22,
            "线圈与触点   /   Coil & contacts",
            MO,
            12,
            "w",
            True,
        )
        self.legend(["处理电流", "原始电流"])
        idx = self.indices = range(
            bisect_left(x.t, a), bisect_right(x.t, b)
        )
        self.bounds = a, b
        if self.edge and self.edge.span:
            self.box(
                self.fx(self.edge.first),
                self.top,
                self.fx(self.edge.last),
                self.bot,
                BEI,
            )
        for v in dengfen(a, b, 8 if self.w > 820 else 5):
            z = self.fx(v)
            self.line([(z, self.top), (z, self.bot)])
            self.txt(z, self.bot + 16, f"{v:.9g}")
        self.txt(
            self.w / 2,
            self.h - 12,
            "采样时间 / ms    ·    单击固定    ← → 逐点    Esc 还原",
            sz=9,
        )
        low = min(0, min(x.amp))
        high = max(0.001, max(x.amp))

        def pos(v):
            return self.fy(
                0.55 + 0.43 * (v - low) / (high - low)
            )

        for v in dengfen(low, high, 3):
            y = pos(v)
            self.line([(self.l, y), (self.r, y)])
            self.txt(
                self.l - 10, y, f"{v:.2f} A", anchor="e"
            )
        for k in (x.on, x.off):
            if a <= x.t[k] <= b:
                z = self.fx(x.t[k])
                self.line(
                    [(z, self.top), (z, self.bot)],
                    SE[2],
                    1,
                    dash=(4, 3),
                )
        for j, seq in enumerate((x.amp, x.filtered)):
            pts = [
                (self.fx(x.t[k]), pos(seq[k]))
                for k in idx
            ]
            self.line(pts, SE[1 - j], 1 + j)
        for j, seq in enumerate((x.cmd, *x.s)):
            y = self.fy(0.39 - j * 0.12)
            self.txt(
                self.l - 10,
                y,
                ("指令", "A 极", "B 极", "C 极")[j],
                anchor="e",
            )
            self.line([(self.l, y), (self.r, y)])
            pts = []
            last = y
            for k in idx:
                z = self.fx(x.t[k])
                if pts:
                    pts.append((z, last))
                last = (
                    y
                    - seq[k]
                    * (self.bot - self.top)
                    * 0.076
                )
                pts.append((z, last))
            self.line(pts, SE[j], 2)

        if self.pin is not None:
            self.cursor(self.pin)

    def inspect_edge(self, edge):
        self.edge = edge
        self.pin = bisect_left(self.x.t, edge.first)
        self.focus_set()
        self.draw()

    def nearest(self, px):
        if (
            not hasattr(self, "indices")
            or not self.l <= px <= self.r
        ):
            return None
        a, b = self.bounds
        v = a + (b - a) * (px - self.l) / (
            self.r - self.l
        )
        i, j = self.indices.start, self.indices.stop
        t = self.x.t
        k = bisect_left(t, v, i, j)
        if k > i and (k == j or v - t[k - 1] <= t[k] - v):
            k -= 1
        return k if k < j else None

    def move(self, e):
        if self.pin is None:
            i = self.nearest(e.x)
            if i is None:
                self.leave(e)
            else:
                self.cursor(i)

    def leave(self, e):
        if self.pin is None:
            self.delete("cursor")
            self.app.msg.set(self.hint)

    def lock(self, e):
        i = self.nearest(e.x)
        if i is not None:
            self.focus_set()
            self.pin = i
            self.cursor(i)

    def step(self, delta):
        if (
            self.pin is not None
            and self.pin + delta in self.indices
        ):
            self.pin += delta
            self.cursor(self.pin)
        return "break"

    def reset(self, e):
        self.pin = self.edge = None
        self.app.msg.set(self.hint)
        self.draw()

    def cursor(self, i):
        self.delete("cursor")
        x = self.x
        z = self.fx(x.t[i])
        self.line(
            [(z, self.top), (z, self.bot)],
            MO,
            2 if self.pin is not None else 1,
            tags="cursor",
        )
        state = "".join(str(a[i]) for a in x.s)
        label = f"{x.t[i]:.12g} ms    指令 {x.cmd[i]}    ABC {state}"
        if self.pin is not None and self.w > 840:
            self.txt(
                self.w / 2,
                26,
                "锁定    " + label,
                QING,
                10,
                bold=True,
                tags="cursor",
            )
        self.app.msg.set(
            f"{label}    原始 {x.amp[i]:.4f} A"
            f"    处理 {x.filtered[i]:.4f} A"
        )
