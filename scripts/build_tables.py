#!/usr/bin/env python3
"""Rebuild every table in this repo from data/ (standard library only).

    python3 scripts/build_tables.py           # write tables/ and refresh the generated blocks of README.md
    python3 scripts/build_tables.py --check   # exit 1 on a data problem or stale output; writes nothing
    python3 scripts/build_tables.py --derive  # update data/derived.csv for the rows whose raw data is in cache/

Conventions (also in README "Method"):
- Volume: sum of a daily perps volume series over the row's window. Raw series are not in this repo
  (README "Data and terms"); data/derived.csv stores the sums and a SHA-256 of the window slice used.
- Price "first-day close": the DefiLlama coins point nearest to 00:00 UTC of TGE + 1 day (within 6 hours).
- Price "day 30": mean of the daily closes for days TGE+27 .. TGE+33. The single close of day TGE+30
  is kept as an alternative.
- Inclusion: classify() applies the README inclusion rule to every row of data/programs.csv and data/excluded.csv.
- Ranges and verdicts: every input listed in VARIED is varied; everything in NOT_VARIED is not.
"""
import csv, datetime as dt, hashlib, io, itertools, json, math, pathlib, re, statistics as st, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EPOCH = dt.date(1970, 1, 1)
BANNED_SOURCE_WORDS = ("from memory", "not re-read", "todo")
URL = re.compile(r"https?://[^\s;,]+\.[^\s;,]+")
DERIVED_COLS = ["program", "volume_usd_m", "volume_alt_usd_m", "days_missing_in_window", "window_slice_sha256", "price_first_day_close",
                "first_day", "price_30d_mean", "price_30d_close", "closes_in_30d_mean", "prices_sha256"]
STATUSES = ("paid", "not_yet", "dead", "paid_unknown")
# Every host cited in a source field must be in one of these two lists (--check fails otherwise). A field whose URLs are
# all on SECONDARY_HOSTS must start with "secondary:" (or "assumption:"). web.archive.org counts as the archived host.
# defillama.com is cited only as the volume data's origin and counts as neither.
OFFICIAL_HOSTS = {"aark-digital.gitbook.io", "docs.aevo.xyz", "docs.asterdex.com", "docs.avantisfi.com", "docs.drift.trade",
                  "docs.synfutures.com", "edgex-1.gitbook.io", "grvt.gitbook.io", "hyperliquid.gitbook.io", "www.parcl.co",
                  "docs.lighter.xyz", "docs.paradex.trade", "docs.vooi.io", "help.grvt.io", "orderly.network", "learn.bluefin.io",
                  "logxtrade.substack.com", "www.derive.xyz", "www.drift.trade"}
SECONDARY_HOSTS = {"airdrops.io", "bitrss.com", "chainwire.org", "chaoslabs.xyz", "coinspeaker.com", "crypto.news", "cryptoast.fr",
                   "cryptobriefing.com", "decrypt.co", "dropstab.com", "forklog.com", "phemex.com", "prnewswire.co.uk", "www.binance.com",
                   "www.bitget.com", "www.coindesk.com", "www.coingecko.com", "www.coinperps.com", "www.kucoin.com", "www.rootdata.com",
                   "www.theblock.co", "www.dlnews.com"}
DATA_HOSTS = {"defillama.com"}
TESTS = ("allocation source", "TGE source", "price series", "volume series")
FIRST_DAY_TOLERANCE_H = 6
DAY30 = (27, 33)

# What the ranges and verdicts vary (id, sentence). README "Known limits" tags each limit with one of these ids
# or with "not varied"; tests/test_claims.py checks that each id below is applied to every row it concerns.
VARIED = [
    ("tokens", "the token count, where a source gives another (`tokens_alt_m`)"),
    ("window", "the points window, where a source gives another (`window_alt`)"),
    ("price", "the price at the day-30 mean, the single day-30 close and the first-day close"),
    ("side", "half of every value, for volume counted once while both sides earned points (limit 2)"),
    ("mixed", "for an allocation that also paid non-traders (`upper_bound = yes`), a lowest value at the sourced minimum trader share (`trader_share_min`), or 0 where none is sourced"),
    ("incomplete", "a lowest value of 0 where the volume is known to be incomplete or has days missing in the window"),
    ("unlock", "an unlocked share of 0 to 100 % where the unlock is labelled `assumption`"),
    ("fee", "the venue fee: other sourced fees (`fee_alt_bps`), and 0 to 2x for a fee labelled `assumption`"),
    ("maker", "0 to 2x the 40 % maker stand-in where no maker fee is sourced"),
    ("slippage", "slippage, an assumption: 0 to 2x"),
    ("hedge", "the hedge venue and fee: Hyperliquid's sourced schedules and a zero-fee venue, and the hedge spread, an assumption, 0 to 2x"),
]
NOT_VARIED = [
    ("volume_read", "a wrong volume sum: the sums cannot be re-checked without DefiLlama's paid API or permission (limit 1)"),
    ("other_recipients", "other recipients where no source shows them: `upper_bound = no` means none was found, not that there were none"),
    ("wash", "inflated (wash-traded) volume, which lowers every value by an unknown amount"),
    ("proportionality", "how points were weighted: the figure is an average per million, not what one farmer received"),
    ("secondary", "values from secondary pages, which are used as stated (`secondary:` in the source field)"),
    ("costs_beyond_fees", "funding, capital, bridging, liquidation, platform risk and market impact when selling"),
    ("later_prices", "prices after day 33"),
    ("selection", "candidates not in the lists"),
]


