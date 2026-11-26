#!/usr/bin/env python3
"""Fetch daily token prices around each airdrop (TGE) from the free DefiLlama coins API.

Writes cache/prices/<coingecko_id>.json with raw [unix_timestamp, price] points
(TGE day .. TGE + 40 days) plus the current price. Standard library only.

    python3 scripts/fetch_prices.py --all      # re-download all paid programs (rewrites cache/prices/)
    python3 scripts/fetch_prices.py --current  # only refresh the "today" price (rewrites cache/prices/)
    python3 scripts/fetch_prices.py --id lighter --tge 2025-12-30   # any token: print first-day close and day-30 mean
"""
import csv, datetime as dt, json, pathlib, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "airdrop-ledger/" + (ROOT / "VERSION").read_text().strip() + " (+open dataset)"}
API = "https://coins.llama.fi"


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def one(cid, tge):
    import re
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_tables as bt
    if not re.fullmatch(r"[a-z0-9-]+", cid):
        sys.exit("--id must be a CoinGecko id like 'lighter'")
    try:
        d = dt.date.fromisoformat(tge)
    except ValueError:
        sys.exit("--tge must be a date like 2025-12-30")
    t0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
    j = get(f"{API}/chart/coingecko:{cid}?start={t0}&span=41&period=1d")
    pts = [[p["timestamp"], p["price"]] for p in j["coins"].get(f"coingecko:{cid}", {}).get("prices", [])]
    if not pts:
        sys.exit(f"no prices for coingecko:{cid} from {tge}")
    try:
        p0, d0 = bt.price_first_day(pts, d)
        p30, n = bt.price_30d(pts, d)
    except ValueError as e:
        sys.exit(f"not enough price points: {e}")
    sym = j["coins"][f"coingecko:{cid}"].get("symbol", "?")
    print(f"token: {sym} (check this is the token you mean)\n"
          f"first_day_close ({d0}): {p0:.6g}\nday30_mean ({n} closes, days 27-33): {p30:.6g}\nsource: {API}/chart/coingecko:{cid}\n"
          f"note: the first point returned is {dt.datetime.fromtimestamp(pts[0][0], dt.timezone.utc):%Y-%m-%d %H:%M} UTC; "
          "if the token traded before --tge, the date may be wrong")


def main():
    known = {"--all", "--current", "--id", "--tge"}
    flags = [x for x in sys.argv[1:] if x.startswith("-")]
    if not flags or any(f not in known for f in flags) or ("--tge" in flags) != ("--id" in flags):
        sys.exit(__doc__)
    if "--id" in sys.argv:
        a = sys.argv
        try:
            return one(a[a.index("--id") + 1], a[a.index("--tge") + 1])
        except (IndexError, ValueError):
            sys.exit("usage: fetch_prices.py --id <coingecko_id> --tge YYYY-MM-DD")
    only_current = "--current" in sys.argv
    rows = list(csv.DictReader(open(ROOT / "data/programs.csv", newline="")))
    paid = [r for r in rows if r["status"] == "paid"]
    ids = ",".join(f"coingecko:{r['coingecko_id']}" for r in paid)
    current = get(f"{API}/prices/current/{ids}")["coins"]
    for r in paid:
        cid = r["coingecko_id"]
        path = ROOT / "cache/prices" / f"{cid}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        old = json.loads(path.read_text()) if path.exists() else {}
        out = {"coingecko_id": cid, "source": f"{API}/chart/coingecko:{cid}", "points": old.get("points", [])}
        if not only_current or not out["points"]:
            d = dt.date.fromisoformat(r["tge_date"])
            t0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
            j = get(f"{API}/chart/coingecko:{cid}?start={t0}&span=41&period=1d")
            pts = j["coins"].get(f"coingecko:{cid}", {}).get("prices", [])
            out["points"] = [[p["timestamp"], p["price"]] for p in pts]
            time.sleep(1)
        c = current.get(f"coingecko:{cid}")
        if c:
            out["current"] = {"timestamp": c["timestamp"], "price": c["price"],
                              "source": f"{API}/prices/current/coingecko:{cid}"}
        path.write_text(json.dumps(out, indent=1) + "\n")
        print(f"{cid:16s} points={len(out['points']):3d} current={out.get('current', {}).get('price')}")


if __name__ == "__main__":
    main()
