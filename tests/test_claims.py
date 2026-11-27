"""One test per universal sentence in README.md, SKILL.md and AGENTS.md ("every", "any", "fails if", "writes nothing",
"no figure typed by hand"), walked across every row of the data and across generated inputs, not a few hand-picked
values. A sentence that could not be tested this way was reduced in the documents to what is tested here.
Run: python3 -m unittest discover -s tests"""
import copy, csv, io, itertools, json, math, pathlib, random, re, subprocess, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_tables as bt  # noqa: E402
import usd_per_million as upm  # noqa: E402

CM = json.loads((ROOT / "data/cost_model.json").read_text())
ROWS = bt.load_rows()
DERIVED = bt.load_derived()
EXCLUDED = bt.load_excluded()
PAID = [r for r in ROWS if r["status"] == "paid"]
SKILL = ".claude/skills/airdrop-usd-per-million/SKILL.md"
REQUIRED_PAID = ["allocation_source", "tge_source", "window_source", "unlock_source", "volume_source", "fee_source"]


def committed(path):
    return (ROOT / path).read_text()


class CheckFails(unittest.TestCase):
    """README "Sources": `--check` fails if a required source field has no URL, if any CSV line has the wrong number of
    fields, if a window does not end before its TGE, or if any generated file or block is stale."""

    BAD_SOURCES = ["", "from memory", "see the docs", "http", "assumption: not found anywhere", "https://", "TODO https://x.org"]

    def test_every_required_source_of_every_row(self):
        for i, r in enumerate(ROWS):
            fields = REQUIRED_PAID if r["status"] == "paid" else ["status_source"]
            if r["status"] == "paid" and (r["tokens_alt_m"] or r["window_alt"] or r["fee_alt_bps"]):
                fields = fields + ["alternatives_source"]
            if r["trader_share_min"]:
                fields = fields + ["trader_share_source"]
            for k, bad in itertools.product(fields, self.BAD_SOURCES):
                rows = copy.deepcopy(ROWS); rows[i][k] = bad
                with self.subTest(program=r["program"], field=k, value=bad):
                    self.assertTrue(bt.problems(rows), "no problem reported")

    def test_every_excluded_source(self):
        for i, e in enumerate(EXCLUDED):
            for bad in self.BAD_SOURCES:
                ex = copy.deepcopy(EXCLUDED); ex[i]["source"] = bad
                with self.subTest(program=e["program"], value=bad):
                    self.assertTrue(bt.problems(ROWS, excluded=ex))

    def test_every_line_of_every_csv_with_a_field_too_many_or_too_few(self):
        for name in ("programs.csv", "excluded.csv", "not_evaluated.csv", "derived.csv"):
            lines = (ROOT / "data" / name).read_text().splitlines()
            for i in range(1, len(lines)):
                buf = io.StringIO(); csv.writer(buf, lineterminator="").writerow(next(csv.reader([lines[i]]))[:-1])
                for variant in (lines[i] + ",extra", buf.getvalue()):
                    with tempfile.TemporaryDirectory() as d:
                        p = pathlib.Path(d) / name
                        p.write_text("\n".join(lines[:i] + [variant] + lines[i + 1:]) + "\n")
                        with self.subTest(file=name, line=i + 1):
                            self.assertEqual(len(bt.shape_errors(p)), 1)

    def test_every_window_ending_on_or_after_its_tge(self):
        for i, r in enumerate(PAID):
            j = ROWS.index(r)
            for end in (r["tge_date"], "2099-01-01"):
                rows = copy.deepcopy(ROWS)
                a = rows[j]["window"].split("..")[0]
                rows[j]["window"] = f"{a}..{end}"
                with self.subTest(program=r["program"], end=end):
                    self.assertTrue(any("window" in p for p in bt.problems(rows)))

    def test_every_numeric_input_of_every_paid_row_changes_the_generated_text(self):
        readme = committed("README.md")
        for r in PAID:
            for k in ("tokens_to_points_m", "unlocked_by_30d_pct", "taker_fee_bps"):
                rows = copy.deepcopy(ROWS); row = next(x for x in rows if x["program"] == r["program"])
                row[k] = repr(float(row[k]) * 0.63 + 0.37)
                with self.subTest(program=r["program"], field=k):
                    self.assertNotEqual(bt.render(rows, derived=DERIVED)["README.md"], readme)
            for k in ("volume_usd_m", "price_30d_mean", "price_first_day_close"):
                der = copy.deepcopy(DERIVED); der[r["program"]][k] = repr(float(der[r["program"]][k]) * 0.63)
                with self.subTest(program=r["program"], field=k):
                    self.assertNotEqual(bt.render(ROWS, derived=der)["README.md"], readme)

    def test_committed_files_are_not_stale(self):
        for path, text in bt.render(ROWS).items():
            with self.subTest(path=path):
                self.assertEqual(committed(path), text)


