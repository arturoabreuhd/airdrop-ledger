#!/usr/bin/env python3
"""Rebuild every table in this repo from data/ (standard library only).

    python3 scripts/build_tables.py           # write tables/ and refresh the README block
    python3 scripts/build_tables.py --check   # exit 1 on a missing source, a malformed CSV line or stale output
    python3 scripts/build_tables.py --today   # also write tables/today.csv (needs cache/prices; not checked)
    python3 scripts/build_tables.py --derive  # update data/derived.csv for the rows whose raw data is in cache/

Conventions (also in README "Method"):
- Volume: sum of a daily perps volume series over the row's window. Raw series are not in this repo
  (README "Data and terms"); data/derived.csv stores the sums and a SHA-256 of the window slice used.
- Price "first-day close": the DefiLlama coins point nearest to 00:00 UTC of TGE + 1 day.
- Price "day 30": mean of the daily closes for days TGE+27 .. TGE+33. The single close of day TGE+30
  is kept as an alternative.
- Value counts only the share of the allocation unlocked by day 30 (unlocked_by_30d_pct).
- Every verdict ("beats the cost?") is computed over all declared alternatives of each row
  (tokens, window, price convention, fees, single- vs double-sided volume): yes / no / depends.
"""
import csv, datetime as dt, hashlib, io, itertools, json, pathlib, statistics as st, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EPOCH = dt.date(1970, 1, 1)
BANNED_SOURCE_WORDS = ("from memory", "not re-read", "todo")
DERIVED_COLS = ["program", "volume_usd_m", "volume_alt_usd_m", "days_missing_in_window", "window_slice_sha256", "price_first_day_close",
                "first_day", "price_30d_mean", "price_30d_close", "closes_in_30d_mean", "prices_sha256"]
FAILED_TESTS = ("candidate definition", "allocation source", "TGE source", "price series", "volume series")


# ---------- prices and volume (from the local cache) ----------

def close_of(points, day):
    """Price of the point nearest to 00:00 UTC of day+1 (i.e. the close of `day`), within 6 hours."""
    target = (day - EPOCH).days + 1
    best = min(points, key=lambda p: abs(p[0] / 86400 - target))
    return best[1] if abs(best[0] / 86400 - target) <= 0.25 else None


def price_first_day(points, tge):
    for k in range(0, 4):  # first close on or after TGE (some tokens list a day late)
        p = close_of(points, tge + dt.timedelta(days=k))
        if p is not None:
            return p, tge + dt.timedelta(days=k)
    raise ValueError("no first-day price")


def price_30d(points, tge):
    vals = [close_of(points, tge + dt.timedelta(days=d)) for d in range(27, 34)]
    vals = [v for v in vals if v is not None]
    if len(vals) < 4:
        raise ValueError("fewer than 4 closes around day 30")
    return sum(vals) / len(vals), len(vals)


def read_series(slug):
    path = ROOT / "cache/volume" / f"{slug}.csv"
    if not path.exists():
        raise FileNotFoundError(f"cache/volume/{slug}.csv is missing (see README 'Data and terms')")
    out = {}
    for row in csv.DictReader(open(path, newline="")):
        if row["volume_usd_thousands"]:
            out[row["date"]] = float(row["volume_usd_thousands"])
    return out


def window_sum(series, window):
    total = 0.0
    for w in window.split(";"):
        a, b = w.split("..")
        total += sum(v for d, v in series.items() if a <= d <= b)
    return total / 1000


def window_sha(series, window):
    """SHA-256 of the 'date,value' lines inside the window: independent of how much was saved around it."""
    lines = []
    for w in window.split(";"):
        a, b = w.split("..")
        lines += [f"{d},{series[d]:.0f}" for d in sorted(series) if a <= d <= b]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def prices_sha(points):
    return hashlib.sha256(json.dumps(points, separators=(",", ":")).encode()).hexdigest()


def derive_prices(r):
    path = ROOT / "cache/prices" / f"{r['coingecko_id']}.json"
    if not path.exists():
        raise FileNotFoundError(f"cache/prices/{r['coingecko_id']}.json is missing (run fetch_prices.py --all)")
    pts = json.load(open(path))["points"]
    tge = dt.date.fromisoformat(r["tge_date"])
    p0, d0 = price_first_day(pts, tge)
    p30, n30 = price_30d(pts, tge)
    c30 = close_of(pts, tge + dt.timedelta(days=30))
    lo_ts = ((tge - EPOCH).days - 1) * 86400; hi_ts = ((tge - EPOCH).days + 35) * 86400
    used = [p for p in pts if lo_ts <= p[0] <= hi_ts]
    return {"price_first_day_close": f"{p0:.8g}", "first_day": str(d0), "price_30d_mean": f"{p30:.8g}",
            "price_30d_close": f"{c30:.8g}" if c30 else "", "closes_in_30d_mean": str(n30), "prices_sha256": prices_sha(used)}


