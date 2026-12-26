"""Run with python -B tests/test_engine.py. Only uses an in-memory DB."""
import csv
import json
import re
import sys
import unittest
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cangku import (
    DEMO, Ku, Xunhuan, baogao, bianwei, canshu, csv_text,
    duqu, fenzu, hang, mingxi, moren, shixu, tongji,
    xiechu, yuanshi, zhiling,
)


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = moren()
        cls.a = duqu(DEMO, cls.p)

    def test_reference(self):
        groups = fenzu(self.a, self.p)
        self.assertEqual((len(self.a), len(groups)), (116, 8))
        counts = [sum(getattr(g, k) for g in groups.values())
                  for k in ("n", "bad", "over")]
        self.assertEqual(counts, [110, 6, 23])
        self.assertEqual(groups["R01", "KM-04"].over, 0)
        self.assertEqual(groups["R01", "KM-04"].status, "需复核")
        self.assertEqual(groups["R02", "KM-08"].status, "样本不足")
        self.assertEqual(groups["R01", "KM-01"].status, "一致")
        x = self.a[82]
        self.assertEqual(x.he[2].row(), [46.5, 50.5, 36.5, 4, 4, 2, 49])
        self.assertEqual(x.warn, ["tan"])
        self.assertEqual(x.val["cha"], 1)
        self.assertAlmostEqual(x.val["ji"], 118.2455)
        self.assertAlmostEqual(x.val["bao"], 1.0293179487179487)
        rows = list(bianwei("仿真", [x], self.p))
        c = [r for r in rows if r[5:7] == ["吸合", "C"]]
        self.assertEqual(len(c), 9)
        self.assertEqual(sum(r[12] for r in c if r[10] == 0), 2)

    def test_boundaries(self):
        x = self.a[82]
        self.assertFalse(Xunhuan(x.key, x.points, self.p | {"tan": 4}).warn)
        p = self.p | {"tan": 3.99999}
        self.assertEqual(Xunhuan(x.key, x.points, p).reasons(p),
                         ["吸合弹跳 4 > 3.99999 ms"])
        for k in [dict(n=1), dict(chuang=2), dict(he="nan")]:
            with self.assertRaises(ValueError):
                canshu(self.p | k)
        self.assertIsNone(tongji([0, 0])["cv"])
        self.assertIsNone(tongji([1])["sd"])
        self.assertEqual(tongji([2, 3])["p95"], 2.95)
        with self.assertRaises(ValueError):
            zhiling([0, 2, 2, 0])
        for seq in ([0, 1, float("nan"), 3, 4, 5],
                    [0, 1, 1, 2, 3, 4], [0, 1, 2, 4, 5, 6]):
            with self.assertRaises(ValueError):
                shixu(seq)

    def test_hold_boundary(self):
        t = [i / 10 for i in range(10, 22)]
        points = []
        for i, ms in enumerate(t):
            state = int(1 <= i < 6)
            points.append((ms, state, i, state, state, state))
        p = self.p | {"wen": .1, "chuang": 1}
        x = Xunhuan(("b", "u", 1), points, p)
        self.assertEqual(x.val["bao"], 4.5)

    def test_csv_errors(self):
        for cell, val in [(2, "1_0"), (3, "1_1"), (4, "2"),
                          (5, "nan"), (6, "1.0"), (8, "-1")]:
            row = "b u 2 1 1 2.3 1 1 1".split()
            row[cell] = val
            with self.assertRaises(ValueError):
                hang(row)
        with TemporaryDirectory() as d:
            f = Path(d) / "samples.csv"
            f.write_bytes(b"\xffinvalid")
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                duqu(f, self.p)
            f.write_text('batch,unit,cycle,ms,cmd,amp,A,B,C\n"unfinished')
            with self.assertRaisesRegex(ValueError, "CSV"):
                duqu(f, self.p)

    def test_db_and_export(self):
        ku = Ku(":memory:")
        self.addCleanup(ku.db.close)
        ku.add("导入", self.a[:2])
        with self.assertRaisesRegex(ValueError, "R01 / KM-01 / 1"):
            ku.add("导入", [self.a[2], self.a[0]])
        self.assertEqual(len(ku.load("导入", self.p)), 2)
        key = self.a[0].key
        ku.note("导入", key, "=1+1 <tag>", self.p)
        notes = ku.notes("导入")
        changed = self.p | {"cv": 7}
        items = ku.load("导入", changed)
        rows = list(mingxi("导入", items, changed, notes))
        row = dict(zip(rows[0], rows[1]))
        self.assertEqual(row["组内判定"], "样本不足")
        self.assertEqual(row["意见状态"], "参数已变")
        self.assertEqual(json.loads(row["复核时参数"]), self.p)
        self.assertEqual(json.loads(row["参数"]), changed)
        self.assertIn("'=1+1", csv_text(rows))
        html = baogao("导入", items, changed, notes)
        self.assertIn("复核时 → 当前", html)
        self.assertIn("&lt;tag&gt;", html)
        ku.remove("导入", key)
        with self.assertRaises(ValueError):
            ku.note("导入", key, "orphan", self.p)
        self.assertFalse(ku.notes("导入"))
        self.assertEqual(ku.sql("pragma integrity_check")[0][0], "ok")

    def test_navigation(self):
        for items in [self.a, [self.a[96]], [self.a[82]]]:
            html = baogao("仿真", items, self.p, {})
            ids = re.findall(r" id='(.*?)'", html)
            links = re.findall(r" href='#(.*?)'", html)
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(set(links) <= set(ids))
        self.assertIn("反跳 4 次，累计回退 2.000 ms", html)

    def test_repeatability_and_contact_bounce(self):
        """Check the two examples in the README by their IDs, not row order."""
        groups = fenzu(self.a, self.p)
        self.assertEqual(sum(len(x.points) for x in self.a), 34916)
        group = groups["R01", "KM-04"]
        self.assertEqual((group.n, group.over), (16, 0))
        times = group.tj["he"]
        self.assertEqual((times["lo"], times["hi"]), (29.5, 39))
        self.assertEqual(round(times["cv"], 2), 10.58)
        self.assertEqual(group.status, "需复核")
        x = next(x for x in self.a if x.key == ("R02", "KM-06", 3))
        self.assertEqual([e.first for e in x.he], [45.5, 46, 46.5])
        c = x.he[2]
        self.assertEqual((c.count, c.span, c.back, c.last), (4, 4, 2, 50.5))

    def test_csv_roundtrip(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "测试.csv"
            xiechu(f, csv_text(yuanshi(self.a)))
            with self.assertRaises(ValueError):
                xiechu(f, "replacement")
            self.assertEqual(list(Path(d).iterdir()), [f])
            restored = duqu(f, self.p)
            self.assertEqual([x.val for x in self.a], [x.val for x in restored])
            self.assertEqual([x.points for x in self.a],
                             [x.points for x in restored])
            vals = csv_text(mingxi("仿真", restored, self.p, {}))
            self.assertEqual(len(list(csv.reader(StringIO(vals)))), 117)


if __name__ == "__main__":
    unittest.main(verbosity=2)
