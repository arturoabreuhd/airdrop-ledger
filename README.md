# airdrop-ledger

**For perp-DEX points programs: how many USD did the airdrop pay per 1 million USD of trading volume, and was that more than the trading fees needed to generate that million?**

A small, sourced record of 27 points programs, the derived volume and price figures behind every number (with checksums of the raw data they came from), a script that rebuilds the tables, a calculator, and a Claude Code skill that runs the same arithmetic on a program you name.

## What it is / What it is not / Known limits

**What it is**
- A **record of what airdrops paid**, measured one way: tokens allocated to points × share unlocked by day 30 × token price ÷ USD volume traded during the points window. Prices: the close on the first trading day, and the mean close around day 30.
- A comparison with a **fee cost**: trading 1 M USD on the points venue while holding the opposite position on a second venue, so the trade has no price exposure. Base and cheap variants are in [`data/cost_model.json`](data/cost_model.json).
- **Inclusion rule, applied the same way to every candidate.** A candidate is a perp-DEX points programme in which trading volume was a main criterion, with a token airdrop or an active points programme between 2024-01-01 and 2026-11-25 (an airdrop to all users of a broader product, or rewards paid in an existing token, is not a candidate). A candidate with a token is **in the table** if each of four inputs has a source: allocation to points (page that loaded), TGE date (page that loaded), a DefiLlama coins price series, and a daily perps volume series this repo may use (see "Data and terms": the 12 series read on 2026-11-25, or a venue's own public data; no new DefiLlama series are added). Conflicting sources, vesting and mixed allocations do not exclude a candidate: they become the row's declared alternatives, `upper_bound` or `unlocked_by_30d_pct`. Otherwise the candidate is in [`data/excluded.csv`](data/excluded.csv) with the one test it failed (`failed_test`). A candidate without a token is a `not_yet` or `dead` row. Candidates came from public airdrop lists, press and three rounds of blind review; RollX and DESK, named in review, are not yet evaluated. **The list is not a census.**
- **Window rule.** Start = the official or press start date if a loaded page states it, otherwise the first day of the volume series. End = the stated end or snapshot date if a loaded page states it, otherwise the day before the TGE. Each row's `window_source` says which. A differing window stated by another source is kept as an alternative (`window_alt`).
- Every required source field of a row (`tge_source`, `allocation_source`, `window_source`, `unlock_source`, `fee_source`, and `alternatives_source` where alternatives are declared) has a URL. A few are labelled `assumption`: the URL then shows where the fact was looked for, not the fact; `--check` prints how many. Each row carries a `confidence` (`high` = official, `medium` = official and press mixed, `low` = press, secondary or an assumption). `python3 scripts/build_tables.py --check` fails if a required source has no URL, if any CSV line has the wrong number of fields, or if the tables are stale.

**What it is not**
- **Not a forecast.** It says what past airdrops paid. It does not predict what a live program will pay.
- **Not what one farmer received.** Programs weight fees paid, holding time, PnL and "organic" activity, and some strip points from volume that looks artificial. The figures are an **average per million across all volume**. Tokens *allocated* are not tokens *claimed*: unclaimed tokens are counted.
- **Not a full cost of farming.** The cost is fees and slippage only. Funding differences, margin capital, bridging, liquidation risk and platform failure are not priced.
- **Not financial advice**, and not a guide to wash trading or self-trading, which these venues prohibit and which may be illegal.

**Known limits** (where a limit applies to specific rows, those rows' `notes` say so)
1. **Volume source.** The 12 volume sums are DefiLlama daily perps series, obtained on 2026-11-25 by reading DefiLlama's public protocol pages with a script run in a browser. DefiLlama's terms (see "Data and terms") prohibit scraping for commercial purposes without consent (8.10) and automated access to the site (8.12); that script is **not** in this repo. Reproducing the volume sums today requires DefiLlama's paid API or its permission. [`data/derived.csv`](data/derived.csv) holds each window sum and a SHA-256 of the window slice, so anyone with legitimate access can check them. Some venues publish their own history that could replace DefiLlama for their rows (Lighter and Hyperliquid on AWS Open Data, Drift/Velocity daily trade files); using it needs a Parquet reader, which the standard library lacks, and is a planned change.
2. **Single- vs double-sided volume.** The table divides by DefiLlama's series as published. If that series counts each trade once but both counterparties earned points, the points-earning volume is about twice as large and a farmer's USD per 1 M is about **half** the figure shown. If the series already counts both sides, the figure stands. Which case applies was not checked per venue, so the summary under the table gives the count of programs beating the cost both ways.
3. **Windows.** Where no page states the dates, the window rule above is used (see each row's `window_source`). For Aster and Orderly the rule window includes volume from before the points programme started. Drift's DefiLlama series starts seven months after its programme did.
4. **Mixed allocations.** Rows in **bold** (`upper_bound = yes`) paid more than traders: Aevo and Drift (activity-based users), Zeta (Z-Score), SynFutures (v1/v2 users), Avantis (LPs, campaigns), Aster (Au points, Gems, Pro loyalty), Paradex (XP partly bought by the foundation), edgeX (NFT). For them USD per 1 M is an upper bound for a pure trader. Aevo's and Drift's volume is also incomplete (options; early months), so their true figure is lower than shown by an unknown amount.
5. **Fees.** Taker and maker fees come from archived fee pages of the period (web.archive.org) where found, at the base tier, and lean low. Where a second fee applies (Drift's alt perps, Lighter's TWAP/RFQ, Paradex's API) or the fee is an assumption (edgeX, Zeta: bracketed 0 to 2x), it is a declared alternative. The hedge leg (5 bps base, 1.5 bps cheap) uses today's Hyperliquid fee schedule for every period. Where no maker fee is sourced, the cheap cost uses 40 % of the taker fee, an assumption.
6. **Censoring.** Programs with no token yet show **0 so far**: they **have not paid yet**, and some may. No median counts them as 0, because such a median would depend on how many of them happen to be listed; the summary gives their number instead.
7. **Selection and survivorship.** Candidates were gathered by hand. The inclusion rule itself removes some failures: a token without a price series (ZKX) or a programme whose dates cannot be sourced (KiloEx) cannot be in the table. The summary therefore also gives the median with every excluded candidate that paid a token counted as 0, an extreme lower bound.
8. **Wash trading in the volume.** Some venues' volume was publicly questioned (Aevo around its airdrop, see its row). Inflated volume lowers USD per 1 M; the series are used as published, without cleaning.

## What the data shows

<!-- TABLE:START -->
| Program | TGE | Tokens to points (share liquid by day 30) | Volume in points window | Price: first-day close → day-30 mean (USD) | **USD per 1 M, day 30** | Range over declared alternatives | Fee cost per 1 M (base / cheap) | Beats base? | Beats cheap? | Confidence |
|---|---|---|---|---|---|---|---|---|---|---|
| **Aevo** | 2024-03-13 | 30 M AEVO | 32.3 B ³ | 3.23 → 2.116 | **1,964** | 0–4,008 | 1,400 / 750 | depends | depends | low |
| **Drift** | 2024-05-16 | 120 M DRIFT | 22.0 B ³ | 0.2765 → 0.4561 | **2,488** | 0–2,488 | 850 / 250 | depends | depends | low |
| **Zeta** | 2024-06-27 | 70 M ZEX | 8.6 B | 0.1878 → 0.04002 | **325** | 163–1,745 | 1,100 / 450 | depends | depends | low |
| Orderly | 2024-08-26 | 92 M ORDER | 66.6 B | 0.2072 → 0.1536 | **212** | 87–286 | 900 / 370 | no | no | low |
| Hyperliquid | 2024-11-29 | 310 M HYPE | 457.1 B | 6.51 → 26.84 | **18,203** | 2,207–45,913 | 950 / 350 | yes | yes | medium |
| **SynFutures** | 2024-12-06 | 750 M F | 221.4 B | 0.1058 → 0.05253 | **178** | 89–358 | 900 / 250 | no | depends | low |
| **Avantis** | 2025-09-09 | 125 M AVNT | 20.6 B | 0.2282 → 0.8099 | **4,917** | 693–5,033 | 1,200 / 850 | depends | depends | low |
| **Aster** | 2025-09-17 | 704 M ASTER | 140.9 B | 0.6309 → 1.248 | **6,237** | 1,577–6,237 | 950 / 350 | yes | yes | low |
| Lighter | 2025-12-30 | 250 M LIT | 1,307.4 B | 2.729 → 1.719 | **329** | 154–522 | 600 / 250 | no | depends | medium |
| **Paradex** | 2026-03-05 | 250 M DIME | 233.8 B | 0.07219 → 0.02691 | **29** | 14–93 | 600 / 250 | no | no | medium |
| **edgeX** | 2026-03-31 | 300 M EDGE | 882.7 B | 0.6567 → 1.227 | **417** | 93–417 | 980 / 402 | no | depends | low |
| GRVT | 2026-07-30 | 280 M GRVT (40 %) | 367.4 B | 0.2444 → 0.1685 | **51** | 26–75 | 1,100 / 550 | no | no | low |
| *11 programs with no token yet* | — | — | — | — | **0 so far** | — | — | no | no | — |
| *4 shut down / token cancelled (Satori, Dango, Perennial, StandX)* | — | — | — | — | **0** ² | — | — | no | no | — |

**Bold** program = the allocation also paid non-traders or non-volume activity (`upper_bound = yes`): an upper bound for a trader.
Range = lowest and highest USD per 1 M over every declared alternative of the row (token count, window, price at day-30 mean, day-30 single close or first-day close, and half for limit 2). Beats? = `yes` if even the lowest value beats the highest cost alternative, `no` if even the highest does not beat the lowest cost, otherwise `depends`.
² StandX paid a one-time stablecoin airdrop of undisclosed size instead of a token; it is counted as 0.
³ Volume known to be incomplete (see the row's notes): the true figure is lower than shown by an unknown amount, so the range starts at 0.

Of 27 programs in the table, **12 have paid**, **11 have not paid yet** and **4 shut down or cancelled their token**. 8 more candidates paid a token but failed an inclusion test (`data/excluded.csv`).

**Headline, with every declared uncertainty:** of the 12 that paid, between **2 and 6** beat the base fee cost and between **2 and 9** beat the optimistic cheap cost (as published: 5 and 7). The count depends on assumptions for Aevo, Drift, Avantis, Zeta (base) and Aevo, Drift, Avantis, Lighter, edgeX, SynFutures, Zeta (cheap). The counts are fragile; the order of magnitude in each row is the solid part.

| TGE year | Paid programs | Beat base (yes / depends) | Beat cheap (yes / depends) | USD per 1 M at day 30, sorted |
|---|---|---|---|---|
| 2024 | 6 | 1 / 3 | 1 / 4 | 178, 212, 325, 1,964, 2,488, 18,203 |
| 2025 | 3 | 1 / 1 | 1 / 2 | 329, 4,917, 6,237 |
| 2026 | 3 | 0 / 0 | 0 / 1 | 29, 51, 417 |

Median USD per 1 M at day 30: 373 among paid programs; 114.5 also counting as 0 every excluded candidate that meets the candidate definition and paid a token (Backpack, Bluefin, ZKX, MYX, KiloEx, Derive, VOOI, Aark Digital), an extreme lower bound for survivorship; 268.5 counting paid and shut-down programs. A median that also counts the 11 listed programs without a token as 0 is not given: it depends on how many such programs happen to be listed. In a sample this small any median moves a lot with one row.

Facts computed from the table:
- Paid airdrops ranged from 29 (Paradex) to 18,203 (Hyperliquid) USD per 1 M at day 30; 7 of 12 paid less than 1,000.
- Beat the base fee cost under every declared alternative: Hyperliquid, Aster; of these, Aster is an upper bound or `low` confidence.
- Of the 4 paid programs whose allocation went to traders only (Hyperliquid, Lighter, GRVT, Orderly), 1 beat the base cost under every alternative.
- Of the 6 paid programs with more than 200 B USD of volume in the points window, 1 beat the base cost under every alternative (Hyperliquid).
- Days with no value in the volume series inside the window (counted as zero): Aster 12, Zeta 7.
- 2024: 6 paid; beat base: 1 yes, 3 depends; beat cheap: 1 yes, 4 depends.
- 2025: 3 paid; beat base: 1 yes, 1 depends; beat cheap: 1 yes, 2 depends.
- 2026: 3 paid; beat base: 0 yes, 0 depends; beat cheap: 0 yes, 1 depends.
<!-- TABLE:END -->

Full columns, including the implied FDV at first-day close and at day 30 where the supply is known, are in [`tables/usd_per_million.csv`](tables/usd_per_million.csv) and the inputs in [`data/programs.csv`](data/programs.csv). For the value at today's prices, run `python3 scripts/build_tables.py --today`, which writes `tables/today.csv`.

## Use it

Python 3.9+ standard library only. No installs and no API keys. Without a local `cache/` the tables are built from `data/derived.csv` and `--check` says that nothing was re-derived. With `cache/prices/` (from `fetch_prices.py --all`) it re-derives every price and compares; volume sums are re-derived only if you put a legitimately obtained series in `cache/volume/`. The `check` workflow on pull requests has no cache, so it cannot detect an edited volume in `data/derived.csv`: review such changes by hand.

```bash
python3 scripts/build_tables.py --check        # every row sourced; tables and README match data/
python3 -m unittest discover -s tests          # unit tests
python3 scripts/fetch_prices.py --id lighter --tge 2025-12-30   # prices for any token; prints only
```

To re-download prices into a local, untracked `cache/` and re-check every price in `data/derived.csv`:
```bash
python3 scripts/fetch_prices.py --all          # prices from DefiLlama's free coins API into cache/prices/
python3 scripts/build_tables.py --check        # re-derives what is in cache/ and compares; says how many rows it re-derived
python3 scripts/build_tables.py --today        # value at today's prices into tables/today.csv (needs the step above)
```
Volume sums can be re-checked only with a legitimately obtained daily series in `cache/volume/<slug>.csv` (columns `date,volume_usd_thousands`, any date range that covers the window): `--check` then compares the window sum and the SHA-256 of the window slice with `data/derived.csv`.

**Calculator: a known airdrop.** The numbers below are Lighter's row: 250 M tokens, a day-30 mean price of 1.719 USD, 1,307,421 M USD of volume and zero fees.

```bash
python3 scripts/usd_per_million.py --tokens-m 250 --price 1.719 --volume-m 1307421 --taker-fee-bps 0
```
```
cost_base_per_m: 600
cost_cheap_per_m: 250
unlocked_pct: 100.0
mode: known_airdrop
usd_per_m: 329
beats_base: False
beats_cheap: True
```

**Calculator: a program with no token yet.** This program is invented: 30 % of a 1,000 M supply goes to points, 8 M points so far, 200,000 per week, 20,000 M USD of volume in the last 30 days, and 26 more weeks before TGE.

```bash
python3 scripts/usd_per_million.py --points-share 0.30 --supply-m 1000 --points-so-far 8e6 \
  --points-per-week 200000 --volume-30d-m 20000 --taker-fee-bps 2 --weeks-to-tge 26
```
```
  FDV      200 M ->     195 USD per 1 M volume  (beats base: False, cheap: False)
  FDV      500 M ->     487 USD per 1 M volume  (beats base: False, cheap: True)
  FDV    1,000 M ->     974 USD per 1 M volume  (beats base: True, cheap: True)
  FDV    2,000 M ->   1,948 USD per 1 M volume  (beats base: True, cheap: True)
breakeven_fdv_m_base: 821
breakeven_fdv_m_cheap: 339
```
(output trimmed to the scenario lines)

**With Claude Code.** Open this folder and ask, for example, *"Did farming points on <platform> pay?"* or *"What FDV would <platform>'s token need for farming to break even?"* The skill in [`.claude/skills/airdrop-usd-per-million/SKILL.md`](.claude/skills/airdrop-usd-per-million/SKILL.md) tells Claude how to collect sourced inputs, run the calculator, compare the result with this dataset, and state the limits. Other agents: see [`AGENTS.md`](AGENTS.md).

## Method

- **USD per 1 M** = tokens to points × share unlocked by day 30 × price ÷ volume in USD millions.
- **Volume**: the sum of the daily perps series over the row's `window` (see limit 1).
- **Prices**: DefiLlama coins API, by CoinGecko id. The "close" of a day is the price point nearest 00:00 UTC of the next day (within 6 hours). "First-day close" is the close of the TGE day. "Day 30" is the mean of the closes for days TGE+27 to TGE+33. A single day can move a lot (Lighter's day-29 and day-30 closes differ by 19 %), which is why the mean is used.
- **Fee cost per 1 M** = (venue taker fee + 1 bp slippage + 5 bps hedge) × 100 USD, per 1 M of volume (one side). **Cheap** = (venue maker fee, or 40 % of the taker fee where no maker fee is sourced, + 1 bp + 1.5 bps maker hedge) × 100 USD.
- **Verdicts** (`yes` / `no` / `depends`) are computed over every declared alternative of a row; see the notes under the table.

## Contributing

Corrections that come with a better source are the most useful contribution. To add a program:
1. Check the candidate against the inclusion rule; if it fails, add it to `data/excluded.csv` with the failing input and a link.
2. Otherwise add a row to `data/programs.csv` with a URL in every source column.
3. Put a volume series you may use in `cache/volume/<slug>.csv` (not committed), run `python3 scripts/fetch_prices.py --all`, then `python3 scripts/build_tables.py --derive` (it updates only rows whose raw data is in `cache/` and keeps the rest) and `--check`, and open a pull request.

The `check` workflow runs `--check` and the tests on every pull request.

## Data and terms

- **DefiLlama.** Its Terms of Use (https://defillama.com/terms, effective 2025-06-24) license the site "for personal, non-commercial purposes" (clause 7). Clause 8 says you agree not to, among other things: "transfer or "mirror" the materials on another server" (8.4); "republish the data in any form without permission" (8.7); "programmatically access any API other than our official public API" (8.9); "copy, scrape, harvest or otherwise exploit the Content & Data for commercial purposes without prior written consent" (8.10); and "use robots, spiders or other automated means to access the Site for any purpose" (8.12). Clause 14 sets liquidated damages of up to USD 100,000 per violation. Its API docs (https://api-docs.defillama.com/) list `coins.llama.fi` among the free hosts; derivatives volume is served by the paid API.
- **What this repo does.** It does not redistribute DefiLlama's daily series or raw price files, and it ships no tool that reads DefiLlama's web pages. The 12 volume sums were obtained on 2026-11-25 by reading the public protocol pages with a browser script (see limit 1); `fetch_prices.py` calls the free coins API. It publishes, per program, one window sum, two prices, their dates and SHA-256 checksums, each attributed to DefiLlama. **No written permission from DefiLlama has been obtained.** Whether the 2026-11-25 reading and these derived figures are compatible with clauses 7, 8.7, 8.10 and 8.12 is not settled here and is not a legal opinion.
- **CoinGecko.** Prices are requested from DefiLlama's coins API by CoinGecko ids. CoinGecko's own API terms (https://www.coingecko.com/en/api_terms) restrict redistribution of data obtained from CoinGecko's API; they say nothing about prices served by a third party, and this repo does not call CoinGecko's API. Whether DefiLlama's coins prices originate from CoinGecko was not confirmed.
- Using `fetch_prices.py` is subject to those providers' terms; you are responsible for complying with them.

## License

- Code: [MIT](LICENSE).
- Curated data (`data/programs.csv`, `data/excluded.csv`, `data/cost_model.json`): [CC BY 4.0](LICENSE-DATA). Credit "airdrop-ledger".
- `data/derived.csv` and `tables/` contain figures derived from DefiLlama data. They are offered under CC BY 4.0 **only as far as this repo's own contribution goes**; the underlying data stays subject to DefiLlama's terms (see "Data and terms").
