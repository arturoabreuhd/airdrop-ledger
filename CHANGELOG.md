# Changelog

Figures in each entry describe that version. Current figures are in `tables/` and the generated blocks of the README.

## 0.4.0 — 2026-11-27
Corrections after blind review round four, and a pass over every universal sentence before the next review.

- **Headline from the script, with the weakest row.** Ranges and verdicts now vary every input the repo labels as uncertain: mixed allocations (a sourced minimum trader share, else zero), unlocks labelled `assumption`, fees labelled `assumption`, the maker stand-in, slippage, and the hedge fee and spread. The README lists what the ranges vary and what they do not, both generated from `VARIED` and `NOT_VARIED` in `build_tables.py`, and each known limit says which. Verdicts are `yes`, `no` or `can't tell`.
- **Inclusion rule as code.** `classify()` applies the rule to every row of both files; each test gives pass, fail or not checked, and `--check` fails if a row is not where the rule puts it. Rows named in review and not evaluated are in `data/not_evaluated.csv`. A source field starts with `assumption:` or `secondary:` where that applies.
- **Hyperliquid** is marked as a mixed allocation (affiliate points on its official page) with a sourced minimum trader share; its pre-March fee is an alternative. **Paradex** starts on the date its official points page states. **StandX** is `paid_unknown`, not zero.
- **The volume denominator** is described as what it is: read from DefiLlama's pages, not checkable by a reader without its paid API or permission. A table in "Data and terms" says who can check each input.
- **Less surface.** Removed: the by-year table, the median with excluded candidates counted as zero, the "traders only" fact, `--today`, `fetch_prices.py --current` and the weekly workflow.
- **Calculator** prints cost ranges and a verdict over them, and rejects non-finite numbers.
- **Tests and checks.** `tests/test_claims.py` walks each universal sentence across every row and generated inputs; `tests/test_install.py` repeats the README commands in a fresh copy; `check.sh` runs everything. `ATTACKS.md` lists every review finding and its test.
- `data/derived.csv` and `tables/` are no longer offered under CC BY.
- After blind review round five: every cited host is classed official or secondary and all-secondary fields are labelled; the hedge is also varied at a zero-fee venue, which leaves no row that fails at every combination; venue fees from current undated pages are labelled assumptions (Lighter and Paradex now `low`); `--check` rejects impossible numbers and alternative windows without their sums; `excluded.csv` records whether a volume series was searched; the calculator halves the value like the table and says what it varies; the skill's scope matches the inclusion rule.

## 0.3.0 — 2026-11-26
Corrections after blind review round 3.

- **DefiLlama terms, fully quoted, and the scraping tool removed.** README "Data and terms" now quotes clauses 7, 8.4, 8.7, 8.9, 8.10, 8.12 and 14. `scripts/defillama_volume_snippet.js` is removed and nothing in the repo reads DefiLlama's web pages. Limit 1 states how the 12 volume sums were obtained on 2026-11-25 and that reproducing them requires DefiLlama's paid API or its permission. No permission has been obtained.
- **Headline over every declared uncertainty.** Each paid row declares its alternatives (token count, window, fee, maker fee; price at the day-30 mean, the day-30 single close or the first-day close; half for limit 2). The table shows the range and a `yes` / `no` / `depends` verdict per cost; the headline is generated as "between A and B": 2 to 6 programs above the base cost and 2 to 9 above the cheap cost (5 and 7 as published). The README says the order of magnitude per row is the solid part, not the count.
- **Median that depended on list length removed** (the one counting not-yet programs as 0). The skill now reports the paid-only median and, separately, how many listed programs have not paid yet.
- **`--check`** prints how many source fields are labelled assumptions and says plainly when nothing was re-derived; the README says CI cannot detect an edited volume.
- **Windows:** Hyperliquid now includes the closed alpha, which the official page says earned points (18,203 instead of 19,881; the old window is an alternative). Aevo ends the day before its farming programme ended on 2024-03-13. Orderly starts 2024-04-04, derived from the weekly epochs in its blog. Days with no value inside a window are reported (Aster 12, Zeta 7).
- **Inclusion rule applied the same way to every candidate.** `excluded.csv` now names the one test each candidate failed (`failed_test`). Conflicting sources, vesting and mixed allocations no longer exclude; they become declared alternatives. New DefiLlama series are not added, so candidates without a usable volume source (Bluefin, Derive) fail the volume test. New candidates evaluated: Parcl and LogX (volume not shown to be the main criterion), ApeX Omni (existing token), VOOI and Aark Digital (TGE date not sourced) excluded; AFX added as `not_yet`; Satori and Dango added as `dead` (wound down in 2026). RollX and DESK are declared as not yet evaluated. Some venues publish their own volume history (Lighter, Hyperliquid, Drift/Velocity); switching to it is planned.
- **Survivorship.** The summary adds the median with every excluded candidate that paid a token counted as 0.
- **Aevo** marked `volume_incomplete` (options also earned points); **Drift** too (series starts 7 months late). Their range has no lower bound and their verdict is `depends`.
- **Maker fees** from the cited fee pages replace the 0.4 x stand-in where sourced (Aevo 5, Avantis 6, GRVT 3, Aster 1, Hyperliquid 1 bp …); `usd_per_million.py --maker-fee-bps`.
- **Hyperliquid** no longer marked as an upper bound (the "referral points" claim had no source); its May-end window and the closed-alpha window are alternatives. **Paradex**: the 30 % reading and API fees are alternatives; the unsourced "vaults" claim is replaced by the sourced foundation XP purchase. **Lighter**: supply source added.
- **Reproducibility.** The volume checksum now covers only the window slice, so any saved date range that covers the window gives the same SHA-256. `--derive` updates only rows whose raw data is in `cache/` and keeps the rest; `--today` without a cache gives a clear message; `--check` says when nothing was re-derived.
- **Cost model notes:** slippage is per 1 M of volume (per side), as the formula applies it.
- **Smaller fixes:** price checksums cover only the points used (TGE-1 to TGE+35); Aevo supply sourced (FDV now shown); status confidence for no-token rows follows the definitions; `fetch_prices.py` user agent reads `VERSION`; unclosed-file warnings fixed.

