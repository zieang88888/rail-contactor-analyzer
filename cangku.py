import sqlite3
import csv
import re
import json
import os
from tempfile import NamedTemporaryFile
from datetime import datetime
from pathlib import Path
from contextlib import closing
from io import StringIO
from html import escape
from dongzuo import *

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DEMO = DATA / "示例波形.csv"
OUT = ROOT / "exports"


def shijian():
    return datetime.now().isoformat(
        sep=" ", timespec="seconds"
    )


def jilu(msg):
    with (DATA / "运行记录.log").open(
        "a", encoding="utf8"
    ) as f:
        f.write(f"[{shijian()}]  {msg}\n")


def bianhao(s):
    if not re.fullmatch(
        r"[A-Za-z0-9\u4e00-\u9fff][A-Za-z0-9_.\u4e00-\u9fff-]{0,19}",
        s,
    ):
        raise ValueError(
            "编号限 1 至 20 位汉字、字母、数字或 ._-，首位不能用符号"
        )
    return s


def shuzhi(s, lo, hi):
    try:
        if "_" in s:
            raise ValueError
        x = float(s)
    except ValueError as e:
        raise ValueError("需要合法的十进制数值") from e
    if not isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"数值应在 {lo} 至 {hi} 之间")
    return x


def erjin(s):
    if s not in ("0", "1"):
        raise ValueError("指令和触点只接受 0 或 1")
    return int(s)


def hang(row):
    if len(row) != len(LIE):
        raise ValueError("字段数应为 9")
    b, u, n, t, c, a, *s = [v.strip() for v in row]
    if not re.fullmatch(r"0*[1-9][0-9]{0,5}", n):
        raise ValueError("循环号应为 1 至 999999 的整数")
    key = bianhao(b), bianhao(u), int(n.lstrip("0"))
    dian = (
        shuzhi(t, -1e6, 1e6),
        erjin(c),
        shuzhi(a, -1e5, 1e5),
        *map(erjin, s),
    )
    return key, dian


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f, strict=True)
        try:
            if tuple(next(r, [])) != LIE:
                raise ValueError("表头应为 " + ",".join(LIE))
            for row in r:
                if row:
                    try:
                        yield hang(row)
                    except ValueError as e:
                        raise ValueError(
                            f"第 {r.line_num} 行 · {e}"
                        ) from e
        except UnicodeDecodeError as e:
            raise ValueError("请将 CSV 另存为 UTF-8 编码") from e
        except csv.Error as e:
            raise ValueError(
                f"第 {r.line_num} 行附近的 CSV 格式错误，请核对引号及字段长度"
            ) from e


def duqu(path, p):
    if path.stat().st_size > 40 * 1024**2:
        raise ValueError("单个文件请控制在 40 MB 内")
    z = defaultdict(list)
    for key, d in csv_rows(path):
        z[key].append(d)
    if not z:
        raise ValueError("没有采样记录")
    result = []
    for key in sorted(z):
        try:
            result.append(Xunhuan(key, z[key], p))
        except ValueError as e:
            raise ValueError(f"{key} · {e}") from e
    return result


def bianma(points):
    return "\n".join(
        ",".join(map(str, x)) for x in points
    )


def jiema(s):
    out = []
    for line in s.splitlines():
        t, c, a, x, y, z = line.split(",")
        out.append(
            (
                float(t),
                int(c),
                float(a),
                int(x),
                int(y),
                int(z),
            )
        )
    return out