def derive_volume(r):
    s = read_series(r["defillama_slug"])
    alt = ";".join(f"{window_sum(s, w):.3f}" for w in r["window_alt"].split("|")) if r["window_alt"] else ""
    a, b = r["window"].split("..")
    days = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days + 1
    have = sum(1 for d in s if a <= d <= b)
    return {"volume_usd_m": f"{window_sum(s, r['window']):.3f}", "volume_alt_usd_m": alt, "days_missing_in_window": str(days - have),
            "window_slice_sha256": window_sha(s, r["window"])}


def load_derived():
    p = ROOT / "data/derived.csv"
    return {r["program"]: r for r in csv.DictReader(open(p, newline=""))} if p.exists() else {}


def cache_check(rows, derived):
    """Compare data/derived.csv with whatever raw data is in the local cache/."""
    np_, nv, bad = 0, 0, []
    for r in rows:
        if r["status"] != "paid":
            continue
        d = derived.get(r["program"], {})
        try:
            got = derive_prices(r); np_ += 1
            if any(got[k] != d.get(k) for k in got):
                bad.append(f"{r['program']}: prices in cache/ differ from data/derived.csv")
        except FileNotFoundError:
            pass
        try:
            got = derive_volume(r); nv += 1
            if any(got[k] != d.get(k) for k in got):
                bad.append(f"{r['program']}: volume in cache/ differs from data/derived.csv")
        except FileNotFoundError:
            pass
    n = sum(r["status"] == "paid" for r in rows)
    if np_ == 0 and nv == 0:
        note = f"no local cache/, so the {n} paid rows were not re-derived from raw data"
    else:
        note = f"re-derived from local cache/: prices for {np_} and volumes for {nv} of {n} paid rows, all matched"
    return note, bad


# ---------- validation ----------

def load_rows():
    return list(csv.DictReader(open(ROOT / "data/programs.csv", newline="")))


def load_excluded():
    return list(csv.DictReader(open(ROOT / "data/excluded.csv", newline="")))