# ---------- prices and volume (from the local cache) ----------

def close_of(points, day):
    """Price of the point nearest to 00:00 UTC of day+1 (i.e. the close of `day`), within 6 hours."""
    target = (day - EPOCH).days + 1
    best = min(points, key=lambda p: abs(p[0] / 86400 - target))
    return best[1] if abs(best[0] / 86400 - target) <= FIRST_DAY_TOLERANCE_H / 24 else None


def price_first_day(points, tge):
    for k in range(0, 4):  # first close on or after TGE (some tokens list a day late)
        p = close_of(points, tge + dt.timedelta(days=k))
        if p is not None:
            return p, tge + dt.timedelta(days=k)
    raise ValueError("no first-day price")


def price_30d(points, tge):
    vals = [close_of(points, tge + dt.timedelta(days=d)) for d in range(DAY30[0], DAY30[1] + 1)]
    vals = [v for v in vals if v is not None]
    if len(vals) < 4:
        raise ValueError("fewer than 4 closes around day 30")
    return sum(vals) / len(vals), len(vals)


def read_series(slug):
    path = ROOT / "cache/volume" / f"{slug}.csv"
    if not path.exists():
        raise FileNotFoundError(f"cache/volume/{slug}.csv is missing (see README 'Data and terms')")
    out = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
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
    with open(path) as f:
        pts = json.load(f)["points"]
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
    if not p.exists():
        return {}
    with open(p, newline="") as f:
        return {r["program"]: r for r in csv.DictReader(f)}


def cache_check(rows, derived):
    """Compare data/derived.csv with whatever raw data is in the local cache/."""
    np_, nv, bad = 0, 0, []
    for r in rows:
        if r["status"] != "paid":
            continue
        d = derived.get(r["program"], {})
        for kind, fn in (("prices", derive_prices), ("volume", derive_volume)):
            try:
                got = fn(r)
            except FileNotFoundError:
                continue
            if kind == "prices":
                np_ += 1
            else:
                nv += 1
            if any(got[k] != d.get(k) for k in got):
                bad.append(f"{r['program']}: {kind} in cache/ differ from data/derived.csv")
    n = sum(r["status"] == "paid" for r in rows)
    if np_ == 0 and nv == 0:
        note = f"no local cache/, so none of the {n} paid rows was re-derived from raw data"
    else:
        note = f"re-derived from local cache/: prices for {np_} and volumes for {nv} of {n} paid rows" + ("" if bad else ", all matched")
    return note, bad


# ---------- loading and validation ----------

def _read(name):
    with open(ROOT / "data" / name, newline="") as f:
        return list(csv.DictReader(f))


def load_rows():
    return _read("programs.csv")


def load_excluded():
    return _read("excluded.csv")


def load_not_evaluated():
    return _read("not_evaluated.csv")