## 0.2.0 — 2026-11-25
Corrections after two blind reviews (round 2).

- **Data file fixed.** `data/programs.csv` had a malformed row (Aevo: an unquoted comma gave 23 fields instead of 21). `--check` now fails on any CSV line with the wrong number of fields; a test covers it.
- **Third-party data no longer redistributed.** DefiLlama's Terms of Use prohibit republishing its data "in any form without permission". Raw daily volume series and price files moved to an untracked `cache/`; the repo keeps `data/derived.csv` (window sums, two prices, SHA-256 of each raw series) and scripts to re-download and re-verify. README "Data and terms" quotes the clauses.
- **Volume can be regenerated.** A browser snippet produced `cache/volume/<slug>.csv` from DefiLlama's public page (removed in 0.3.0, see there).
- **Mechanical inclusion and window rules** written in the README and applied to every row. Each paid row now has `tge_source` and `window_source` URLs; `--check` requires a URL for every source field.
- **Coverage.** Added Zeta (paid 2024, below cost) and Variational (no token yet). KiloEx and Derive added to `excluded.csv` with the failing input. Remaining exclusions give a reason (in 0.3.0 replaced by the one failed inclusion test).
- **edgeX** counted consistently: 300 M (genesis 25 % + pre-TGE season 5 %) over a window that includes the pre-TGE season. Day-30 figure 417, above the cheap cost.
- **Windows changed by the rule:** Aster (all volume before TGE: 6,237 instead of 11,122), Drift (to the day before TGE), Orderly (from the first DefiLlama day), Paradex (from the first DefiLlama day), SynFutures (to the day before TGE).
- **Headline as a range.** The summary gives the count of programs above each cost both as published and if every figure were half (limit 2): 4–5 above base, 5–7 above cheap. Limit 2 rewritten with the right direction; the skill now matches it.
- **Upper bounds marked.** New `upper_bound` column (bold in the table); Aster, Drift, Aevo and Zeta added to the mixed-allocation list.
- **Facts under the table are generated** by `build_tables.py`, so they cannot go stale.
- **Medians** listed without emphasis, paid-only first.
- **Skill and scripts:** SKILL §5 uses `fetch_prices.py --all`; a test checks the flags of every `python3 scripts/...` command written in README, SKILL and AGENTS and runs the ones that need no network and write no files. `fetch_prices.py --id` prints the token symbol and the first price date. `--supply-m` is optional in scenario mode (it does not change USD per 1 M).
- **Workflows:** the weekly job re-checks prices and uploads `today.csv` as an artifact; it no longer commits.

## 0.1.0 — 2026-11-25
First version: 22 programs, calculator, Claude Code skill.