class Ku:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.sql("""create table if not exists wave(
           src text, batch text, unit text, num integer, data text,
           primary key(src,batch,unit,num))""")
        self.sql("""create table if not exists cfg(
           src text primary key, value text)""")
        self.sql("""create table if not exists notes(
           src text, batch text, unit text, num integer,
           stamp text, body text, rule text,
           primary key(src,batch,unit,num))""")
        self.sql("""create table if not exists history(
           id integer primary key,src text, stamp text,
           event text, info text)""")
        self.db.commit()
        if not self.sql(
            "select 1 from wave where src=? limit 1",
            ("仿真",),
        ):
            self.add("仿真", duqu(DEMO, moren()))

    def sql(self, s, args=(), many=False):
        with closing(self.db.cursor()) as cur:
            if many:
                cur.executemany(s, args)
            else:
                cur.execute(s, args)
            return cur.fetchall()

    def event(self, src, title, info):
        self.sql(
            "insert into history(src,stamp,event,info) values(?,?,?,?)",
            (src, shijian(), title, info),
        )

    def history(self, src):
        return self.sql(
            """select stamp,event,info from history
            where src=? order by id desc limit 80""",
            (src,),
        )

    def add(self, src, items):
        values = []
        seen = set()
        for x in items:
            if x.key in seen:
                raise ValueError(f"文件内循环重复 {x.key}")
            seen.add(x.key)
            values.append((src, *x.key, bianma(x.points)))
        if not values:
            raise ValueError("没有可写入的循环")
        try:
            with self.db:
                self.sql(
                    "insert into wave values(?,?,?,?,?)",
                    values,
                    True,
                )
                self.event(
                    src,
                    "写入波形",
                    f"{len(values)} 次循环",
                )
        except sqlite3.IntegrityError as e:
            existing = self.sql(
                "select batch,unit,num from wave where src=?",
                (src,),
            )
            conflicts = seen.intersection(map(tuple, existing))
            if not conflicts:
                raise
            raise ValueError(
                f"{len(conflicts)} 次重复，整批未写入。首项 "
                + " / ".join(map(str, min(conflicts)))
            ) from e

    def remove(self, src, key):
        if src != "导入":
            raise ValueError("仿真数据只读")
        with self.db:
            for table in ("wave", "notes"):
                self.sql(
                    f"""delete from {table} where
                    src=? and batch=? and unit=? and num=?""",
                    (src, *key),
                )
            self.event(src, "移除循环", str(key))

    def load(self, src, p):
        rows = self.sql(
            """select * from wave where src=?
            order by batch,unit,num""",
            (src,),
        )
        result = []
        for r in rows:
            key = r["batch"], r["unit"], r["num"]
            result.append(
                Xunhuan(key, jiema(r["data"]), p)
            )
        return result

    def save(self, src, p):
        p = canshu(p)
        with self.db:
            self.sql(
                "insert or replace into cfg values(?,?)",
                (src, json.dumps(p)),
            )
            self.event(src, "保存参数", self.rule(p))

    def params(self, src):
        r = self.sql(
            "select value from cfg where src=?", (src,)
        )
        if r:
            return canshu(json.loads(r[0][0]))
        return moren()

    def rule(self, p):
        return "  ".join(
            f"{k}={v}" for k, v in p.items()
        )

    def note(self, src, key, body, p):
        if not body.strip() or len(body) > 500:
            raise ValueError("复核意见需填写 1 至 500 字")
        with self.db:
            self.sql(
                """insert or replace into notes
                select src,batch,unit,num,?,?,? from wave
                where src=? and batch=? and unit=? and num=?""",
                (
                    shijian(),
                    body.strip(),
                    json.dumps(canshu(p)),
                    src,
                    *key,
                ),
            )
            if not self.sql("select changes()")[0][0]:
                raise ValueError("循环不存在，无法保存意见，请刷新数据")
            self.event(src, "记录复核", str(key))

    def notes(self, src):
        rows = self.sql(
            "select * from notes where src=?", (src,)
        )
        return {
            (r["batch"], r["unit"], r["num"]): r
            for r in rows
        }


def beizhu(r, p):
    if not r:
        return "未记录"
    if json.loads(r["rule"]) != p:
        return "参数已变"
    return "已记录"


def csv_text(rows):
    s = StringIO(newline="")
    writer = csv.writer(s)
    for row in rows:
        clean = []
        for x in row:
            if isinstance(
                x, str
            ) and x.lstrip().startswith(
                ("=", "+", "-", "@")
            ):
                x = "'" + x
            clean.append(x)
        writer.writerow(clean)
    return s.getvalue()


def yuanshi(items):
    yield LIE
    for x in items:
        for d in x.points:
            yield (*x.key, *d)