def shape_errors(path):
    """Every line of a CSV must have exactly as many fields as its header."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    return [f"{path.name}:line {i} has {len(r)} fields, header has {len(rows[0])}"
            for i, r in enumerate(rows[1:], 2) if len(r) != len(rows[0])]


def has_url(v):
    v = v.strip()
    return bool(URL.search(v)) and not any(w in v.lower() for w in BANNED_SOURCE_WORDS)


def label(v):
    """'assumption', 'secondary' or '' from the start of a source field."""
    v = v.strip().lower()
    for k in ("assumption", "secondary"):
        if v.startswith(k + ":"):
            return k
    return ""


def hosts(v):
    """Hosts of the URLs in a field; an archived page counts as the host it archives."""
    out = []
    for m in re.finditer(r"https?://(?:web\.archive\.org/web/\d+/https?://)?([^/\s;,]+)", v):
        out.append(m.group(1).lower())
    return out


def source_problems(where, field, v):
    hs = hosts(v)
    bad = [f"{where}.{field}: host {h} is in neither OFFICIAL_HOSTS nor SECONDARY_HOSTS" for h in hs
           if h not in OFFICIAL_HOSTS | SECONDARY_HOSTS | DATA_HOSTS]
    fact = [h for h in hs if h not in DATA_HOSTS]
    if fact and all(h in SECONDARY_HOSTS for h in fact) and not label(v):
        bad.append(f"{where}.{field}: every URL is a press or aggregator page, so it must start with 'secondary:'")
    return bad


def is_date(v):
    try:
        dt.date.fromisoformat(v)
        return True
    except ValueError:
        return False


def evidence(r, derived):
    """The facts the inclusion rule looks at, for a row of either file."""
    if "status" in r:  # data/programs.csv
        reward = {"paid": "new_token", "not_yet": "none_yet", "dead": "cancelled", "paid_unknown": "cancelled"}.get(r["status"], "")
        d = derived.get(r["program"], {})
        price = "yes" if d.get("price_30d_mean") else "no"
    else:
        reward, price = r["reward"], r["price_series"]
    vol = "yes" if derived.get(r["program"], {}).get("volume_usd_m") else r.get("volume_series", "none")
    return {"product": r["product"], "reward": reward, "volume_criterion": r["volume_criterion"],
            "allocation_source": r["allocation_source"], "tge_date": r["tge_date"], "tge_source": r["tge_source"],
            "price_series": price, "volume_series": vol}


def _test(value_ok, v):
    if value_ok:
        return "pass"
    return "fail" if v.strip().lower() in ("none", "no") else "unchecked"


def classify(e):
    """README inclusion rule. Returns (place, failed tests, unchecked tests).
    place: 'not a candidate', 'not_yet', 'dead', 'table' or 'excluded'."""
    why = [w for w, bad in (("not a perp DEX", e["product"] != "perp_dex"), ("rewards in an existing token", e["reward"] == "existing_token"),
                            ("a source says points did not come from trading", e["volume_criterion"] == "stated_not")) if bad]
    if why:
        return "not a candidate", ["candidate definition: " + "; ".join(why)], []
    if e["reward"] == "none_yet":
        return "not_yet", [], []
    if e["reward"] == "cancelled":
        return "dead", [], []
    res = {"allocation source": _test(has_url(e["allocation_source"]), e["allocation_source"]),
           "TGE source": _test(is_date(e["tge_date"]) and has_url(e["tge_source"]), e["tge_source"]),
           "price series": _test(e["price_series"] == "yes", e["price_series"]),
           "volume series": _test(e["volume_series"] == "yes", e["volume_series"])}
    failed = [t for t in TESTS if res[t] == "fail"]
    unchecked = [t for t in TESTS if res[t] == "unchecked"]
    return ("table" if not failed and not unchecked else "excluded"), failed, unchecked


def problems(rows, excluded=None, not_evaluated=None, derived=None):
    bad = []
    for name in ("programs.csv", "excluded.csv", "not_evaluated.csv", "derived.csv"):
        bad += shape_errors(ROOT / "data" / name)
    derived = load_derived() if derived is None else derived
    excluded = load_excluded() if excluded is None else excluded
    not_evaluated = load_not_evaluated() if not_evaluated is None else not_evaluated
    names = [r["program"] for r in rows] + [e["program"] for e in excluded] + [n["program"] for n in not_evaluated]
    bad += [f"{n}: listed twice" for n in sorted({n for n in names if names.count(n) > 1})]
    for r in rows:
        if r["status"] not in STATUSES:
            bad.append(f"{r['program']}.status must be one of {STATUSES}")
            continue
        if r["product"] not in ("perp_dex", "broader", "other") or r["volume_criterion"] not in ("stated", "not_stated", "stated_not"):
            bad.append(f"{r['program']}.product/volume_criterion")
            continue
        place = classify(evidence(r, derived))[0]
        want = {"paid": "table", "not_yet": "not_yet", "dead": "dead", "paid_unknown": "dead"}[r["status"]]
        if place != want:
            bad.append(f"{r['program']}: the inclusion rule places it as '{place}', the row says '{r['status']}'")
        need = ["status_source"] if r["status"] != "paid" else [
            "allocation_source", "tge_source", "window_source", "unlock_source", "volume_source", "fee_source"]
        if r["status"] == "paid" and (r["tokens_alt_m"] or r["window_alt"] or r["fee_alt_bps"]):
            need.append("alternatives_source")
        if r["status"] == "paid" and r["trader_share_min"]:
            need.append("trader_share_source")
        for k in need:
            if not has_url(r[k]):
                bad.append(f"{r['program']}.{k} (needs a URL)")
        for k in r:
            if k.endswith("_source"):
                bad += source_problems(r["program"], k, r[k])
        if r["status"] == "paid" and r["confidence"] == "high" and any(label(r[k]) for k in need):
            bad.append(f"{r['program']}.confidence: high needs every required source official and stated")
        if r["status"] != "paid":
            continue
        try:
            nums = {k: float(r[k]) for k in ("tokens_to_points_m", "unlocked_by_30d_pct", "taker_fee_bps")}
            alts = floats(r["tokens_alt_m"]) + floats(r["fee_alt_bps"]) + ([float(r["maker_fee_bps"])] if r["maker_fee_bps"] else [])
        except ValueError:
            bad.append(f"{r['program']}: a numeric field is not a number"); continue
        if not (nums["tokens_to_points_m"] > 0 and 0 < nums["unlocked_by_30d_pct"] <= 100 and nums["taker_fee_bps"] >= 0
                and all(math.isfinite(x) for x in list(nums.values()) + alts) and all(x > 0 for x in floats(r["tokens_alt_m"]))
                and all(x >= 0 for x in floats(r["fee_alt_bps"]) + alts)):
            bad.append(f"{r['program']}: tokens must be > 0, unlock in (0, 100], fees >= 0, all finite")
        if not (label(r["fee_source"]) == "assumption" or "web.archive.org" in r["fee_source"]):
            bad.append(f"{r['program']}.fee_source: a fee from a current, undated page must be labelled 'assumption:' (README limit on fees)")
        if r["upper_bound"] not in ("yes", "no") or r["volume_incomplete"] not in ("yes", "no"):
            bad.append(f"{r['program']}.upper_bound/volume_incomplete must be yes or no")
        if r["trader_share_min"] and (r["upper_bound"] != "yes" or not 0 < float(r["trader_share_min"]) <= 1):
            bad.append(f"{r['program']}.trader_share_min needs upper_bound = yes and a value in (0, 1]")
        if label(r["fee_source"]) == "assumption" and r["confidence"] != "low":
            bad.append(f"{r['program']}.confidence (assumed fee requires low)")
        for w in [r["window"]] + [x for alt in r["window_alt"].split("|") if alt for x in alt.split(";")]:
            a, _, b = w.partition("..")
            if not (is_date(a) and is_date(b) and a <= b < r["tge_date"]):
                bad.append(f"{r['program']}: window {w} must be two dates ending before the TGE")
        d = derived.get(r["program"])
        if not d:
            bad.append(f"{r['program']}: missing from data/derived.csv")
        elif len([x for x in r["window_alt"].split("|") if x]) != len(floats(d["volume_alt_usd_m"])):
            bad.append(f"{r['program']}: each window_alt needs its own sum in volume_alt_usd_m (run --derive with the cache)")
    for e in excluded:
        if not has_url(e["source"]):
            bad.append(f"excluded:{e['program']}.source (needs a URL)")
        for k in ("allocation_source", "tge_source", "source"):
            bad += source_problems("excluded:" + e["program"], k, e[k])
        if (e["reward"] not in ("new_token", "existing_token", "none_yet") or e["price_series"] not in ("yes", "no", "unchecked")
                or e["volume_series"] not in ("none", "unchecked")):
            bad.append(f"excluded:{e['program']}.reward/price_series")
            continue
        if classify(evidence(e, derived))[0] == "table":
            bad.append(f"excluded:{e['program']}: passes every inclusion test, so it belongs in data/programs.csv")
    return bad


# ---------- computation ----------

def floats(s):
    return [float(x) for x in s.split(";")] if s else []


def _span(c):
    """Point value and the values the ranges use for one cost-model component."""
    v = c["value"]
    return v, ([0.0, 2 * v] if c.get("assumption") else []) + c.get("alternatives", []) + [v]


def costs(r, cm):
    """Point base and cheap cost, and (lo, hi) of each over every varied cost input. USD per 1 M."""
    fee = float(r["taker_fee_bps"])
    maker = float(r["maker_fee_bps"]) if r["maker_fee_bps"] else None
    assumed = label(r["fee_source"]) == "assumption"
    slip, slips = _span(cm["slippage"])
    hb, hbs = _span(cm["base"]["hedge_fee"]); sp, sps = _span(cm["base"]["hedge_spread"])
    hc, hcs = _span(cm["cheap"]["hedge_fee"]); mk, mks = _span(cm["cheap"]["venue_maker_standin"])
    point_base = round((fee + slip + hb + sp) * 100)
    point_cheap = round(((maker if maker is not None else mk * fee) + slip + hc) * 100)
    fees = [fee] + floats(r["fee_alt_bps"]) + ([0.0, 2 * fee] if assumed else [])
    base_vals, cheap_vals = [], []
    for f in fees:
        own_maker = maker if (maker is not None and f == fee) else None
        if own_maker is not None:
            makers = [own_maker] + ([0.0, 2 * own_maker] if assumed else [])
        else:
            makers = [m * f for m in mks]
        base_vals += [(f + s + h + q) * 100 for s, h, q in itertools.product(slips, hbs, sps)]
        cheap_vals += [(m + s + h) * 100 for m, s, h in itertools.product(makers, slips, hcs)]
    return point_base, point_cheap, (round(min(base_vals)), round(max(base_vals))), (round(min(cheap_vals)), round(max(cheap_vals)))


def values(r, d):
    """Point USD per 1 M at day 30 and (lo, hi) over every varied value input."""
    u = float(r["unlocked_by_30d_pct"]) / 100
    tok = float(r["tokens_to_points_m"])
    vol = float(d["volume_usd_m"])
    p0, p30 = float(d["price_first_day_close"]), float(d["price_30d_mean"])
    main = tok * u * 1e6 * p30 / vol
    toks = [tok] + floats(r["tokens_alt_m"])
    vols = [vol] + floats(d["volume_alt_usd_m"])
    prices = [p30, p0] + ([float(d["price_30d_close"])] if d["price_30d_close"] else [])
    unlocks = [u] + ([0.0, 1.0] if label(r["unlock_source"]) == "assumption" else [])
    shares = [1.0] + ([float(r["trader_share_min"] or 0)] if r["upper_bound"] == "yes" else [])
    vals = [t * x * 1e6 * p / v * side * sh
            for t, v, p, side, x, sh in itertools.product(toks, vols, prices, (1.0, 0.5), unlocks, shares)]
    lo, hi = min(vals), max(vals)
    if r["volume_incomplete"] == "yes" or int(d["days_missing_in_window"] or 0) > 0:
        lo = 0.0
    return main, lo, hi


def verdict(lo, hi, cost_lo, cost_hi):
    if lo > cost_hi:
        return "yes"
    if hi <= cost_lo:
        return "no"
    return "can't tell"


def compute(rows, cm=None, derived=None):
    cm = cm or json.loads((ROOT / "data/cost_model.json").read_text())
    derived = load_derived() if derived is None else derived
    out = []
    for r in rows:
        o = {"program": r["program"], "status": r["status"], "token": r["token"], "tge_date": r["tge_date"],
             "confidence": r["confidence"], "upper_bound": r["upper_bound"]}
        if r["status"] != "paid":
            v = {"not_yet": "not yet", "dead": "no", "paid_unknown": "can't tell"}[r["status"]]
            o.update(usd_per_m_30d=0 if r["status"] == "dead" else "", verdict_base=v, verdict_cheap=v)
            out.append(o); continue
        d = derived[r["program"]]
        main, lo, hi = values(r, d)
        base, cheap, (b_lo, b_hi), (c_lo, c_hi) = costs(r, cm)
        u = float(r["unlocked_by_30d_pct"]) / 100
        tok, vol, p0 = float(r["tokens_to_points_m"]), float(d["volume_usd_m"]), float(d["price_first_day_close"])
        o.update(tokens_to_points_m=tok, unlocked_by_30d_pct=float(r["unlocked_by_30d_pct"]), volume_usd_m=round(vol),
                 price_first_day_close=p0, first_day=d["first_day"], price_30d_mean=float(d["price_30d_mean"]),
                 usd_per_m_first_day=round(tok * u * 1e6 * p0 / vol), usd_per_m_30d=round(main),
                 usd_per_m_30d_low=round(lo), usd_per_m_30d_high=round(hi),
                 cost_base_per_m=base, cost_cheap_per_m=cheap, cost_base_low=b_lo, cost_base_high=b_hi,
                 cost_cheap_low=c_lo, cost_cheap_high=c_hi,
                 beats_base_as_published=main > base, beats_cheap_as_published=main > cheap,
                 verdict_base=verdict(lo, hi, b_lo, b_hi), verdict_cheap=verdict(lo, hi, c_lo, c_hi),
                 volume_incomplete=r["volume_incomplete"], days_missing_in_window=int(d["days_missing_in_window"]),
                 volume_criterion=r["volume_criterion"])
        if r["pct_supply"]:
            supply = tok / (float(r["pct_supply"]) / 100)
            o.update(supply_m=round(supply), fdv_30d_usd_m=round(supply * float(d["price_30d_mean"])))
        out.append(o)
    return out


def fmt(x):
    return f"{x:,.1f}" if x != int(x) else f"{x:,.0f}"


def main_md(out):
    paid = sorted([o for o in out if o["status"] == "paid"], key=lambda o: o["tge_date"])
    L = ["| Program | TGE | Tokens to points (share liquid by day 30) | Volume in points window | Price: first-day close → day-30 mean (USD) | **USD per 1 M, day 30** | Range | Fee cost per 1 M, base: point (range) | Fee cost per 1 M, cheap: point (range) | Beats base? | Beats cheap? | Confidence |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for o in paid:
        name = f"**{o['program']}**" if o["upper_bound"] == "yes" else o["program"]
        liq = "" if o["unlocked_by_30d_pct"] == 100 else f" ({o['unlocked_by_30d_pct']:.0f} %)"
        vol = f"{o['volume_usd_m']/1000:,.1f} B" + (" ³" if o["volume_incomplete"] == "yes" or o["days_missing_in_window"] else "")
        L.append(f"| {name} | {o['tge_date']} | {fmt(o['tokens_to_points_m'])} M {o['token']}{liq} | {vol} | "
                 f"{o['price_first_day_close']:.4g} → {o['price_30d_mean']:.4g} | **{fmt(o['usd_per_m_30d'])}** | "
                 f"{fmt(o['usd_per_m_30d_low'])}–{fmt(o['usd_per_m_30d_high'])} | "
                 f"{fmt(o['cost_base_per_m'])} ({fmt(o['cost_base_low'])}–{fmt(o['cost_base_high'])}) | "
                 f"{fmt(o['cost_cheap_per_m'])} ({fmt(o['cost_cheap_low'])}–{fmt(o['cost_cheap_high'])}) | "
                 f"{o['verdict_base']} | {o['verdict_cheap']} | {o['confidence']} |")
    for status, text, val in (("not_yet", "with no token yet", "**0 so far**"), ("dead", "shut down or cancelled with no payout", "**0**"),
                              ("paid_unknown", "cancelled the token and paid something of undisclosed size", "unknown")):
        names = [o["program"] for o in out if o["status"] == status]
        if names:
            verdict_text = {"not_yet": "not yet", "dead": "no", "paid_unknown": "can't tell"}[status]
            L.append(f"| *{len(names)} {text}: {', '.join(names)}* | — | — | — | — | {val} | — | — | — | {verdict_text} | {verdict_text} | — |")
    L += ["", "**Bold** program = a source shows the allocation also paid non-traders or non-volume activity (`upper_bound = yes`).",
          "Range = lowest and highest USD per 1 M over every combination of the inputs listed under \"What the ranges vary\". "
          "Beats? = `yes` if the lowest value is above the highest cost, `no` if the highest value is at or below the lowest cost, otherwise `can't tell`.",
          "³ Volume known to be incomplete or with days missing in the window (see the row's notes): the range starts at 0."]
    return "\n".join(L)


def summary(out, excluded, not_evaluated, rows, derived):
    paid = [o for o in out if o["status"] == "paid"]
    v = lambda xs: [o["usd_per_m_30d"] for o in xs]
    cnt = lambda key, val: sum(o[key] == val for o in paid)
    ex = []
    for e in excluded:
        place, failed, unchecked = classify(evidence(e, derived))
        ex.append({"program": e["program"], "reward": e["reward"], "place": place, "failed": failed, "unchecked": unchecked})
    def weakest(key, lo_key, hi_key):
        ys = [o for o in paid if o[key] == "yes"]
        if not ys:
            return None
        w = min(ys, key=lambda o: o["usd_per_m_30d_low"] / o[hi_key])
        return {"program": w["program"], "lowest_value": w["usd_per_m_30d_low"], "highest_cost": w[hi_key]}
    s = {
        "programs": len(out), "paid": len(paid),
        "not_yet": sum(o["status"] == "not_yet" for o in out), "dead": sum(o["status"] == "dead" for o in out),
        "paid_unknown": sum(o["status"] == "paid_unknown" for o in out),
        "base_yes": cnt("verdict_base", "yes"), "base_cant_tell": cnt("verdict_base", "can't tell"), "base_no": cnt("verdict_base", "no"),
        "cheap_yes": cnt("verdict_cheap", "yes"), "cheap_cant_tell": cnt("verdict_cheap", "can't tell"), "cheap_no": cnt("verdict_cheap", "no"),
        "base_yes_rows": [o["program"] for o in paid if o["verdict_base"] == "yes"],
        "cheap_yes_rows": [o["program"] for o in paid if o["verdict_cheap"] == "yes"],
        "weakest_base_yes": weakest("verdict_base", "usd_per_m_30d_low", "cost_base_high"),
        "weakest_cheap_yes": weakest("verdict_cheap", "usd_per_m_30d_low", "cost_cheap_high"),
        "beats_base_as_published": sum(o["beats_base_as_published"] for o in paid),
        "beats_cheap_as_published": sum(o["beats_cheap_as_published"] for o in paid),
        "median_paid_only": st.median(v(paid)),
        "median_paid_and_dead_as_0": st.median(v(paid) + [0] * sum(o["status"] == "dead" for o in out)),
        "volume_sums": sum(bool(derived.get(o["program"], {}).get("volume_usd_m")) for o in paid),
        "volume_criterion_not_stated": [o["program"] for o in paid if o["volume_criterion"] == "not_stated"],
        "excluded": ex,
        "excluded_new_token": [x["program"] for x in ex if x["place"] == "excluded"],
        "excluded_new_token_failing_volume": [x["program"] for x in ex if x["place"] == "excluded" and "volume series" in x["failed"]],
        "excluded_new_token_volume_unchecked": [x["program"] for x in ex if x["place"] == "excluded" and "volume series" in x["unchecked"]],
        "not_a_candidate": [x["program"] for x in ex if x["place"] == "not a candidate"],
        "not_evaluated": [n["program"] for n in not_evaluated],
        "varied": [k for k, _ in VARIED], "not_varied": [k for k, _ in NOT_VARIED],
    }
    s["facts"] = facts(paid, s)
    return s


def facts(paid, s):
    lo = min(paid, key=lambda o: o["usd_per_m_30d"]); hi = max(paid, key=lambda o: o["usd_per_m_30d"])
    under_1000 = sum(o["usd_per_m_30d"] < 1000 for o in paid)
    F = [f"Paid airdrops ranged from {fmt(lo['usd_per_m_30d'])} ({lo['program']}) to {fmt(hi['usd_per_m_30d'])} ({hi['program']}) USD per 1 M at day 30; "
         f"{under_1000} of {len(paid)} paid less than 1,000.",
         f"For {len(s['volume_criterion_not_stated'])} of {len(paid)} paid rows no loaded page states that points were earned by trading volume "
         f"({', '.join(s['volume_criterion_not_stated'])}); their figure is per million of volume all the same."]
    gaps = [f"{o['program']} {o['days_missing_in_window']}" for o in paid if o["days_missing_in_window"]]
    if gaps:
        F.append("Days with no value in the volume series inside the window (counted as zero; the range starts at 0): " + ", ".join(gaps) + ".")
    return F


def headline(s):
    def part(k, name):
        w = s[f"weakest_{k}_yes"]
        rows = s[f"{k}_yes_rows"]
        txt = (f"**{s[k + '_yes']}** beat the {name} at every combination ({', '.join(rows)})" if rows else f"**none** beat the {name} at every combination")
        txt += f", **{s[k + '_no']}** did not beat it at any, and for **{s[k + '_cant_tell']}** the data can't tell"
        if w:
            txt += f" (the weakest yes: {w['program']}, lowest value {fmt(w['lowest_value'])} against a highest cost of {fmt(w['highest_cost'])})"
        return txt
    return (f"**Headline:** of the {s['paid']} programs that paid, {part('base', 'base fee cost')}. "
            f"Against the optimistic cheap cost: {part('cheap', 'cheap cost')}. "
            f"With every input at its point value, as published: {s['beats_base_as_published']} and {s['beats_cheap_as_published']}. "
            "The point counts are not a finding; the yes and no rows are.")


def summary_md(s):
    L = [f"Of the {s['programs']} programs in `data/programs.csv`, **{s['paid']} have paid**, **{s['not_yet']} have not paid yet**, "
         f"**{s['dead']} shut down or cancelled with no payout** and **{s['paid_unknown']} paid something of undisclosed size**.", "",
         headline(s), "",
         "What the ranges vary:"]
    L += [f"- `{k}`: {t}." for k, t in VARIED]
    L += ["", "What they do not vary:"]
    L += [f"- `{k}`: {t}." for k, t in NOT_VARIED]
    L += ["", f"Median USD per 1 M at day 30: {fmt(s['median_paid_only'])} among the {s['paid']} paid programs; "
              f"{fmt(s['median_paid_and_dead_as_0'])} also counting the {s['dead']} shut-down programs as 0. "
              f"The {len(s['excluded_new_token'])} excluded candidates that paid a new token have no figure here and are in neither median. "
              "In a sample this small any median moves a lot with one row.", "",
          f"Every non-zero figure divides by one of {s['volume_sums']} volume sums that a reader cannot re-check without DefiLlama's paid API or its permission (limit 1).",
          "", "Facts computed from the table:"]
    L += [f"- {x}" for x in s["facts"]]
    return "\n".join(L)


def excluded_md(s):
    L = ["| Candidate | Reward | Place under the rule | Tests failed | Tests not checked |", "|---|---|---|---|---|"]
    for x in s["excluded"]:
        L.append(f"| {x['program']} | {x['reward'].replace('_', ' ')} | {x['place']} | {', '.join(x['failed']) or '—'} | {', '.join(x['unchecked']) or '—'} |")
    n, f, u = len(s["excluded_new_token"]), len(s["excluded_new_token_failing_volume"]), len(s["excluded_new_token_volume_unchecked"])
    L += ["", f"Of the {n} excluded candidates with a new token, {f} fail the volume series test (a search found no series this repo may use) "
              f"and for {u} it was not checked. The test passes only with a sum in `data/derived.csv`, which needs one of the series read on 2026-11-25 "
              "or a venue's own public data: it is a property of this repo's data access, not of the programme.",
          f"Named in review and not evaluated ({len(s['not_evaluated'])}): {', '.join(s['not_evaluated'])} (`data/not_evaluated.csv`). The lists are not a census."]
    return "\n".join(L)


def render(rows, derived=None, excluded=None):
    derived = load_derived() if derived is None else derived
    out = compute(rows, derived=derived)
    s = summary(out, load_excluded() if excluded is None else excluded, load_not_evaluated(), rows, derived)
    files = {}
    buf = io.StringIO()
    keys = list(dict.fromkeys(k for o in out for k in o))
    w = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n"); w.writeheader(); w.writerows(out)
    files["tables/usd_per_million.csv"] = buf.getvalue()
    files["tables/summary.json"] = json.dumps(s, indent=1) + "\n"
    blocks = {"TABLE": main_md(out) + "\n\n" + summary_md(s), "EXCLUDED": excluded_md(s)}
    files["tables/main.md"] = blocks["TABLE"] + "\n\n" + blocks["EXCLUDED"] + "\n"
    readme = (ROOT / "README.md").read_text()
    for name, text in blocks.items():
        a, b = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
        pre, rest = readme.split(a, 1); _, post = rest.split(b, 1)
        readme = f"{pre}{a}\n{text}\n{b}{post}"
    files["README.md"] = readme
    return files


def derive(rows):
    """Update data/derived.csv for every paid row whose raw data is in cache/; keep the other lines."""
    old = load_derived()
    new, updated, kept = [], [], []
    for r in rows:
        if r["status"] != "paid":
            continue
        line = dict(old.get(r["program"], {"program": r["program"]}))
        got = []
        for kind, fn in (("prices", derive_prices), ("volume", derive_volume)):
            try:
                line.update(fn(r)); got.append(kind)
            except FileNotFoundError:
                pass
        missing = [k for k in DERIVED_COLS if k not in line]
        if missing:
            sys.exit(f"--derive: {r['program']} has no raw data in cache/ and no line in data/derived.csv ({', '.join(missing)})")
        (updated if got else kept).append(f"{r['program']} ({' and '.join(got)})" if got else r["program"])
        new.append({k: line.get(k, "") for k in DERIVED_COLS})
    with open(ROOT / "data/derived.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=DERIVED_COLS, lineterminator="\n"); w.writeheader(); w.writerows(new)
    print(f"data/derived.csv: re-derived from cache/: {', '.join(updated) or 'none'}; kept unchanged: {', '.join(kept) or 'none'}")


def main():
    args = sys.argv[1:]
    if any(a not in ("--check", "--derive") for a in args) or len(args) > 1:
        sys.exit(__doc__)
    rows = load_rows()
    if "--derive" in args:
        derive(rows)
    bad = problems(rows)
    if bad:
        print("DATA PROBLEM:", "; ".join(bad)); sys.exit(1)
    files = render(rows)
    stale = [p for p, t in files.items() if not (ROOT / p).exists() or (ROOT / p).read_text() != t]
    if "--check" in args:
        note, cbad = cache_check(rows, load_derived())
        if stale or cbad:
            print("STALE:", ", ".join(stale + cbad)); sys.exit(1)
        n_lab = {k: sum(label(r[c]) == k for r in rows for c in r if c.endswith("_source")) for k in ("assumption", "secondary")}
        print(f"OK: every required source field has a URL ({n_lab['assumption']} labelled assumption, {n_lab['secondary']} labelled secondary); "
              f"every row of data/programs.csv and data/excluded.csv is where the inclusion rule puts it; tables and README match data/; {note}")
        return
    for p in stale:
        (ROOT / p).write_text(files[p]); print("wrote", p)
    print(files["tables/main.md"])


if __name__ == "__main__":
    main()
