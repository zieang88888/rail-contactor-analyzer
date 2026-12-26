from math import sqrt, isfinite, fsum
from statistics import median
from collections import defaultdict
from bisect import bisect_left

MING = "轨道车辆接触器动作特性分析与一致性评估软件"
BAN = "V1.0"
LIE = (
    "batch",
    "unit",
    "cycle",
    "ms",
    "cmd",
    "amp",
    "A",
    "B",
    "C",
)
XIANG = {
    "he": ("吸合时间", "ms"),
    "fen": ("释放时间", "ms"),
    "tan": ("吸合弹跳", "ms"),
    "tui": ("释放弹跳", "ms"),
    "cha": ("吸合同步差", "ms"),
    "san": ("释放同步差", "ms"),
    "feng": ("电流峰值", "A"),
    "bao": ("保持电流", "A"),
    "ji": ("通电积分", "A·ms"),
}
SHE = {
    "wen": ("末段稳定时长", "ms", 3.0, 0.01, 1000),
    "chuang": ("电流中值窗", "点", 3, 1, 15),
    "he": ("吸合时间上限", "ms", 42, 0.1, 10000),
    "fen": ("释放时间上限", "ms", 26, 0.1, 10000),
    "tan": ("吸合弹跳上限", "ms", 3, 0.01, 500),
    "tui": ("释放弹跳上限", "ms", 2, 0.01, 500),
    "cha": ("吸合同步差上限", "ms", 2, 0.01, 500),
    "san": ("释放同步差上限", "ms", 2, 0.01, 500),
    "feng": ("电流峰值上限", "A", 3.5, 0.01, 5000),
    "cv": ("动作时间变异上限", "%", 6, 0.01, 200),
    "n": ("最少重复次数", "次", 5, 2, 1000),
}
XIAN = tuple(SHE)[2:-2]
JI = ("he", "fen")
JIYI = ("A", "B", "C")


def moren():
    return {k: v[2] for k, v in SHE.items()}


def canshu(z):
    out = {}
    for key, (name, u, _, lo, hi) in SHE.items():
        try:
            v = float(z[key])
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(name + "需要数值") from e
        if not lo <= v <= hi:
            raise ValueError(
                f"{name}需在 {lo} 至 {hi} {u} 之间"
            )
        if key in ("n", "chuang"):
            if not v.is_integer():
                raise ValueError(name + "应为整数")
            v = int(v)
        if key == "chuang" and not v % 2:
            raise ValueError("请选择奇数个采样点")
        out[key] = v
    return out


def xianshi(v, p=2):
    if v is None:
        return "—"
    return f"{v:.{p}f}"


def chaoxian(v, limit, unit=""):
    for places in range(4, 18):
        a = format(v, f".{places}g")
        b = format(limit, f".{places}g")
        if a != b:
            return f"{a}{unit} > {b}{unit}"
    return f"{v}{unit} > {limit}{unit}"


def fenwei(seq, p):
    if not seq or not 0 <= p <= 1:
        raise ValueError("分位数输入超出范围")
    a = sorted(seq)
    w = (len(a) - 1) * p
    k = int(w)
    if k == len(a) - 1:
        return a[k]
    return a[k] + (w - k) * (a[k + 1] - a[k])


def tongji(a):
    n = len(a)
    if not n:
        raise ValueError("统计范围内没有记录")
    mu = fsum(a) / n
    sd = cv = None
    if n > 1:
        sd = sqrt(
            fsum((x - mu) ** 2 for x in a) / (n - 1)
        )
        if mu > 0:
            cv = sd * 100 / mu
    return dict(
        n=n,
        mu=mu,
        sd=sd,
        cv=cv,
        lo=min(a),
        hi=max(a),
        span=max(a) - min(a),
        mid=median(a),
        q1=fenwei(a, 0.25),
        q3=fenwei(a, 0.75),
        p95=fenwei(a, 0.95),
    )


def guolv(a, k):
    if k == 1:
        return list(a)
    r = k // 2
    out = []
    for i, v in enumerate(a):
        start = max(0, i - r)
        end = min(len(a), i + r + 1)
        out.append(median(a[start:end]))
    return out