def mingxi(src, items, p, notes):
    items = list(items)
    groups = fenzu(items, p)
    names = [f"{a}({b})" for a, b in XIANG.values()]
    yield [
        "来源",
        "批次",
        "接触器",
        "循环",
        "单次判定",
        *names,
        "原因",
        "意见状态",
        "复核意见",
        "复核时间",
        "参数",
        "组内判定",
        "组内原因",
        "复核时参数",
    ]
    for x in items:
        r = notes.get(x.key)
        group = groups[x.key[:2]]
        vals = [x.val.get(k) for k in XIANG]
        yield [
            src,
            *x.key,
            x.status,
            *vals,
            " / ".join(x.reasons(p)),
            beizhu(r, p),
            r["body"] if r else "",
            r["stamp"] if r else "",
            json.dumps(p),
            group.status,
            " / ".join(group.problems),
            r["rule"] if r else "",
        ]


def biao(head, rows, ids=None, links=None):
    lines = ["<div class='scroll'><table><thead><tr>"]
    for name in head:
        lines.append("<th>" + escape(name) + "</th>")
    lines.append("</tr></thead><tbody>")
    warnings = ("需复核", "超限", "待补测", "样本不足")
    for i, row in enumerate(rows):
        tag = f" id='{ids[i]}'" if ids else ""
        lines.append(f"<tr{tag}>")
        for j, value in enumerate(row):
            txt = escape(str(value))
            if links and j in links:
                ref = links[j][i]
                txt = f"<a href='#{ref}'>{txt}</a>"
            if value in warnings:
                txt = f"<strong>{txt}</strong>"
            lines.append(f"<td>{txt}</td>")
        lines.append("</tr>")
    lines.append("</tbody></table></div>")
    return "".join(lines)


def dingwei(x):
    details = []
    for phase, arr, keys in (
        ("吸合", x.he, ("he", "cha", "tan")),
        ("释放", x.fen, ("fen", "san", "tui")),
    ):
        if not set(keys).intersection(x.warn):
            continue
        delays = " / ".join(xianshi(a.delay, 3) for a in arr)
        details.append(f"{phase} A / B / C 极延迟 {delays} ms")
        if keys[2] in x.warn:
            for pole, a in zip(JIYI, arr):
                if a.span == x.val[keys[2]]:
                    details.append(
                        f"{pole} 极首末变位 {a.first:.3f} 至 "
                        f"{a.last:.3f} ms，反跳 {a.count} 次，"
                        f"累计回退 {a.back:.3f} ms"
                    )
    return "。".join(details)


