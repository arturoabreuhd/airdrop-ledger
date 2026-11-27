#!/usr/bin/env python3
"""USD paid per 1 M USD of volume for one points program, compared with the fee cost
of generating that volume. Standard library only.

Known airdrop (illustrative numbers: Lighter's row in data/programs.csv):
    python3 scripts/usd_per_million.py --tokens-m 250 --price 1.719 --volume-m 1307421 --taker-fee-bps 0

Program with no token yet (invented example: 30 % of 1,000 M tokens to points,
8 M points so far, 200,000 per week, 20,000 M USD traded in the last 30 days):
    python3 scripts/usd_per_million.py --points-share 0.30 --supply-m 1000 --points-so-far 8e6 \
        --points-per-week 200000 --volume-30d-m 20000 --taker-fee-bps 2 --weeks-to-tge 26

All money in USD; *_m arguments are in millions.
"""
import argparse, json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_tables as bt  # noqa: E402  (same cost model and verdict rule as the tables)


def cost_per_m(fee_bps, cm, maker_bps=None):
    """Point cost and (lo, hi) range per 1 M, from data/cost_model.json, exactly as build_tables.py computes them."""
    r = {"taker_fee_bps": str(fee_bps), "maker_fee_bps": "" if maker_bps is None else str(maker_bps), "fee_alt_bps": "", "fee_source": ""}
    base, cheap, b, c = bt.costs(r, cm)
    return {"base": base, "cheap": cheap, "base_range": b, "cheap_range": c}


def parse(argv):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    k = a.add_argument_group("known airdrop")
    k.add_argument("--tokens-m", type=float, help="tokens allocated to trading points (millions)")
    k.add_argument("--price", type=float, help="token price in USD (e.g. day-30 mean)")
    k.add_argument("--volume-m", type=float, help="volume over the whole points window (USD millions, single-sided)")
    s = a.add_argument_group("no token yet (scenario)")
    s.add_argument("--points-share", type=float, help="share of supply for points, between 0 and 1 (e.g. 0.30)")
    s.add_argument("--supply-m", type=float, default=1000.0, help="total token supply (millions); only changes the tokens_per_point line, not USD per 1 M or the breakeven FDV")
    s.add_argument("--points-so-far", type=float, help="points emitted so far (raw count, e.g. 8e6; not millions)")
    s.add_argument("--points-per-week", type=float, help="points emitted per week now (raw count, e.g. 200000)")
    s.add_argument("--volume-30d-m", type=float, help="platform volume over the last 30 days (USD millions)")
    s.add_argument("--weeks-to-tge", type=float, default=0.0,
                   help="weeks of emission still expected before TGE (dilutes today's points; 0 = optimistic floor)")
    s.add_argument("--fdv-m", default="200,500,1000,2000", help="comma-separated FDV scenarios (USD millions)")
    a.add_argument("--unlocked-pct", type=float, default=100.0, help="%% of the allocation liquid at the price date (default 100)")
    a.add_argument("--maker-fee-bps", type=float, help="maker fee on the points venue (bps); if omitted, the cheap cost uses 40 %% of the taker fee")
    a.add_argument("--taker-fee-bps", type=float, default=0.0, help="taker fee on the points venue (bps, >= 0)")
    a.add_argument("--json", action="store_true")
    x = a.parse_args(argv)

    for name, v in vars(x).items():
        if isinstance(v, float) and not math.isfinite(v):
            a.error(f"--{name.replace('_', '-')} must be a finite number")
    known = [x.tokens_m, x.price, x.volume_m]
    scen = [x.points_share, x.points_so_far, x.points_per_week, x.volume_30d_m]
    has_k, has_s = any(v is not None for v in known), any(v is not None for v in scen)
    if has_k and has_s:
        a.error("use either the known-airdrop arguments or the scenario arguments, not both")
    if has_k and None in known:
        a.error("a known airdrop needs --tokens-m, --price and --volume-m")
    if has_s and None in scen:
        a.error("a scenario needs --points-share, --points-so-far, --points-per-week and --volume-30d-m")
    if not has_k and not has_s:
        a.error("give the known-airdrop arguments or the scenario arguments (see --help)")
    for name in ("tokens_m", "price", "volume_m", "supply_m", "points_per_week", "volume_30d_m"):
        v = getattr(x, name)
        if v is not None and v <= 0:
            a.error(f"--{name.replace('_', '-')} must be greater than 0")
    if x.points_so_far is not None and x.points_so_far < 0:
        a.error("--points-so-far cannot be negative")
    if x.points_share is not None and not 0 < x.points_share <= 1:
        a.error("--points-share is a fraction between 0 and 1 (30 % -> 0.30)")
    if x.maker_fee_bps is not None and x.maker_fee_bps < 0:
        a.error("--maker-fee-bps cannot be negative (use 0 for a rebate)")
    if x.weeks_to_tge < 0 or x.taker_fee_bps < 0:
        a.error("--weeks-to-tge and --taker-fee-bps cannot be negative")
    if not 0 < x.unlocked_pct <= 100:
        a.error("--unlocked-pct must be in (0, 100]")
    if has_s and x.points_so_far + x.points_per_week * x.weeks_to_tge <= 0:
        a.error("total points at TGE must be greater than 0")
    try:
        x.fdv = [float(f) for f in x.fdv_m.split(",")]
    except ValueError:
        a.error("--fdv-m must be comma-separated numbers")
    if any(not math.isfinite(f) or f <= 0 for f in x.fdv):
        a.error("--fdv-m values must be greater than 0")
    return x