def jifen(t, a, i, j):
    return fsum(
        (t[k + 1] - t[k]) * (a[k] + a[k + 1]) / 2
        for k in range(i, j)
    )


def shixu(t):
    if len(t) < 6:
        raise ValueError("每次循环至少需要六个采样点")
    if not all(map(isfinite, t)):
        raise ValueError("采样时刻含非有限值")
    d = [y - x for x, y in zip(t, t[1:])]
    dt = median(d)
    for i, step in enumerate(d, 2):
        if step <= 0:
            raise ValueError(f"第 {i} 点时间未严格递增")
        if abs(step - dt) > 0.5 * dt + 1e-9:
            raise ValueError(
                f"第 {i} 点采样间隔异常，间隔 {step:g} ms，"
                f"中位数 {dt:g} ms，请检查丢点或时间单位"
            )
    return dt


def zhiling(a):
    if not a or any(v not in (0, 1) for v in a):
        raise ValueError("指令应为二进制序列")
    change = []
    for i in range(1, len(a)):
        if a[i] != a[i - 1]:
            change.append(i)
    if a[0] or len(change) != 2:
        raise ValueError("指令需包含一次完整的 0 → 1 → 0")
    return tuple(change)


class Bian:
    def __init__(self, t, s, i, j, goal, wen):
        self.goal = goal
        self.t0 = t[i]
        self.edges = []
        for k in range(i, j):
            if s[k] != s[k - 1]:
                self.edges.append((t[k], s[k]))
        if (
            s[i - 1] == goal
            or not self.edges
            or s[j - 1] != goal
        ):
            raise ValueError("触点未到达预期状态")
        self.first = self.edges[0][0]
        self.last = self.edges[-1][0]
        self.hold = t[j - 1] - self.last
        if self.hold + 1e-9 < wen:
            raise ValueError(
                "末段过短，请加长记录或检查稳定时长"
            )
        self.delay = self.first - self.t0
        self.final = self.last - self.t0
        self.span = self.last - self.first
        self.count = len(self.edges) // 2
        self.back = 0
        for k in range(1, len(self.edges), 2):
            self.back += (
                self.edges[k + 1][0] - self.edges[k][0]
            )

    def row(self):
        return [
            self.first,
            self.last,
            self.delay,
            self.span,
            self.count,
            self.back,
            self.hold,
        ]