def baogao(src, items, p, notes):
    items = list(items)
    z = fenzu(items, p)
    complete = sum(g.n for g in z.values())
    over = sum(g.over for g in z.values())
    ok = sum(g.status == "一致" for g in z.values())
    lines = [
        "<!doctype html><html lang='zh-CN'><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>{MING} {BAN}</title>",
        """<style>body{font:15px/1.65 'Microsoft YaHei',sans-serif;
        max-width:1100px;margin:32px auto;padding:0 4%;color:#203834;
        overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
        header{background:#113b37;color:white;padding:20px 3%}
        h1{margin:6px 0;font-size:clamp(20px,4vw,30px)}
        h2{color:#14635b;padding-top:12px;border-top:2px solid}
        nav{display:flex;gap:24px;flex-wrap:wrap;margin:1em 0}
        a{color:#00675e;font-weight:bold;text-underline-offset:3px}
        .scroll{overflow:auto}table{border-collapse:collapse;
        width:100%;min-width:630px;text-align:center}
        td,th{padding:7px 5px;border-bottom:1px solid #bbcecb}
        th{background:#e1f0ed}tr{break-inside:avoid}
        tbody tr:nth-child(even){background:#f6faf9}
        tr:target,h2:target{background:#fff1bc!important}
        strong{color:#9c4217}aside{border-left:3px solid #168275;
        padding:6px 16px;margin:12px 0;background:#f6faf9}
        aside p{margin:.3em 0}section{display:grid;grid-template-columns:
        repeat(auto-fit,minmax(145px,1fr));background:#e1f0ed}
        section p{margin:12px 0;padding-left:18px}
        section b{display:block;font-size:26px;color:#14635b}
        @media print{body{margin:0;padding:0;font-size:9pt}
        header{color:#203834;padding:0}nav,.back{display:none}
        table{min-width:0}td,th{padding:3px}.scroll{overflow:visible}
        a{color:inherit;text-decoration:none}aside{break-inside:avoid}
        section{grid-template-columns:repeat(4,1fr)}
        h2,h3{break-after:avoid}}</style>""",
        f"<body id='top'><header>{MING}　{BAN}",
        "<h1>动作特性与一致性评估报告</h1>",
        f"{escape(src)}数据　{len(z)} 组　{len(items)} 次循环　{shijian()}</header>",
        f"<section><p>一致组数<b>{ok} / {len(z)}</b></p>",
        f"<p>完整循环<b>{complete}</b></p>",
        f"<p>其中超限<b>{over}</b></p>",
        f"<p>待补测<b>{len(items)-complete}</b></p></section>",
        "<p>仅用于离线分析。仿真波形与初始限值用于演示，不作为设备验收依据。</p>",
        "<nav><a href='#overview'>分组总览</a>",
        "<a href='#peaks'>单项极值追溯</a>",
        "<a href='#rules'>判定条件</a></nav>",
        zhaiyao(z, p),
        "<h2 id='rules'>判定条件</h2>",
        "<p>按批次与编号分组。动作时间取三极首次响应延迟最大值，"
        "弹跳取首末变位跨度最大值。同步差取首次响应极差。"
        "待补测循环不计入统计。超限循环参与统计。</p>",
        "<p>重复次数达到下限、两项动作时间样本变异系数均在限值内、"
        "无待补测或单次超限时，组内判为一致。"
        "以未舍入值判定。</p>",
        biao(
            ["参数", "数值", "单位"],
            [
                (a, p[k], u)
                for k, (a, u, *_) in SHE.items()
            ],
        ),
    ]
    for idx, ((b, u), g) in enumerate(z.items()):
        lines.append(
            f"<h2 id='g{idx}'>{escape(b)} / {escape(u)}　{g.status}</h2>"
        )
        lines.append(
            f"<p>可用 {g.n} 次　补测 {g.bad} 次　超限 {g.over} 次</p>"
        )
        lines.append(
            "<p>" + escape("，".join(g.problems)) + "</p>"
        )
        if g.n:
            rows = []
            for k, d in g.tj.items():
                label, unit = XIANG[k]
                fields = (
                    "mu",
                    "mid",
                    "sd",
                    "cv",
                    "lo",
                    "hi",
                    "p95",
                )
                rows.append(
                    [
                        label,
                        unit,
                        *[
                            xianshi(d[t], 3)
                            for t in fields
                        ],
                    ]
                )
            lines.append(
                biao(
                    [
                        "指标",
                        "单位",
                        "均值",
                        "中位数",
                        "样本标准差",
                        "CV %",
                        "最低",
                        "最高",
                        "P95",
                    ],
                    rows,
                )
            )
        lines.append("<h3>逐次结果</h3>")
        rows = []
        ids = []
        for x in g.all:
            a = [xianshi(x.val.get(k), 3) for k in XIAN]
            rows.append([x.no, x.status, *a])
            ids.append(f"g{idx}-c{x.no}")
        lines.append(
            biao(
                [
                    "循环",
                    "状态",
                    *[" ".join(XIANG[k]) for k in XIAN],
                ],
                rows, ids,
            )
        )
        for x in g.all:
            r = notes.get(x.key)
            facts = "，".join(x.reasons(p))
            if facts or r:
                lines.append(
                    f"<aside><b>第 {x.no} 次</b>　{escape(facts or x.status)}"
                )
                detail = dingwei(x)
                if detail:
                    lines.append(f"<p>{escape(detail)}</p>")
            if r:
                txt = escape(r["body"]).replace(
                    "\n", "<br>"
                )
                lines.append(
                    f'<p>{escape(r["stamp"])}　{beizhu(r,p)}　{txt}</p>'
                )
                old = json.loads(r["rule"])
                diff = [
                    f"{name} {old.get(k, '—')} → {p[k]} {unit}"
                    for k, (name, unit, *_) in SHE.items()
                    if old.get(k) != p[k]
                ]
                if diff:
                    changes = escape("，".join(diff))
                    lines.append(f"<p>复核时 → 当前　{changes}</p>")
            if facts or r:
                lines.append("</aside>")
        lines.append("<a class='back' href='#overview'>返回分组总览</a>")
    return "\n".join(lines + ["</body></html>"])