def compute(x):
    cm = json.loads((ROOT / "data/cost_model.json").read_text())
    c = cost_per_m(x.taker_fee_bps, cm, x.maker_fee_bps)
    # Same rule as the table: the value is varied down to half (volume counted once while both sides earned points)
    vb = lambda v: bt.verdict(v / 2, v, *c["base_range"])
    vc = lambda v: bt.verdict(v / 2, v, *c["cheap_range"])
    note = "the verdicts vary the cost assumptions and halve the value (README limit 2); your other inputs are not varied: run once per alternative"
    res = {"cost_base_per_m": c["base"], "cost_base_range": "%d-%d" % c["base_range"],
           "cost_cheap_per_m": c["cheap"], "cost_cheap_range": "%d-%d" % c["cheap_range"]}
    liquid = x.unlocked_pct / 100
    if x.tokens_m is not None:
        v = x.tokens_m * liquid * 1e6 * x.price / x.volume_m
        res = {"usd_per_m": round(v), **res, "verdict_base": vb(v), "verdict_cheap": vc(v),
               "unlocked_pct": x.unlocked_pct, "mode": "known_airdrop",
               "note": note}
        return res
    res["unlocked_pct"] = x.unlocked_pct
    tokens = x.points_share * x.supply_m * 1e6 * liquid
    total_points = x.points_so_far + x.points_per_week * x.weeks_to_tge
    tokens_per_point = tokens / total_points
    points_per_m_now = x.points_per_week * 30 / 7 / x.volume_30d_m
    usd_per_m_per_usd_fdv = points_per_m_now * tokens_per_point / (x.supply_m * 1e6)
    scen = []
    for f in x.fdv:
        v = usd_per_m_per_usd_fdv * f * 1e6
        scen.append({"fdv_m": f, "usd_per_m": round(v), "verdict_base": vb(v), "verdict_cheap": vc(v)})
    res.update(mode="scenario", weeks_to_tge=x.weeks_to_tge, points_at_tge=round(total_points),
               tokens_per_point=round(tokens_per_point, 4), points_per_m_now=round(points_per_m_now, 4),
               scenarios=scen,
               note=note, breakeven_note="breakeven FDVs use the point costs",
               breakeven_fdv_m_base=round(c["base"] / usd_per_m_per_usd_fdv / 1e6),
               breakeven_fdv_m_cheap=round(c["cheap"] / usd_per_m_per_usd_fdv / 1e6),
               caveat=("Assumes no more points after today: the breakeven is a floor. Re-run with --weeks-to-tge."
                       if x.weeks_to_tge == 0 else
                       f"Assumes {x.weeks_to_tge:g} more weeks of emission before TGE; a later TGE dilutes further."))
    return res


def main(argv=None):
    res = compute(parse(argv if argv is not None else sys.argv[1:]))
    if "--json" in (argv if argv is not None else sys.argv[1:]):
        print(json.dumps(res, indent=1)); return res
    for k, v in res.items():
        if k == "scenarios":
            for s in v:
                print(f"  FDV {s['fdv_m']:>8,.0f} M -> {s['usd_per_m']:>7,} USD per 1 M volume  (base: {s['verdict_base']}, cheap: {s['verdict_cheap']})")
        else:
            print(f"{k}: {v}")
    return res


if __name__ == "__main__":
    main()