def spec_classify(e):
    """The README inclusion rule, written again from the README text, independently of build_tables.classify."""
    url = lambda v: bool(re.search(r"https?://\S+\.\S+", v))
    reasons = []
    if e["product"] != "perp_dex":
        reasons.append("product")
    if e["reward"] == "existing_token":
        reasons.append("reward")
    if e["volume_criterion"] == "stated_not":
        reasons.append("volume")
    if reasons:
        return "not a candidate"
    if e["reward"] == "none_yet":
        return "not_yet"
    if e["reward"] == "cancelled":
        return "dead"
    results = []
    results.append("pass" if url(e["allocation_source"]) else ("fail" if e["allocation_source"] == "none" else "unchecked"))
    results.append("pass" if url(e["tge_source"]) and re.fullmatch(r"\d{4}-\d\d-\d\d", e["tge_date"]) else
                   ("fail" if e["tge_source"] == "none" else "unchecked"))
    results.append({"yes": "pass", "no": "fail"}.get(e["price_series"], "unchecked"))
    results.append({"yes": "pass", "none": "fail", "no": "fail"}.get(e["volume_series"], "unchecked"))
    return "table" if all(x == "pass" for x in results) else "excluded"


class InclusionRule(unittest.TestCase):
    """README: the inclusion rule is applied by code to every row of data/programs.csv and data/excluded.csv."""

    def test_every_combination_of_evidence(self):
        vals = {"product": ["perp_dex", "broader", "other"], "reward": ["new_token", "existing_token", "none_yet", "cancelled"],
                "volume_criterion": ["stated", "not_stated", "stated_not"],
                "allocation_source": ["https://a.org/x", "secondary: https://b.org/y", "none", "unchecked", ""],
                "tge_date": ["2025-01-01", ""], "tge_source": ["https://c.org/z", "none", "unchecked"],
                "price_series": ["yes", "no", "unchecked"], "volume_series": ["yes", "none", "unchecked"]}
        n = 0
        for combo in itertools.product(*vals.values()):
            e = dict(zip(vals, combo))
            self.assertEqual(bt.classify(e)[0], spec_classify(e), e); n += 1
        self.assertGreater(n, 5000)

    def test_every_row_of_both_files_is_where_the_rule_puts_it(self):
        self.assertEqual(bt.problems(ROWS), [])
        for r in ROWS:
            want = {"paid": "table", "not_yet": "not_yet", "dead": "dead", "paid_unknown": "dead"}[r["status"]]
            self.assertEqual(spec_classify(bt.evidence(r, DERIVED)), want, r["program"])
        for e in EXCLUDED:
            self.assertIn(spec_classify(bt.evidence(e, DERIVED)), ("excluded", "not a candidate"), e["program"])

    def test_breaking_any_test_of_any_paid_row_is_caught(self):
        for r in PAID:
            for k, bad in (("allocation_source", "none"), ("tge_source", "unchecked"), ("tge_date", "soon"), ("product", "other")):
                rows = copy.deepcopy(ROWS); row = next(x for x in rows if x["program"] == r["program"]); row[k] = bad
                with self.subTest(program=r["program"], field=k):
                    self.assertTrue(bt.problems(rows))
            der = copy.deepcopy(DERIVED); der[r["program"]]["volume_usd_m"] = ""
            with self.subTest(program=r["program"], field="volume series"):
                self.assertTrue(any("inclusion rule" in p for p in bt.problems(ROWS, derived=der)))

    def test_an_excluded_row_that_passes_everything_is_caught(self):
        for i, e in enumerate(EXCLUDED):
            if e["product"] != "perp_dex" or e["reward"] != "new_token" or e["volume_criterion"] == "stated_not":
                continue
            ex = copy.deepcopy(EXCLUDED)
            ex[i].update(allocation_source="https://a.org/x", tge_date="2025-01-01", tge_source="https://c.org/z", price_series="yes")
            der = copy.deepcopy(DERIVED); der[e["program"]] = dict(next(iter(DERIVED.values())), program=e["program"])
            with self.subTest(program=e["program"]):
                self.assertTrue(any("belongs in data/programs.csv" in p for p in bt.problems(ROWS, excluded=ex, derived=der)))