def xiechu(path, content):
    if path.is_reserved():
        raise ValueError("名称为系统保留字，请更改名称")
    temp = NamedTemporaryFile(
        dir=path.parent, suffix=".part", delete=False,
        mode="w", encoding="utf-8-sig", newline="",
    )
    part = Path(temp.name)
    try:
        with temp:
            temp.write(content)
        if os.name == "nt":
            part.rename(path)
        else:
            os.link(part, path)
    except FileExistsError as e:
        raise ValueError("文件已存在") from e
    finally:
        part.unlink(missing_ok=True)


def bianwei(src, items, p):
    yield [
        "来源",
        "批次",
        "接触器",
        "循环",
        "单次判定",
        "阶段",
        "极",
        "指令时刻 ms",
        "变位序号",
        "变位时刻 ms",
        "新状态",
        "相对指令 ms",
        "持续至下一变位或末点 ms",
        "阶段末次变位",
        "稳定时长要求 ms",
        "补测原因",
    ]
    for x in items:
        for first, stop, name in (
            (x.on, x.off, "吸合"),
            (x.off, len(x.t), "释放"),
        ):
            for pole, s in zip(JIYI, x.s):
                base = [
                    src,
                    *x.key,
                    x.status,
                    name,
                    pole,
                    x.t[first],
                ]
                why = " / ".join(x.errors)
                edges = []
                for i in range(first, stop):
                    if s[i] != s[i - 1]:
                        edges.append(i)
                if not edges:
                    yield [
                        *base,
                        0,
                        "",
                        s[stop - 1],
                        "",
                        "",
                        "无变位",
                        p["wen"],
                        why,
                    ]
                    continue
                for j, i in enumerate(edges):
                    last = j == len(edges) - 1
                    end = (
                        stop - 1 if last else edges[j + 1]
                    )
                    delay = x.t[i] - x.t[first]
                    duration = x.t[end] - x.t[i]
                    yield [
                        *base,
                        j + 1,
                        x.t[i],
                        s[i],
                        delay,
                        duration,
                        "是" if last else "否",
                        p["wen"],
                        why,
                    ]


def zhaiyao(groups, p):
    head = [
        "批次",
        "编号",
        "总次数",
        "完整",
        "超限",
        "补测",
        "吸合 CV %",
        "释放 CV %",
        "组内结论",
    ]
    rows = []
    for (b, u), g in groups.items():
        cv = []
        for k in JI:
            if g.n:
                cv.append(xianshi(g.tj[k]["cv"], 3))
            else:
                cv.append("—")
        rows.append(
            [
                b,
                u,
                len(g.all),
                g.n,
                g.over,
                g.bad,
                *cv,
                g.status,
            ]
        )
    refs = {k: f"g{i}" for i, k in enumerate(groups)}
    parts = [
        "<h2 id='overview'>分组总览</h2>",
        biao(head, rows, links={1: list(refs.values())}),
        "<h2 id='peaks'>单项极值追溯</h2>",
    ]
    all_ok = []
    for g in groups.values():
        all_ok.extend(g.good)
    if not all_ok:
        parts.append(
            "<p>缺少完整动作记录，请核对变位明细中的各极末态。</p>"
        )
        return "".join(parts)
    rows = []
    targets = []
    for k in XIAN:
        top = max(all_ok, key=lambda x: x.val[k])
        targets.append(f"{refs[top.key[:2]]}-c{top.no}")
        peak = top.val[k]
        count = sum(k in x.warn for x in all_ok)
        label, unit = XIANG[k]
        rows.append(
            [
                label,
                unit,
                xianshi(p[k], 3),
                xianshi(peak, 3),
                top.batch,
                top.unit,
                top.no,
                count,
                xianshi(count * 100 / len(all_ok)),
            ]
        )
    parts.append(
        "<p>同值取清单中首条。超限比例以全部完整循环为分母，同一循环可涉及多项。</p>"
    )
    parts.append(
        biao(
            [
                "指标",
                "单位",
                "上限",
                "最大值",
                "批次",
                "编号",
                "循环",
                "超限次数",
                "占比 %",
            ],
            rows, links={6: targets},
        )
    )
    return "".join(parts)
