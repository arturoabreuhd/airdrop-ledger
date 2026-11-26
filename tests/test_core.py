"""Unit tests (standard library): python3 -m unittest discover -s tests"""
import datetime as dt, io, json, pathlib, sys, unittest
from contextlib import redirect_stderr

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_tables as bt  # noqa: E402
import usd_per_million as upm  # noqa: E402

D = 86400


def ts(date, hh=0, mm=0, ss=0):
    d = dt.datetime.fromisoformat(f"{date}T00:00:00+00:00") + dt.timedelta(hours=hh, minutes=mm, seconds=ss)
    return int(d.timestamp())


class Prices(unittest.TestCase):
    def test_close_is_point_nearest_next_midnight(self):
        pts = [[ts("2024-03-13", 23, 59, 50), 3.0], [ts("2024-03-14", 0, 0, 0), 9.9], [ts("2024-03-14", 23, 59, 58), 2.0]]
        # close of 03-13 is the point nearest 03-14 00:00 -> the 23:59:50 or 00:00:00 one (both within seconds)
        self.assertIn(bt.close_of(pts, dt.date(2024, 3, 13)), (3.0, 9.9))
        self.assertEqual(bt.close_of(pts, dt.date(2024, 3, 14)), 2.0)

    def test_close_missing_returns_none(self):
        pts = [[ts("2024-03-10"), 1.0]]
        self.assertIsNone(bt.close_of(pts, dt.date(2024, 3, 20)))

    def test_day30_is_7_day_mean(self):
        tge = dt.date(2024, 1, 1)
        pts = [[ts(str(tge + dt.timedelta(days=d + 1))), float(d)] for d in range(0, 40)]
        p, n = bt.price_30d(pts, tge)
        self.assertEqual(n, 7)
        self.assertAlmostEqual(p, 30.0)


class Costs(unittest.TestCase):
    def test_cost_model(self):
        cm = json.load(open(ROOT / "data/cost_model.json"))
        self.assertEqual(bt.cost_pair(0, None, cm), (600, 250))
        self.assertEqual(bt.cost_pair(5, None, cm), (1100, 450))   # cheap uses 0.4 x taker without a maker fee
        self.assertEqual(bt.cost_pair(8, 5, cm), (1400, 750))      # with a sourced maker fee

    def test_verdict(self):
        self.assertEqual(bt.verdict(500, 900, 300, 400), "yes")
        self.assertEqual(bt.verdict(100, 300, 300, 400), "no")
        self.assertEqual(bt.verdict(0, 2000, 300, 400), "depends")


class VolumeChecksums(unittest.TestCase):
    def test_window_sha_ignores_dates_outside_the_window(self):
        a = {"2024-01-01": 1.0, "2024-01-02": 2.0, "2024-01-03": 3.0}
        b = dict(a, **{"2023-12-31": 9.0, "2024-01-04": 9.0})
        w = "2024-01-01..2024-01-03"
        self.assertEqual(bt.window_sha(a, w), bt.window_sha(b, w))
        self.assertEqual(bt.window_sum(b, w), 0.006)


class Calculator(unittest.TestCase):
    def run_bad(self, args):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            upm.parse(args)

    def test_known(self):
        r = upm.compute(upm.parse(["--tokens-m", "100", "--price", "1", "--volume-m", "100000"]))
        self.assertEqual(r["usd_per_m"], 1000)

    def test_unlocked(self):
        r = upm.compute(upm.parse(["--tokens-m", "100", "--price", "1", "--volume-m", "100000", "--unlocked-pct", "40"]))
        self.assertEqual(r["usd_per_m"], 400)

    def test_rejects_bad_input(self):
        self.run_bad(["--tokens-m", "100", "--price", "0", "--volume-m", "1"])
        self.run_bad(["--tokens-m", "100", "--price", "1"])
        self.run_bad(["--points-share", "32", "--supply-m", "1000", "--points-so-far", "1", "--points-per-week", "1", "--volume-30d-m", "1"])
        self.run_bad(["--points-share", "0.3", "--supply-m", "1000", "--points-so-far", "0", "--points-per-week", "1", "--volume-30d-m", "1"])
        self.run_bad(["--tokens-m", "1", "--price", "1", "--volume-m", "1", "--points-share", "0.3"])
        self.run_bad(["--tokens-m", "1", "--price", "1", "--volume-m", "1", "--taker-fee-bps", "-5"])

    def test_dilution_raises_breakeven(self):
        base = ["--points-share", "0.3", "--supply-m", "1000", "--points-so-far", "8e6", "--points-per-week", "200000", "--volume-30d-m", "20000"]
        a = upm.compute(upm.parse(base))["breakeven_fdv_m_base"]
        b = upm.compute(upm.parse(base + ["--weeks-to-tge", "26"]))["breakeven_fdv_m_base"]
        self.assertGreater(b, a)


class Data(unittest.TestCase):
    def test_excluded_tests_are_known(self):
        for e in bt.load_excluded():
            self.assertIn(e["failed_test"], bt.FAILED_TESTS)

    def test_shape_check_catches_unquoted_comma(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "x.csv"
            p.write_text("a,b,notes\n1,2,ok\n3,4,24,176 M\n")
            self.assertEqual(len(bt.shape_errors(p)), 1)

    def test_data_files_have_consistent_shape(self):
        for name in ("programs.csv", "excluded.csv"):
            self.assertEqual(bt.shape_errors(ROOT / "data" / name), [])

    def test_every_row_sourced(self):
        self.assertEqual(bt.problems(bt.load_rows()), [])


class DocumentedCommands(unittest.TestCase):
    """Every `python3 scripts/...` command written in README, SKILL or AGENTS must be valid."""
    DOCS = ["README.md", "AGENTS.md", ".claude/skills/airdrop-usd-per-million/SKILL.md"]

    def commands(self):
        import re
        out = []
        for d in self.DOCS:
            text = (ROOT / d).read_text().replace("\\\n", " ")
            for m in re.finditer(r"python3 (scripts/\S+\.py)([^\n`#&]*)", text):
                out.append((d, m.group(1), m.group(2).split()))
        return out

    def test_found_some(self):
        self.assertGreater(len(self.commands()), 8)

    def test_each_command_is_valid(self):
        import subprocess
        for doc, script, args in self.commands():
            with self.subTest(doc=doc, cmd=" ".join([script] + args)):
                self.assertTrue((ROOT / script).exists())
                if script.endswith("fetch_prices.py"):  # network: check the flags only
                    ok = args in (["--all"], ["--current"]) or (len(args) == 4 and args[0] == "--id" and args[2] == "--tge")
                    self.assertTrue(ok, f"fetch_prices.py needs --all, --current or --id X --tge D: {args}")
                    continue
                if any(a.startswith("<") for a in args):
                    continue
                if script.endswith("build_tables.py") and args != ["--check"]:
                    continue  # writes files; covered by --check
                r = subprocess.run([sys.executable, str(ROOT / script)] + args, cwd=ROOT, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr[-300:])


if __name__ == "__main__":
    unittest.main()