# ---------- ranges: an independent implementation, one function per VARIED id ----------

def lab(v):
    v = v.strip().lower()
    return "assumption" if v.startswith("assumption:") else ""


SPEC_VALUE = {
    "tokens": lambda r, d: [float(r["tokens_to_points_m"])] + [float(x) for x in r["tokens_alt_m"].split(";") if x],
    "window": lambda r, d: [float(d["volume_usd_m"])] + [float(x) for x in d["volume_alt_usd_m"].split(";") if x],
    "price": lambda r, d: [float(d["price_30d_mean"]), float(d["price_first_day_close"])] + ([float(d["price_30d_close"])] if d["price_30d_close"] else []),
    "side": lambda r, d: [1.0, 0.5],
    "mixed": lambda r, d: [1.0] + ([float(r["trader_share_min"] or 0)] if r["upper_bound"] == "yes" else []),
    "unlock": lambda r, d: [float(r["unlocked_by_30d_pct"]) / 100] + ([0.0, 1.0] if lab(r["unlock_source"]) else []),
}


def spec_values(r, d):
    t, v, p, s, m, u = (SPEC_VALUE[k](r, d) for k in ("tokens", "window", "price", "side", "mixed", "unlock"))
    vals = [a * 1e6 * c / b * e * f * g for a, b, c, e, f, g in itertools.product(t, v, p, s, m, u)]
    lo = 0.0 if (r["volume_incomplete"] == "yes" or int(d["days_missing_in_window"] or 0)) else min(vals)  # "incomplete"
    return lo, max(vals)


def spec_costs(r):
    """Every combination: fee (alternatives; 0 to 2x if assumed), maker (sourced, or 0.4 x fee stand-in at 0 to 2x),
    slippage 0 to 2x, hedge fee over the sourced schedules, spread 0 to 2x."""
    fee = float(r["taker_fee_bps"]); assumed = bool(lab(r["fee_source"]))
    fees = [fee] + [float(x) for x in r["fee_alt_bps"].split(";") if x] + ([0, 2 * fee] if assumed else [])
    slip = [0, CM["slippage"]["value"], 2 * CM["slippage"]["value"]]
    hb = [CM["base"]["hedge_fee"]["value"]] + CM["base"]["hedge_fee"]["alternatives"]
    sp = [0, CM["base"]["hedge_spread"]["value"], 2 * CM["base"]["hedge_spread"]["value"]]
    hc = [CM["cheap"]["hedge_fee"]["value"]] + CM["cheap"]["hedge_fee"]["alternatives"]
    k = CM["cheap"]["venue_maker_standin"]["value"]
    base, cheap = [], []
    for f in fees:
        if r["maker_fee_bps"] and f == fee:
            m0 = float(r["maker_fee_bps"]); makers = [m0] + ([0, 2 * m0] if assumed else [])
        else:
            makers = [0, k * f, 2 * k * f]
        base += [100 * (f + a + b + c) for a, b, c in itertools.product(slip, hb, sp)]
        cheap += [100 * (m + a + b) for m, a, b in itertools.product(makers, slip, hc)]
    return (round(min(base)), round(max(base))), (round(min(cheap)), round(max(cheap)))


def random_row(rng):
    """A synthetic paid row and its derived line, with every varied input switched on or off at random."""
    fee = rng.choice([0, 1.5, 3, 5, 8])
    r = {"program": "X", "status": "paid", "token": "X", "tge_date": "2025-06-01", "confidence": "low",
         "tokens_to_points_m": str(rng.uniform(1, 900)), "tokens_alt_m": rng.choice(["", str(rng.uniform(1, 900))]),
         "unlocked_by_30d_pct": str(rng.choice([100, 40, 60])), "unlock_source": rng.choice(["https://a.org", "assumption: https://a.org"]),
         "upper_bound": rng.choice(["yes", "no"]), "trader_share_min": "", "volume_incomplete": rng.choice(["yes", "no", "no"]),
         "taker_fee_bps": str(fee), "maker_fee_bps": rng.choice(["", str(fee / 2)]), "fee_alt_bps": rng.choice(["", "10", "1;7"]),
         "fee_source": rng.choice(["https://f.org", "assumption: https://f.org"]), "pct_supply": "", "window_alt": "", "volume_criterion": "stated"}
    if r["upper_bound"] == "yes":
        r["trader_share_min"] = rng.choice(["", "0.8", "0.5"])
    d = {"volume_usd_m": str(rng.uniform(1e3, 1e6)), "volume_alt_usd_m": rng.choice(["", str(rng.uniform(1e3, 1e6))]),
         "days_missing_in_window": rng.choice(["0", "0", "3"]), "price_first_day_close": str(rng.uniform(0.01, 10)), "first_day": "2025-06-01",
         "price_30d_mean": str(rng.uniform(0.01, 10)), "price_30d_close": rng.choice(["", str(rng.uniform(0.01, 10))])}
    return r, d