def shape_errors(path):
    """Every line of a CSV must have exactly as many fields as its header."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    return [f"{path.name}:line {i} has {len(r)} fields, header has {len(rows[0])}"
            for i, r in enumerate(rows[1:], 2) if len(r) != len(rows[0])]


def has_url(v):
    v = v.strip().lower()
    return bool(v) and "http" in v and not any(w in v for w in BANNED_SOURCE_WORDS)


def problems(rows):
    bad = []
    for name in ("programs.csv", "excluded.csv"):
        bad += shape_errors(ROOT / "data" / name)
    derived = load_derived()
    for r in rows:
        if r["status"] not in ("paid", "not_yet", "dead"):
            bad.append(f"{r['program']}.status")
            continue
        need = ["status_source"] if r["status"] != "paid" else [
            "allocation_source", "tge_source", "window_source", "unlock_source", "volume_source", "fee_source"]
        if r["status"] == "paid" and (r["tokens_alt_m"] or r["window_alt"] or r["fee_alt_bps"]):
            need.append("alternatives_source")
        for k in need:
            if not has_url(r[k]):
                bad.append(f"{r['program']}.{k} (needs a URL)")
        if r["status"] != "paid":
            continue
        if r["upper_bound"] not in ("yes", "no") or r["volume_incomplete"] not in ("yes", "no"):
            bad.append(f"{r['program']}.upper_bound/volume_incomplete must be yes or no")
        if "assumption" in r["fee_source"].lower() and r["confidence"] != "low":
            bad.append(f"{r['program']}.confidence (assumed fee requires low)")
        d = derived.get(r["program"])
        if not d:
            bad.append(f"{r['program']}: missing from data/derived.csv")
        elif bool(r["window_alt"]) != bool(d["volume_alt_usd_m"]):
            bad.append(f"{r['program']}: window_alt and volume_alt_usd_m disagree (run --derive with the cache)")
    for e in load_excluded():
        if not has_url(e["source"]):
            bad.append(f"excluded:{e['program']}.source (needs a URL)")
        if e["failed_test"] not in FAILED_TESTS:
            bad.append(f"excluded:{e['program']}.failed_test must be one of {FAILED_TESTS}")
        if e["paid_token"] not in ("yes", "no"):
            bad.append(f"excluded:{e['program']}.paid_token must be yes or no")
    return bad


# ---------- computation ----------

def floats(s):
    return [float(x) for x in s.split(";")] if s else []


def cost_pair(fee, maker, cm):
    cheap_fee = maker if maker is not None else fee * cm["cheap"]["venue_fee_multiplier"]
    return (round((fee + cm["slippage_bps"] + cm["base"]["hedge_bps"]) * 100),
            round((cheap_fee + cm["slippage_bps"] + cm["cheap"]["hedge_bps"]) * 100))


def verdict(lo, hi, cost_lo, cost_hi):
    if lo > cost_hi:
        return "yes"
    if hi <= cost_lo:
        return "no"
    return "depends"


def compute(rows):
    cm = json.load(open(ROOT / "data/cost_model.json"))
    derived = load_derived()
    out = []
    for r in rows:
        o = {"program": r["program"], "status": r["status"], "token": r["token"], "tge_date": r["tge_date"],
             "confidence": r["confidence"], "upper_bound": r["upper_bound"]}
        if r["status"] != "paid":
            o.update(usd_per_m_30d=0, verdict_base="no", verdict_cheap="no")
            out.append(o); continue
        d = derived[r["program"]]
        u = float(r["unlocked_by_30d_pct"]) / 100
        tok = float(r["tokens_to_points_m"])
        vol = float(d["volume_usd_m"])
        p0, p30 = float(d["price_first_day_close"]), float(d["price_30d_mean"])
        fee = float(r["taker_fee_bps"])
        maker = float(r["maker_fee_bps"]) if r["maker_fee_bps"] else None
        base, cheap = cost_pair(fee, maker, cm)
        main = tok * u * 1e6 * p30 / vol
        # alternatives
        toks = [tok] + floats(r["tokens_alt_m"])
        vols = [vol] + floats(d["volume_alt_usd_m"])
        prices = [p30, p0] + ([float(d["price_30d_close"])] if d["price_30d_close"] else [])
        vals = [t * u * 1e6 * p / v * side for t, v, p, side in itertools.product(toks, vols, prices, (1.0, 0.5))]
        lo, hi = min(vals), max(vals)
        if r["volume_incomplete"] == "yes":
            lo = 0.0  # missing volume of unknown size: no lower bound
        costs = [cost_pair(f, maker if f == fee else None, cm) for f in [fee] + floats(r["fee_alt_bps"])]
        b_lo, b_hi = min(c[0] for c in costs), max(c[0] for c in costs)
        c_lo, c_hi = min(c[1] for c in costs), max(c[1] for c in costs)
        o.update(tokens_to_points_m=tok, unlocked_by_30d_pct=float(r["unlocked_by_30d_pct"]), volume_usd_m=round(vol),
                 price_first_day_close=p0, first_day=d["first_day"], price_30d_mean=p30,
                 usd_per_m_first_day=round(tok * u * 1e6 * p0 / vol), usd_per_m_30d=round(main),
                 usd_per_m_30d_low=round(lo), usd_per_m_30d_high=round(hi),
                 cost_base_per_m=base, cost_cheap_per_m=cheap, cost_base_range=f"{b_lo}-{b_hi}", cost_cheap_range=f"{c_lo}-{c_hi}",
                 beats_base_as_published=main > base, beats_cheap_as_published=main > cheap,
                 verdict_base=verdict(lo, hi, b_lo, b_hi), verdict_cheap=verdict(lo, hi, c_lo, c_hi),
                 volume_incomplete=r["volume_incomplete"], days_missing_in_window=int(d["days_missing_in_window"]))
        if r["pct_supply"]:
            supply = tok / (float(r["pct_supply"]) / 100)
            o.update(supply_m=round(supply), fdv_30d_usd_m=round(supply * p30))
        out.append(o)
    return out


def fmt(x):
    return f"{x:,.1f}" if x != int(x) else f"{x:,.0f}"


def main_md(out):
    paid = sorted([o for o in out if o["status"] == "paid"], key=lambda o: o["tge_date"])
    L = ["| Program | TGE | Tokens to points (share liquid by day 30) | Volume in points window | Price: first-day close → day-30 mean (USD) | **USD per 1 M, day 30** | Range over declared alternatives | Fee cost per 1 M (base / cheap) | Beats base? | Beats cheap? | Confidence |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for o in paid:
        name = f"**{o['program']}**" if o["upper_bound"] == "yes" else o["program"]
        liq = "" if o["unlocked_by_30d_pct"] == 100 else f" ({o['unlocked_by_30d_pct']:.0f} %)"
        vol = f"{o['volume_usd_m']/1000:,.1f} B" + (" ³" if o["volume_incomplete"] == "yes" else "")
        L.append(f"| {name} | {o['tge_date']} | {fmt(o['tokens_to_points_m'])} M {o['token']}{liq} | {vol} | "
                 f"{o['price_first_day_close']:.4g} → {o['price_30d_mean']:.4g} | **{fmt(o['usd_per_m_30d'])}** | "
                 f"{fmt(o['usd_per_m_30d_low'])}–{fmt(o['usd_per_m_30d_high'])} | {fmt(o['cost_base_per_m'])} / {fmt(o['cost_cheap_per_m'])} | "
                 f"{o['verdict_base']} | {o['verdict_cheap']} | {o['confidence']} |")
    ny = [o["program"] for o in out if o["status"] == "not_yet"]
    dead = [o["program"] for o in out if o["status"] == "dead"]
    L.append(f"| *{len(ny)} programs with no token yet* | — | — | — | — | **0 so far** | — | — | no | no | — |")
    L.append(f"| *{len(dead)} shut down / token cancelled ({', '.join(dead)})* | — | — | — | — | **0** ² | — | — | no | no | — |")
    L += ["", "**Bold** program = the allocation also paid non-traders or non-volume activity (`upper_bound = yes`): an upper bound for a trader.",
          "Range = lowest and highest USD per 1 M over every declared alternative of the row (token count, window, price at day-30 mean, day-30 single close or first-day close, and half for limit 2). "
          "Beats? = `yes` if even the lowest value beats the highest cost alternative, `no` if even the highest does not beat the lowest cost, otherwise `depends`.",
          "² StandX paid a one-time stablecoin airdrop of undisclosed size instead of a token; it is counted as 0.",
          "³ Volume known to be incomplete (see the row's notes): the true figure is lower than shown by an unknown amount, so the range starts at 0."]
    return "\n".join(L)


def summary(out, excluded):
    paid = [o for o in out if o["status"] == "paid"]
    ny = [o for o in out if o["status"] == "not_yet"]
    v = lambda xs: [o["usd_per_m_30d"] for o in xs]
    cnt = lambda key, val: sum(o[key] == val for o in paid)
    dead_tokens = [e["program"] for e in excluded if e["paid_token"] == "yes" and e["failed_test"] != "candidate definition"]
    by_year = {}
    for o in paid:
        b = by_year.setdefault(o["tge_date"][:4], {"n": 0, "base_yes": 0, "base_depends": 0, "cheap_yes": 0, "cheap_depends": 0, "usd_per_m_30d": []})
        b["n"] += 1; b["usd_per_m_30d"].append(o["usd_per_m_30d"])
        b["base_yes"] += o["verdict_base"] == "yes"; b["base_depends"] += o["verdict_base"] == "depends"
        b["cheap_yes"] += o["verdict_cheap"] == "yes"; b["cheap_depends"] += o["verdict_cheap"] == "depends"
    for b in by_year.values():
        b["usd_per_m_30d"].sort()
    s = {
        "programs": len(out), "paid": len(paid), "not_yet": len(ny), "dead": len(out) - len(paid) - len(ny),
        "base_yes": cnt("verdict_base", "yes"), "base_depends": cnt("verdict_base", "depends"), "base_no": cnt("verdict_base", "no"),
        "cheap_yes": cnt("verdict_cheap", "yes"), "cheap_depends": cnt("verdict_cheap", "depends"), "cheap_no": cnt("verdict_cheap", "no"),
        "base_depends_rows": [o["program"] for o in paid if o["verdict_base"] == "depends"],
        "cheap_depends_rows": [o["program"] for o in paid if o["verdict_cheap"] == "depends"],
        "beats_base_as_published": sum(o["beats_base_as_published"] for o in paid),
        "beats_cheap_as_published": sum(o["beats_cheap_as_published"] for o in paid),
        "median_paid_only": st.median(v(paid)),
        "median_paid_plus_excluded_paid_as_0": st.median(v(paid) + [0] * len(dead_tokens)),
        "excluded_paid_counted": dead_tokens,
        "median_excluding_not_yet": st.median(v([o for o in out if o["status"] != "not_yet"])),
        "by_tge_year": dict(sorted(by_year.items())),
    }
    s["facts"] = facts(paid, s)
    return s


def facts(paid, s):
    lo = min(paid, key=lambda o: o["usd_per_m_30d"]); hi = max(paid, key=lambda o: o["usd_per_m_30d"])
    firm = [o for o in paid if o["verdict_base"] == "yes"]
    plain = [o for o in paid if o["upper_bound"] == "no"]
    plain_yes = [o["program"] for o in plain if o["verdict_base"] == "yes"]
    big = sorted([o for o in paid if o["volume_usd_m"] > 200_000], key=lambda o: o["program"])
    big_yes = [o["program"] for o in big if o["verdict_base"] == "yes"]
    under_1000 = sum(o["usd_per_m_30d"] < 1000 for o in paid)
    weak = [o["program"] for o in firm if o["upper_bound"] == "yes" or o["confidence"] == "low"]
    F = [f"Paid airdrops ranged from {fmt(lo['usd_per_m_30d'])} ({lo['program']}) to {fmt(hi['usd_per_m_30d'])} ({hi['program']}) USD per 1 M at day 30; "
         f"{under_1000} of {len(paid)} paid less than 1,000.",
         f"Beat the base fee cost under every declared alternative: {', '.join(o['program'] for o in firm) or 'none'}"
         + (f"; of these, {', '.join(weak)} {'is an upper bound or' if len(weak) == 1 else 'are upper bounds or'} `low` confidence." if weak else "."),
         f"Of the {len(plain)} paid programs whose allocation went to traders only ({', '.join(o['program'] for o in plain)}), "
         f"{len(plain_yes)} beat the base cost under every alternative.",
         f"Of the {len(big)} paid programs with more than 200 B USD of volume in the points window, {len(big_yes)} beat the base cost under every alternative"
         + (f" ({', '.join(big_yes)})." if big_yes else ".")]
    gaps = [f"{o['program']} {o['days_missing_in_window']}" for o in paid if o["days_missing_in_window"]]
    if gaps:
        F.append("Days with no value in the volume series inside the window (counted as zero): " + ", ".join(gaps) + ".")
    for y, b in s["by_tge_year"].items():
        F.append(f"{y}: {b['n']} paid; beat base: {b['base_yes']} yes, {b['base_depends']} depends; beat cheap: {b['cheap_yes']} yes, {b['cheap_depends']} depends.")
    return F


def summary_md(s):
    L = [f"Of {s['programs']} programs in the table, **{s['paid']} have paid**, **{s['not_yet']} have not paid yet** and **{s['dead']} shut down or cancelled their token**. "
         f"{len(s['excluded_paid_counted'])} more candidates paid a token but failed an inclusion test (`data/excluded.csv`).",
         "",
         f"**Headline, with every declared uncertainty:** of the {s['paid']} that paid, between **{s['base_yes']} and {s['base_yes'] + s['base_depends']}** beat the base fee cost "
         f"and between **{s['cheap_yes']} and {s['cheap_yes'] + s['cheap_depends']}** beat the optimistic cheap cost "
         f"(as published: {s['beats_base_as_published']} and {s['beats_cheap_as_published']}). "
         f"The count depends on assumptions for {', '.join(s['base_depends_rows']) or 'none'} (base) and {', '.join(s['cheap_depends_rows']) or 'none'} (cheap). "
         "The counts are fragile; the order of magnitude in each row is the solid part.",
         "",
         "| TGE year | Paid programs | Beat base (yes / depends) | Beat cheap (yes / depends) | USD per 1 M at day 30, sorted |", "|---|---|---|---|---|"]
    for y, b in s["by_tge_year"].items():
        L.append(f"| {y} | {b['n']} | {b['base_yes']} / {b['base_depends']} | {b['cheap_yes']} / {b['cheap_depends']} | {', '.join(fmt(x) for x in b['usd_per_m_30d'])} |")
    L += ["", f"Median USD per 1 M at day 30: {fmt(s['median_paid_only'])} among paid programs; "
              f"{fmt(s['median_paid_plus_excluded_paid_as_0'])} also counting as 0 every excluded candidate that meets the candidate definition and paid a token ({', '.join(s['excluded_paid_counted']) or 'none'}), an extreme lower bound for survivorship; "
              f"{fmt(s['median_excluding_not_yet'])} counting paid and shut-down programs. "
              f"A median that also counts the {s['not_yet']} listed programs without a token as 0 is not given: it depends on how many such programs happen to be listed. "
              "In a sample this small any median moves a lot with one row.", "", "Facts computed from the table:"]
    L += [f"- {x}" for x in s["facts"]]
    return "\n".join(L)


def render(rows, today=False):
    out = compute(rows)
    s = summary(out, load_excluded())
    files = {}
    buf = io.StringIO()
    keys = list(dict.fromkeys(k for o in out for k in o))
    w = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n"); w.writeheader(); w.writerows(out)
    files["tables/usd_per_million.csv"] = buf.getvalue()
    files["tables/summary.json"] = json.dumps(s, indent=1) + "\n"
    block = main_md(out) + "\n\n" + summary_md(s)
    files["tables/main.md"] = block + "\n"
    readme = (ROOT / "README.md").read_text()
    a, b = "<!-- TABLE:START -->", "<!-- TABLE:END -->"
    pre, rest = readme.split(a, 1); _, post = rest.split(b, 1)
    files["README.md"] = f"{pre}{a}\n{block}\n{b}{post}"
    if today:
        L = ["program,price_today,price_today_utc,usd_per_m_today_liquid"]
        for r, o in zip(rows, out):
            if r["status"] != "paid":
                continue
            p = ROOT / "cache/prices" / f"{r['coingecko_id']}.json"
            if not p.exists():
                sys.exit("--today needs cache/prices/: run python3 scripts/fetch_prices.py --current first")
            cur = json.load(open(p)).get("current")
            if cur:
                liquid = o["tokens_to_points_m"] * o["unlocked_by_30d_pct"] / 100
                L.append(f"{o['program']},{cur['price']},{dt.datetime.fromtimestamp(cur['timestamp'], dt.timezone.utc):%Y-%m-%d %H:%M},"
                         f"{round(liquid * 1e6 * cur['price'] / o['volume_usd_m'])}")
        files["tables/today.csv"] = "\n".join(L) + "\n"
    return files


def derive(rows):
    """Update data/derived.csv for every paid row whose raw data is in cache/; keep the other lines."""
    old = load_derived()
    new, updated, kept = [], [], []
    for r in rows:
        if r["status"] != "paid":
            continue
        line = dict(old.get(r["program"], {"program": r["program"]}))
        changed = False
        for fn in (derive_prices, derive_volume):
            try:
                line.update(fn(r)); changed = True
            except FileNotFoundError:
                pass
        missing = [k for k in DERIVED_COLS if k not in line]
        if missing:
            sys.exit(f"--derive: {r['program']} has no raw data in cache/ and no line in data/derived.csv ({', '.join(missing)})")
        (updated if changed else kept).append(r["program"])
        new.append({k: line.get(k, "") for k in DERIVED_COLS})
    with open(ROOT / "data/derived.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=DERIVED_COLS, lineterminator="\n"); w.writeheader(); w.writerows(new)
    print(f"data/derived.csv: updated from cache/ {len(updated)} rows; kept {len(kept)} rows unchanged ({', '.join(kept) or 'none'})")


def main():
    rows = load_rows()
    if "--derive" in sys.argv:
        derive(rows)
    bad = problems(rows)
    if bad:
        print("DATA PROBLEM:", ", ".join(bad)); sys.exit(1)
    files = render(rows, today="--today" in sys.argv)
    stale = [p for p, t in files.items() if p != "tables/today.csv" and (not (ROOT / p).exists() or (ROOT / p).read_text() != t)]
    if "--check" in sys.argv:
        note, cbad = cache_check(rows, load_derived())
        if stale or cbad:
            print("STALE:", ", ".join(stale + cbad)); sys.exit(1)
        n_ass = sum("assumption" in r[k].lower() for r in rows for k in r if k.endswith("_source"))
        print(f"OK: every required source field has a URL ({n_ass} of them are labelled assumptions); "
              f"tables and README match data/; {note}"); return
    for p in stale:
        (ROOT / p).write_text(files[p]); print("wrote", p)
    if "tables/today.csv" in files:
        (ROOT / "tables/today.csv").write_text(files["tables/today.csv"]); print("wrote tables/today.csv")
    print(files["tables/main.md"])


if __name__ == "__main__":
    main()