class Xunhuan:
    def __init__(self, key, points, params, raw=False):
        self.key = key
        self.batch, self.unit, self.no = key
        self.points = points
        self.t, self.cmd, self.amp, *self.s = map(
            list, zip(*points)
        )
        self.dt = shixu(self.t)
        self.on, self.off = zhiling(self.cmd)
        if len(self.s) != 3 or any(
            v not in (0, 1) for seq in self.s for v in seq
        ):
            raise ValueError("三极触点应为二进制序列")
        if not all(map(isfinite, self.amp)):
            raise ValueError("线圈电流含非有限值")
        self.he = []
        self.fen = []
        self.errors = []
        self.warn = []
        self.val = {}
        self.check(params, raw)

    def check(self, p, raw):
        i, j = self.on, self.off
        for name, s in zip(JIYI, self.s):
            if any(s[:i]):
                self.errors.append(
                    name + " 极通电前非断开"
                )
                continue
            for arr, a, b, goal, title in (
                (self.he, i, j, 1, "吸合"),
                (self.fen, j, len(s), 0, "释放"),
            ):
                try:
                    edge = Bian(
                        self.t, s, a, b, goal, p["wen"]
                    )
                    arr.append(edge)
                except ValueError as e:
                    self.errors.append(
                        name
                        + " 极"
                        + title
                        + " · "
                        + str(e)
                    )
        self.filtered = guolv(
            self.amp, 1 if raw else p["chuang"]
        )
        if self.errors:
            return
        a = self.filtered
        self.val["feng"] = max(a[i:j])
        self.val["ji"] = jifen(self.t, a, i, j)
        start = max(x.last for x in self.he)
        last = self.t[j]
        k = min(
            j - 1,
            bisect_left(
                self.t, start + 0.6 * (last - start) - 1e-9,
                i, j
            ),
        )
        self.val["bao"] = fsum(a[k:j]) / (j - k)
        for arr, key, tan, cha in (
            (self.he, "he", "tan", "cha"),
            (self.fen, "fen", "tui", "san"),
        ):
            delays = [x.delay for x in arr]
            self.val[key] = max(delays)
            self.val[cha] = max(delays) - min(delays)
            self.val[tan] = max(x.span for x in arr)
        for key in XIAN:
            if self.val[key] > p[key] + 1e-9:
                self.warn.append(key)

    @property
    def status(self):
        if self.errors:
            return "待补测"
        if self.warn:
            return "超限"
        return "范围内"

    def reasons(self, p):
        out = list(self.errors)
        for k in self.warn:
            label, u = XIANG[k]
            out.append(
                f"{label} {chaoxian(self.val[k], p[k])} {u}"
            )
        return out

    def segment(self, left, right):
        i = bisect_left(self.t, left)
        j = bisect_left(self.t, right)
        return range(
            max(0, i - 1), min(len(self.t), j + 1)
        )

    def dianliu(self):
        i, j = self.on, self.off
        peak = max(self.amp[i:j])
        clean = max(self.filtered[i:j])
        return [
            ("原始峰值", xianshi(peak, 3) + " A"),
            ("处理峰值", xianshi(clean, 3) + " A"),
            ("峰值变化", xianshi(clean - peak, 3) + " A"),
            (
                "处理峰时刻",
                xianshi(
                    self.t[
                        self.filtered.index(clean, i, j)
                    ]
                )
                + " ms",
            ),
            (
                "指令宽度",
                xianshi(self.t[j] - self.t[i]) + " ms",
            ),
            (
                "采样步长中位数",
                xianshi(self.dt, 4) + " ms",
            ),
        ]


class Zu:
    def __init__(self, records, p):
        self.all = records
        self.good = [x for x in records if not x.errors]
        self.n = len(self.good)
        self.bad = len(records) - self.n
        self.over = sum(bool(x.warn) for x in self.good)
        self.tj = {}
        self.problems = []
        if self.n:
            for k in XIANG:
                self.tj[k] = tongji(self.values(k))
        if self.n < p["n"]:
            self.problems.append(
                f"可用 {self.n} 次，至少需要 {p['n']} 次"
            )
        else:
            for k in JI:
                v = self.tj[k]["cv"]
                if v is None:
                    self.problems.append(
                        XIANG[k][0]
                        + "均值为零，变异系数无定义"
                    )
                elif v > p["cv"] + 1e-9:
                    self.problems.append(
                        f"{XIANG[k][0]} CV "
                        + chaoxian(v, p["cv"], "%")
                    )
        if self.bad:
            self.problems.append(
                f"{self.bad} 次触点状态需补测"
            )
        if self.over:
            self.problems.append(
                f"{self.over} 次单次指标超限"
            )
        if self.n < p["n"]:
            self.status = "样本不足"
        elif self.problems:
            self.status = "需复核"
        else:
            self.status = "一致"

    def values(self, k):
        return [x.val[k] for x in self.good]

    def piancha(self, x, k):
        if x.errors:
            return None
        return x.val[k] - self.tj[k]["mid"]

    def paiming(self, k):
        return sorted(
            self.good,
            key=lambda x: abs(self.piancha(x, k)),
            reverse=True,
        )

    def bijiao(self, base):
        if not self.n or not base.n:
            return []
        out = []
        for k, (name, u) in XIANG.items():
            a = self.tj[k]["mu"]
            b = base.tj[k]["mu"]
            d = a - b
            pct = 100 * d / b if b else None
            out.append((name, u, a, b, d, pct))
        return out


def fenzu(records, p):
    z = defaultdict(list)
    for x in records:
        z[x.key[:2]].append(x)
    return {key: Zu(arr, p) for key, arr in z.items()}