class Ranges(unittest.TestCase):
    """README: Range = lowest and highest USD per 1 M over every combination of the inputs listed under "What the
    ranges vary"; Beats? = yes if the lowest value is above the highest cost, no if the highest value is at or below
    the lowest cost, otherwise can't tell."""

    def cases(self):
        rng = random.Random(20261126)
        yield from ((r, DERIVED[r["program"]]) for r in PAID)
        for _ in range(400):
            yield random_row(rng)

    def test_every_varied_id_has_an_independent_check(self):
        covered = set(SPEC_VALUE) | {"incomplete", "fee", "maker", "slippage", "hedge"}
        self.assertEqual(covered, {k for k, _ in bt.VARIED})

    def test_ranges_and_verdicts_match_the_independent_implementation(self):
        n = 0
        for r, d in self.cases():
            out = bt.compute([r], cm=CM, derived={r["program"]: d})[0]
            lo, hi = spec_values(r, d)
            (blo, bhi), (clo, chi) = spec_costs(r)
            with self.subTest(row=r["program"], n=n):
                self.assertEqual((out["usd_per_m_30d_low"], out["usd_per_m_30d_high"]), (round(lo), round(hi)))
                self.assertEqual((out["cost_base_low"], out["cost_base_high"], out["cost_cheap_low"], out["cost_cheap_high"]), (blo, bhi, clo, chi))
                self.assertLessEqual(out["usd_per_m_30d_low"], out["usd_per_m_30d"])
                self.assertLessEqual(out["usd_per_m_30d"], out["usd_per_m_30d_high"])
                for v, (cl, ch) in ((out["verdict_base"], (blo, bhi)), (out["verdict_cheap"], (clo, chi))):
                    want = "yes" if lo > ch else ("no" if hi <= cl else "can't tell")
                    self.assertEqual(v, want)
            n += 1

    def test_switching_off_one_varied_input_never_widens_the_range(self):
        rng = random.Random(7)
        for _ in range(300):
            r, d = random_row(rng)
            full = bt.compute([r], cm=CM, derived={"X": d})[0]
            for k, off in (("tokens_alt_m", ""), ("fee_alt_bps", ""), ("upper_bound", "no"), ("volume_incomplete", "no"),
                           ("unlock_source", "https://a.org"), ("fee_source", "https://f.org")):
                r2 = dict(r, **{k: off})
                if k == "upper_bound":
                    r2["trader_share_min"] = ""
                o = bt.compute([r2], cm=CM, derived={"X": d})[0]
                self.assertGreaterEqual(o["usd_per_m_30d_low"], full["usd_per_m_30d_low"])
                self.assertLessEqual(o["usd_per_m_30d_high"], full["usd_per_m_30d_high"])
                self.assertGreaterEqual(o["cost_base_low"], full["cost_base_low"])
                self.assertLessEqual(o["cost_base_high"], full["cost_base_high"])

    def test_the_point_costs_are_the_method_formula(self):
        for r in PAID:
            fee = float(r["taker_fee_bps"])
            maker = float(r["maker_fee_bps"]) if r["maker_fee_bps"] else 0.4 * fee
            base, cheap = bt.costs(r, CM)[:2]
            self.assertEqual((base, cheap), (round((fee + 1 + 4.5 + 0.5) * 100), round((maker + 1 + 1.5) * 100)), r["program"])

    def test_calculator_uses_the_same_costs_and_verdict_rule(self):
        rng = random.Random(3)
        for _ in range(200):
            fee = rng.choice([0, 2, 3.5, 5]); maker = rng.choice([None, 0, 1])
            args = ["--tokens-m", str(rng.uniform(1, 500)), "--price", str(rng.uniform(0.01, 5)), "--volume-m", str(rng.uniform(1e3, 1e6)),
                    "--taker-fee-bps", str(fee)] + ([] if maker is None else ["--maker-fee-bps", str(maker)])
            res = upm.compute(upm.parse(args))
            row = {"taker_fee_bps": str(fee), "maker_fee_bps": "" if maker is None else str(maker), "fee_alt_bps": "", "fee_source": ""}
            base, cheap, b, c = bt.costs(row, CM)
            self.assertEqual((res["cost_base_per_m"], res["cost_cheap_per_m"], res["cost_base_range"]), (base, cheap, "%d-%d" % b))
            v = res["usd_per_m"]
            self.assertIn(res["verdict_base"], ("yes", "no", "can't tell"))
            if res["verdict_base"] == "yes":
                self.assertGreater(v / 2, b[1] - 1)
            if res["verdict_base"] == "no":
                self.assertLessEqual(v, b[0] + 1)
            if res["verdict_base"] == "can't tell":
                self.assertTrue(v / 2 <= b[1] + 1 and v > b[0] - 1)


class Calculator(unittest.TestCase):
    """SKILL: the calculator rejects impossible inputs with a message (price 0, a non-finite number, a share above 1)."""

    KNOWN = {"--tokens-m": "100", "--price": "1", "--volume-m": "100000"}
    SCEN = {"--points-share": "0.3", "--supply-m": "1000", "--points-so-far": "1e6", "--points-per-week": "1000", "--volume-30d-m": "100"}

    def rejects(self, args):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            upm.parse(args)

    def test_every_numeric_argument_with_every_impossible_value(self):
        bad = ["0", "-1", "nan", "inf", "-inf", "1e400"]
        for base in (self.KNOWN, self.SCEN):
            for k in list(base) + ["--unlocked-pct", "--taker-fee-bps", "--maker-fee-bps"]:
                for v in bad:
                    if v == "0" and k in ("--taker-fee-bps", "--maker-fee-bps", "--points-so-far"):
                        continue  # zero is a valid fee and a valid count
                    args = sum(([a, b] for a, b in dict(base, **{k: v}).items()), [])
                    with self.subTest(arg=k, value=v):
                        self.rejects(args)
        for v in ("1.01", "32", "0"):
            self.rejects(sum(([a, b] for a, b in dict(self.SCEN, **{"--points-share": v}).items()), []))
        self.rejects(sum(([a, b] for a, b in self.SCEN.items()), []) + ["--fdv-m", "100,nan"])


# ---------- the documents ----------

def strip_generated(text):
    text = re.sub(r"<!-- (\w+):START -->.*?<!-- \1:END -->", "", text, flags=re.S)
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\b\d{4}-\d\d-\d\d\b", "", text)
    return text


def _lighter():
    r = next(x for x in ROWS if x["program"] == "Lighter"); d = DERIVED["Lighter"]
    return r, d


def allowed_phrases():
    """Every number allowed outside generated blocks and code, each with the check that it is not stale."""
    r, d = _lighter()
    readme = committed("README.md")
    cmd = re.search(r"usd_per_million.py --points-share (\S+) --supply-m (\S+) --points-so-far (\S+) \\\n\s+--points-per-week (\S+) --volume-30d-m (\S+) --taker-fee-bps \S+ --weeks-to-tge (\S+)", readme).groups()
    lighter_cmd = re.search(r"usd_per_million.py --tokens-m (\S+) --price (\S+) --volume-m (\S+)", readme).groups()
    checks = {
        # units and method constants
        "per 1 million": True, "1 million": True, "1 M": True, "Python 3.9": sys.version_info >= (3, 9),
        f"{CM['slippage']['value']:g} bp slippage": True, f"{CM['base']['hedge_fee']['value']:g} bps hedge fee": True,
        f"{CM['base']['hedge_spread']['value']:g} bp hedge spread": True, f"{CM['cheap']['hedge_fee']['value']:g} bps maker hedge": True,
        f"+ {CM['slippage']['value']:g} bp +": True, f"{CM['cheap']['venue_maker_standin']['value'] * 100:g} % of the taker fee": True,
        f"{CM['cheap']['venue_maker_standin']['value'] * 100:g} % maker stand-in": True,
        f"within {bt.FIRST_DAY_TOLERANCE_H} hours": True, f"TGE+{bt.DAY30[0]} to TGE+{bt.DAY30[1]}": True, "00:00 UTC": True, f"days {bt.DAY30[0]}–{bt.DAY30[1]}": True, '"Day 30"': True, "SHA-256": True,
        "Clause 8": True, "limit 1 says": True, "(its terms 8.10 and 8.12)": True, "programs as 0": True,
        "from 0 to 100 %": True, "an unlock outside 0 to 100 %": True, "0 to 2x": True, "× 100 USD": True, "day 30": True, "day-30": True, "day 33": True,
        # the two calculator examples: inputs must be the ones in the commands and, for Lighter, in the data
        f"{float(r['tokens_to_points_m']):g} M tokens": lighter_cmd[0] == f"{float(r['tokens_to_points_m']):g}",
        f"day-30 mean price of {lighter_cmd[1]} USD": abs(float(lighter_cmd[1]) - float(d["price_30d_mean"])) < 5e-4,
        f"{float(lighter_cmd[2]):,.0f} M USD of volume": abs(float(lighter_cmd[2]) - float(d["volume_usd_m"])) < 1,
        f"{float(cmd[0]) * 100:g} % of a {float(cmd[1]):,.0f} M supply": True, f"{float(cmd[2]) / 1e6:g} M points so far": True,
        f"{float(cmd[3]):,.0f} per week": True, f"{float(cmd[4]):,.0f} M USD of volume in the last 30 days": True,
        f"{float(cmd[5]):g} more weeks": True,
        # the terms quotation (README "Data and terms")
        "(clause 7)": True, "(8.4)": True, "(8.7)": True, "(8.9)": True, "(8.10)": True, "(8.12)": True, "Clause 14": True,
        "USD 100,000": True, "CC BY 4.0": True, "HTTP 402": True, "five rounds": True,
        # SKILL procedure constants
        "1 month ≈ 4.3 weeks": True, "run 0 and 26": True, "also run 0 and 26": True, "so 0 gives": True, "such as 0.30": True,
        "at 100 and": True, "a price of 0": True, "points share above 1": True, "last-30-day": True, "pays 0": True, "keep 0": True,
        "## 0.": True, "## 1.": True, "## 2.": True, "## 3.": True, "## 4.": True, "## 5.": True, "(limit 2)": True, "(limit 1)": True,
    }
    return checks


class NoHandTypedFigures(unittest.TestCase):
    """AGENTS: no figure is typed by hand in README, SKILL or AGENTS outside a generated block or a command example."""

    def test_every_number_outside_generated_blocks_is_an_allowed_and_checked_phrase(self):
        checks = allowed_phrases()
        for name, ok in checks.items():
            self.assertTrue(ok, f"allowed phrase is stale: {name}")
        for doc in ("README.md", SKILL, "AGENTS.md"):
            text = strip_generated(committed(doc))
            for phrase in sorted(checks, key=len, reverse=True):
                text = text.replace(phrase, "")
            text = re.sub(r"^\s*\d+\.\s", "", text, flags=re.M)  # numbered lists
            left = [m.group(0) for m in re.finditer(r"[^\n]{0,30}\d[^\n]{0,30}", text)]
            with self.subTest(doc=doc):
                self.assertEqual(left, [])

    def test_changelog_figures_are_marked_as_history(self):
        text = committed("CHANGELOG.md")
        self.assertIn("Figures in each entry describe that version", text)
        top = text.split("\n## ")[1].split("\n", 1)[1]
        top = re.sub(r"`[^`]*`", "", top)
        self.assertEqual(re.findall(r"[^\n]{0,20}\d[^\n]{0,20}", top), [])

    def test_never_paid_is_not_said(self):
        for doc in ("README.md", SKILL, "AGENTS.md", "tables/main.md"):
            self.assertNotIn("never paid", committed(doc).lower().replace('"never paid"', ""))


def doc_examples():
    """(doc, command, expected lines): README bash blocks followed by an output block; SKILL '# ->' comments."""
    out = []
    readme = committed("README.md")
    for m in re.finditer(r"```bash\n([^`]*?)```\n```\n([^`]*?)```", readme, flags=re.S):
        out.append(("README.md", m.group(1).replace("\\\n", " ").strip(), [l for l in m.group(2).splitlines() if l.strip()]))
    skill = committed(SKILL)
    for m in re.finditer(r"(python3 scripts/usd_per_million.py[^\n]*(?:\\\n[^\n]*)*)\n# -> ([^\n]*)", skill):
        frags = [f.split("  (")[0].strip() for f in m.group(2).split(";")]
        out.append((SKILL, m.group(1).replace("\\\n", " "), frags))
    return out


class DocumentedCommands(unittest.TestCase):
    """README and SKILL: the printed outputs of the examples are the real ones; every `python3 scripts/...` line runs."""

    def test_examples_print_what_the_docs_say(self):
        ex = doc_examples()
        self.assertGreaterEqual(len(ex), 4)
        for doc, cmd, want in ex:
            r = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
            with self.subTest(doc=doc, cmd=cmd):
                self.assertEqual(r.returncode, 0, r.stderr)
                got = r.stdout.splitlines()
                if doc == "README.md":
                    pos = [got.index(l) for l in want]  # every printed line is real, in this order
                    self.assertEqual(pos, sorted(pos))
                else:
                    for f in want:
                        self.assertIn(f, r.stdout)

    def test_every_documented_command(self):
        cmds = []
        for d in ("README.md", "AGENTS.md", SKILL):
            text = committed(d).replace("\\\n", " ")
            cmds += [(d, m.group(1), m.group(2).split()) for m in re.finditer(r"python3 (scripts/\S+\.py)([^\n`#&]*)", text)]
        self.assertGreater(len(cmds), 8)
        for doc, script, args in cmds:
            with self.subTest(doc=doc, cmd=" ".join([script] + args)):
                self.assertTrue((ROOT / script).exists())
                if script.endswith("fetch_prices.py"):  # network: check the flags only
                    self.assertTrue(args == ["--all"] or (len(args) == 4 and args[0] == "--id" and args[2] == "--tge"), args)
                elif script.endswith("build_tables.py"):
                    self.assertTrue(args in ([], ["--check"], ["--derive"]), args)
                elif not any(a.startswith("<") for a in args):
                    r = subprocess.run([sys.executable, str(ROOT / script)] + args, cwd=ROOT, capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr[-300:])

    def test_fetch_prices_id_writes_nothing(self):
        import fetch_prices as fp
        pts = [[int((bt.EPOCH.toordinal() - bt.EPOCH.toordinal()) + (20000 + k) * 86400), 1.0 + k] for k in range(45)]
        fp.get = lambda url: {"coins": {"coingecko:x": {"prices": [{"timestamp": t, "price": p} for t, p in pts], "symbol": "X"}}}
        before = sorted(p for p in ROOT.rglob("*") if ".git" not in p.parts)
        with redirect_stdout(io.StringIO()) as out:
            fp.one("x", str(bt.EPOCH.fromordinal(bt.EPOCH.toordinal() + 20000)))
        self.assertIn("day30_mean", out.getvalue())
        self.assertEqual(sorted(p for p in ROOT.rglob("*") if ".git" not in p.parts and "__pycache__" not in p.parts),
                         [p for p in before if "__pycache__" not in p.parts])


class SourceLabelsAndRanges(unittest.TestCase):
    """README "Sources": --check fails on an unclassed host, on an all-secondary field without a label, on a venue fee
    neither archived nor labelled, on numbers out of range, and on an alternative window without its sum or after the TGE."""

    def mutate(self, program, **kv):
        rows = copy.deepcopy(ROWS); row = next(x for x in rows if x["program"] == program); row.update(kv)
        return bt.problems(rows)

    def test_every_source_field_of_every_row_with_an_unknown_host_or_without_its_label(self):
        n = 0
        for r in ROWS:
            for k, v in r.items():
                if not k.endswith("_source") or not bt.hosts(v):
                    continue
                with self.subTest(program=r["program"], field=k):
                    self.assertTrue(self.mutate(r["program"], **{k: v + " ; https://unclassed-host.example/x"}))
                    if bt.label(v) == "secondary":
                        self.assertTrue(self.mutate(r["program"], **{k: v.split(":", 1)[1].strip()}))
                n += 1
        self.assertGreater(n, 60)

    def test_every_all_secondary_field_is_labelled(self):
        for r in ROWS:
            for k, v in r.items():
                fact = [h for h in bt.hosts(v) if h not in bt.DATA_HOSTS]
                if k.endswith("_source") and fact and all(h in bt.SECONDARY_HOSTS for h in fact):
                    self.assertTrue(bt.label(v), (r["program"], k))

    def test_every_paid_fee_without_archive_or_label_is_caught(self):
        for r in PAID:
            with self.subTest(program=r["program"]):
                self.assertTrue(self.mutate(r["program"], fee_source="https://docs.lighter.xyz/trading/trading-fees"))

    def test_every_paid_row_with_impossible_numbers(self):
        bad = [("unlocked_by_30d_pct", "0"), ("unlocked_by_30d_pct", "-1"), ("unlocked_by_30d_pct", "100.5"), ("unlocked_by_30d_pct", "300"),
               ("tokens_to_points_m", "0"), ("tokens_to_points_m", "-5"), ("tokens_to_points_m", "nan"), ("taker_fee_bps", "-1"),
               ("taker_fee_bps", "inf"), ("tokens_alt_m", "-300"), ("fee_alt_bps", "-2"), ("maker_fee_bps", "-0.5"), ("tokens_to_points_m", "abc")]
        for r in PAID:
            for k, v in bad:
                with self.subTest(program=r["program"], field=k, value=v):
                    self.assertTrue(self.mutate(r["program"], **{k: v}))

    def test_every_paid_row_with_an_alternative_window_without_sum_or_after_tge(self):
        for r in PAID:
            a = r["window"].split("..")[0]
            extra = f"{a}..{r['tge_date']}"
            w = "|".join([x for x in r["window_alt"].split("|") if x] + [f"{a}..{a}"])  # one more window, no sum for it
            with self.subTest(program=r["program"], window_alt=w):
                self.assertTrue(self.mutate(r["program"], window_alt=w, alternatives_source=r["alternatives_source"] or "https://docs.aevo.xyz/x"))
            der = copy.deepcopy(DERIVED); der[r["program"]]["volume_alt_usd_m"] = ";".join(["1"] * (len([x for x in r["window_alt"].split("|") if x]) + 1))
            rows = copy.deepcopy(ROWS); row = next(x for x in rows if x["program"] == r["program"])
            row["window_alt"] = "|".join([x for x in r["window_alt"].split("|") if x] + [extra])
            row["alternatives_source"] = row["alternatives_source"] or "https://docs.aevo.xyz/x"
            with self.subTest(program=r["program"], after_tge=extra):
                self.assertTrue(any("before the TGE" in p for p in bt.problems(rows, derived=der)))

    def test_calculator_says_what_its_verdicts_vary_in_both_modes(self):
        for args in (["--tokens-m", "1", "--price", "1", "--volume-m", "10"],
                     ["--points-share", "0.3", "--points-so-far", "1e6", "--points-per-week", "1e4", "--volume-30d-m", "100"]):
            self.assertIn("halve the value", upm.compute(upm.parse(args))["note"])


class SmallClaims(unittest.TestCase):
    def test_cost_model_values_name_a_source_or_say_assumption(self):
        comps = [CM["slippage"], CM["base"]["hedge_fee"], CM["base"]["hedge_spread"], CM["cheap"]["hedge_fee"], CM["cheap"]["venue_maker_standin"]]
        for c in comps:
            self.assertTrue(c.get("assumption") is True or bt.has_url(c.get("source", "")), c)

    def test_scripts_call_no_defillama_host_but_the_free_coins_api(self):
        """README "Data and terms": the repo ships no tool that reads DefiLlama's web pages."""
        for p in list((ROOT / "scripts").glob("*")) + list((ROOT / "tests").glob("*.py")):
            hosts = set(re.findall(r"https?://([^/\s\"']+)", p.read_text()))
            self.assertFalse({h for h in hosts if "llama" in h} - {"coins.llama.fi"}, p.name)
        self.assertEqual([p for p in ROOT.rglob("*.js") if ".git" not in p.parts], [])

    def test_fetch_prices_with_no_flag_prints_usage_and_fails(self):
        r = subprocess.run([sys.executable, str(ROOT / "scripts/fetch_prices.py")], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--all", r.stderr)

    def test_derived_csv_shape_is_checked(self):
        self.assertIn("derived.csv", bt.problems.__code__.co_consts.__repr__())


class Limits(unittest.TestCase):
    """README "Known limits": each says whether the ranges vary it, with ids from the generated lists."""

    def test_every_limit_is_tagged_with_known_ids(self):
        text = committed("README.md").split("**Known limits.**")[1].split("## Rules")[0]
        limits = re.findall(r"^\d+\. (.*)$", text, flags=re.M)
        self.assertGreater(len(limits), 8)
        ids = {k for k, _ in bt.VARIED} | {k for k, _ in bt.NOT_VARIED}
        seen = set()
        for lim in limits:
            tags = re.findall(r"Ranges: (?:not )?varied[^(]*\(([^)]*)\)", lim)
            if "Censoring" in lim:
                continue
            with self.subTest(limit=lim[:40]):
                self.assertTrue(tags)
                for t in tags:
                    for k in re.findall(r"`(\w+)`", t):
                        self.assertIn(k, ids); seen.add(k)
                        varied = k in {x for x, _ in bt.VARIED}
                        self.assertEqual("not varied" not in lim.split(f"`{k}`")[0].split("Ranges:")[-1], varied, k)
        self.assertEqual({k for k, _ in bt.VARIED} - seen, set())


if __name__ == "__main__":
    unittest.main()
