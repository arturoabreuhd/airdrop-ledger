# airdrop-ledger

**For perp-DEX points programs: how many USD did the airdrop pay per 1 million USD of trading volume, and was that more than the trading fees needed to generate that million?**

A small, sourced record of perp-DEX points programs, a script that rebuilds every table and figure from `data/`, a calculator, and a Claude Code skill that runs the same arithmetic on a program you name. Every figure in the generated blocks of this README comes from `scripts/build_tables.py`; `--check` fails if a generated block and the data disagree.

## What it is / What it is not / Known limits

**What it is**
- A **record of what airdrops paid**, measured one way: tokens allocated to points × share unlocked by day 30 × token price ÷ USD volume traded during the points window.
- A comparison with a **fee cost**: trading 1 M USD on the points venue while holding the opposite position on a second venue, so the trade has no price exposure. Base and cheap variants are in [`data/cost_model.json`](data/cost_model.json).
- For each paid program, a **range** over the uncertain inputs listed under the table, and a verdict: `yes` (beats the cost at every combination), `no` (at none) or `can't tell`. The list of inputs the ranges vary, and of those they do not, is generated under the table.

**What it is not**
- **Not a forecast.** It says what past airdrops paid. It does not predict what a live program will pay.
- **Not what one farmer received.** Programs weight fees paid, holding time, PnL and "organic" activity, and some strip points from volume that looks artificial. The figures are an **average per million across all volume**. Tokens *allocated* are not tokens *claimed*: unclaimed tokens are counted.
- **Not a full cost of farming.** The cost is fees and slippage only.
- **Not financial advice**, and not a guide to wash trading or self-trading, which these venues prohibit and which may be illegal.

**Known limits.** Each says whether the ranges vary it; the ids refer to the generated lists under the table.
1. **The volume sums cannot be re-checked by a reader.** They come from DefiLlama's daily perps series, read on 2026-11-25 from DefiLlama's public protocol pages with a script run in a browser (see "Data and terms"; the script is not in this repo). Every non-zero figure divides by one of them. Reproducing them requires DefiLlama's paid API or its permission. Ranges: not varied (`volume_read`).
2. **Single- vs double-sided volume.** If a series counts each trade once but both counterparties earned points, a farmer's USD per 1 M is about half the figure shown. Which case applies was not checked per venue. Ranges: varied (`side`).
3. **Windows.** Where no page states the dates, the window rule below is used (each row's `window_source` says which). Ranges: varied where a source gives another window (`window`).
4. **Prices and token counts.** The price is read at the day-30 mean, the single day-30 close and the first-day close, and some rows have a second token count from another source. Ranges: varied (`price`, `tokens`).
5. **Mixed allocations.** Where a source shows that the allocation also paid non-traders (`upper_bound = yes`, bold in the table), the figure is an upper bound for a trader. Ranges: varied (`mixed`). Where no source shows other recipients, none is assumed. Ranges: not varied (`other_recipients`).
6. **Incomplete volume.** Aevo's options volume and Drift's early months are missing from their series, and some series have days without a value. Ranges: varied (`incomplete`).
7. **Unlocks.** Where the unlocked share is an assumption, it is varied from 0 to 100 %. Ranges: varied (`unlock`).
8. **Fees.** Venue fees come from archived fee pages of the period where found; a fee read from a current, undated page is labelled an assumption. The hedge leg uses Hyperliquid's fee schedules and a zero-fee venue. Slippage, the hedge spread and the maker-fee stand-in are assumptions. Ranges: varied (`fee`, `maker`, `slippage`, `hedge`).
9. **Wash trading in the volume.** Some venues' volume was publicly questioned (Aevo around its airdrop). Inflated volume lowers USD per 1 M; the series are used as published. Ranges: not varied (`wash`).
10. **Points are not volume.** For several rows no loaded page states that points were earned by volume (generated list below). Ranges: not varied (`proportionality`).
11. **Secondary pages.** Some inputs come from press or aggregator pages, labelled `secondary:` in the source field. Ranges: not varied (`secondary`).
12. **Selection.** Candidates were gathered by hand from public airdrop lists, press and five rounds of blind review. The lists are not a census. Ranges: not varied (`selection`).
13. **Censoring.** Programs with no token yet **have not paid yet**; some may. They are in no median.

## Rules applied to every row

**Inclusion rule** (code: `classify()` in `scripts/build_tables.py`; `--check` fails if any row of `data/programs.csv` or `data/excluded.csv` is not where it puts it).
- **Candidate:** a perp DEX (`product = perp_dex`) whose points or activity programme pays a new token or has not paid yet, unless a source says the points did not come from trading. A programme paid in an existing token, or by a broader product, is not a candidate.
- A candidate that paid a new token is **in the table** if it passes four tests: **allocation source** (a URL for the allocation), **TGE source** (a date and a URL), **price series** (a series in DefiLlama's free coins API) and **volume series** (one of the series read on 2026-11-25, or a venue's own public data). A page counts whether it is official or secondary; secondary pages are labelled (see "Sources"), and a row with a secondary or assumed required source cannot be `confidence = high`. Conflicting sources do not exclude: they become declared alternatives.
- Each test gives **pass**, **fail** or **not checked**. The volume test passes only with a sum in `data/derived.csv`; for an excluded candidate it is `none` (a search found no series this repo may use) or `unchecked`. A candidate with any fail or any not checked is in `data/excluded.csv`; the generated table below lists which.
- A candidate with no token yet is a `not_yet` row; one that shut down or cancelled its token is `dead`, or `paid_unknown` if it paid something of undisclosed size.

**Window rule.** Start = the start date stated on a loaded page, or one computed from stated dates (Orderly's weekly epochs), otherwise the first day of the volume series. End = the earlier of the stated end or snapshot date and the day before the TGE; a snapshot at 00:00 UTC on a day ends the window the day before. A different window stated by another source is kept as an alternative (`window_alt`).

**Sources.** `--check` fails if a required source field of a row has no URL, if any CSV line has the wrong number of fields, if a window does not end before its TGE, or if any generated file or block is stale. A URL shows where a fact was looked for. A field that starts with `assumption:` means no page states the value and the URL shows where it was looked for; one that starts with `secondary:` means the value comes from a press or aggregator page. Every cited host is classed as official or secondary in `scripts/build_tables.py`; `--check` fails on an unclassed host, on a field whose URLs are all secondary and that has no label, and on a venue fee that is neither from an archived page nor labelled `assumption`. It also fails on a token count or fee below zero, an unlock outside 0 to 100 %, and an alternative window without its own sum or not ending before the TGE. `--check` prints how many fields carry each label. A fee labelled `assumption` requires `confidence = low`.

## What the data shows

<!-- TABLE:START -->
| Program | TGE | Tokens to points (share liquid by day 30) | Volume in points window | Price: first-day close → day-30 mean (USD) | **USD per 1 M, day 30** | Range | Fee cost per 1 M, base: point (range) | Fee cost per 1 M, cheap: point (range) | Beats base? | Beats cheap? | Confidence |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Aevo** | 2024-03-13 | 30 M AEVO | 32.3 B ³ | 3.23 → 2.116 | **1,964** | 0–4,008 | 1,400 (800–1,550) | 750 (500–950) | can't tell | can't tell | low |
| **Drift** | 2024-05-16 | 120 M DRIFT | 22.0 B ³ | 0.2765 → 0.4561 | **2,488** | 0–2,488 | 850 (250–1,750) | 250 (0–1,250) | can't tell | can't tell | low |
| **Zeta** | 2024-06-27 | 70 M ZEX | 8.6 B ³ | 0.1878 → 0.04002 | **325** | 0–1,745 | 1,100 (0–1,750) | 450 (0–1,250) | can't tell | can't tell | low |
| Orderly | 2024-08-26 | 92 M ORDER | 66.6 B | 0.2072 → 0.1536 | **212** | 87–286 | 900 (0–1,350) | 370 (0–930) | can't tell | can't tell | low |
| **Hyperliquid** | 2024-11-29 | 310 M HYPE | 457.1 B | 6.51 → 26.84 | **18,203** | 1,766–45,913 | 950 (250–1,100) | 350 (0–650) | yes | yes | medium |
| **SynFutures** | 2024-12-06 | 750 M F | 221.4 B | 0.1058 → 0.05253 | **178** | 0–358 | 900 (300–1,050) | 250 (0–450) | can't tell | can't tell | low |
| **Avantis** | 2025-09-09 | 125 M AVNT | 20.6 B | 0.2282 → 0.8099 | **4,917** | 0–5,033 | 1,200 (600–1,350) | 850 (600–1,050) | can't tell | can't tell | low |
| **Aster** | 2025-09-17 | 704 M ASTER | 140.9 B ³ | 0.6309 → 1.248 | **6,237** | 0–6,237 | 950 (0–1,450) | 350 (0–1,010) | can't tell | can't tell | low |
| Lighter | 2025-12-30 | 250 M LIT | 1,307.4 B | 2.729 → 1.719 | **329** | 154–522 | 600 (0–1,030) | 250 (0–674) | can't tell | can't tell | low |
| **Paradex** | 2026-03-05 | 250 M DIME | 229.4 B | 0.07219 → 0.02691 | **29** | 0–94 | 600 (0–1,200) | 250 (0–810) | can't tell | can't tell | low |
| **edgeX** | 2026-03-31 | 300 M EDGE | 882.7 B | 0.6567 → 1.227 | **417** | 0–417 | 980 (0–1,510) | 402 (0–1,058) | can't tell | can't tell | low |
| GRVT | 2026-07-30 | 280 M GRVT (40 %) | 367.4 B | 0.2444 → 0.1685 | **51** | 0–186 | 1,100 (0–1,750) | 550 (0–1,250) | can't tell | can't tell | low |
| *11 with no token yet: Extended, Ethereal (Meridian), Ostium, Pacifica, Vest, Hibachi, Reya, Bullpen, Nado, Variational, AFX* | — | — | — | — | **0 so far** | — | — | — | not yet | not yet | — |
| *3 shut down or cancelled with no payout: Satori, Dango, Perennial* | — | — | — | — | **0** | — | — | — | no | no | — |
| *1 cancelled the token and paid something of undisclosed size: StandX* | — | — | — | — | unknown | — | — | — | can't tell | can't tell | — |

**Bold** program = a source shows the allocation also paid non-traders or non-volume activity (`upper_bound = yes`).
Range = lowest and highest USD per 1 M over every combination of the inputs listed under "What the ranges vary". Beats? = `yes` if the lowest value is above the highest cost, `no` if the highest value is at or below the lowest cost, otherwise `can't tell`.
³ Volume known to be incomplete or with days missing in the window (see the row's notes): the range starts at 0.

Of the 27 programs in `data/programs.csv`, **12 have paid**, **11 have not paid yet**, **3 shut down or cancelled with no payout** and **1 paid something of undisclosed size**.

**Headline:** of the 12 programs that paid, **1** beat the base fee cost at every combination (Hyperliquid), **0** did not beat it at any, and for **11** the data can't tell (the weakest yes: Hyperliquid, lowest value 1,766 against a highest cost of 1,100). Against the optimistic cheap cost: **1** beat the cheap cost at every combination (Hyperliquid), **0** did not beat it at any, and for **11** the data can't tell (the weakest yes: Hyperliquid, lowest value 1,766 against a highest cost of 650). With every input at its point value, as published: 5 and 7. The point counts are not a finding; the yes and no rows are.

What the ranges vary:
- `tokens`: the token count, where a source gives another (`tokens_alt_m`).
- `window`: the points window, where a source gives another (`window_alt`).
- `price`: the price at the day-30 mean, the single day-30 close and the first-day close.
- `side`: half of every value, for volume counted once while both sides earned points (limit 2).
- `mixed`: for an allocation that also paid non-traders (`upper_bound = yes`), a lowest value at the sourced minimum trader share (`trader_share_min`), or 0 where none is sourced.
- `incomplete`: a lowest value of 0 where the volume is known to be incomplete or has days missing in the window.
- `unlock`: an unlocked share of 0 to 100 % where the unlock is labelled `assumption`.
- `fee`: the venue fee: other sourced fees (`fee_alt_bps`), and 0 to 2x for a fee labelled `assumption`.
- `maker`: 0 to 2x the 40 % maker stand-in where no maker fee is sourced.
- `slippage`: slippage, an assumption: 0 to 2x.
- `hedge`: the hedge venue and fee: Hyperliquid's sourced schedules and a zero-fee venue, and the hedge spread, an assumption, 0 to 2x.

What they do not vary:
- `volume_read`: a wrong volume sum: the sums cannot be re-checked without DefiLlama's paid API or permission (limit 1).
- `other_recipients`: other recipients where no source shows them: `upper_bound = no` means none was found, not that there were none.
- `wash`: inflated (wash-traded) volume, which lowers every value by an unknown amount.
- `proportionality`: how points were weighted: the figure is an average per million, not what one farmer received.
- `secondary`: values from secondary pages, which are used as stated (`secondary:` in the source field).
- `costs_beyond_fees`: funding, capital, bridging, liquidation, platform risk and market impact when selling.
- `later_prices`: prices after day 33.
- `selection`: candidates not in the lists.

Median USD per 1 M at day 30: 373 among the 12 paid programs; 325 also counting the 3 shut-down programs as 0. The 9 excluded candidates that paid a new token have no figure here and are in neither median. In a sample this small any median moves a lot with one row.

Every non-zero figure divides by one of 12 volume sums that a reader cannot re-check without DefiLlama's paid API or its permission (limit 1).

Facts computed from the table:
- Paid airdrops ranged from 29 (Paradex) to 18,203 (Hyperliquid) USD per 1 M at day 30; 7 of 12 paid less than 1,000.
- For 9 of 12 paid rows no loaded page states that points were earned by trading volume (Hyperliquid, Drift, Avantis, Lighter, Paradex, edgeX, GRVT, SynFutures, Zeta); their figure is per million of volume all the same.
- Days with no value in the volume series inside the window (counted as zero; the range starts at 0): Aster 12, Zeta 7.
<!-- TABLE:END -->

### Candidates not in the table

<!-- EXCLUDED:START -->
| Candidate | Reward | Place under the rule | Tests failed | Tests not checked |
|---|---|---|---|---|
| Backpack | new token | excluded | volume series | price series |
| Bluefin | new token | excluded | volume series | price series |
| ZKX | new token | excluded | price series | allocation source, TGE source, volume series |
| MYX | new token | excluded | — | volume series |
| Jupiter (Jupuary 2025) | existing token | not a candidate | candidate definition: not a perp DEX; rewards in an existing token | — |
| dYdX v4 | existing token | not a candidate | candidate definition: rewards in an existing token | — |
| Kinto | new token | not a candidate | candidate definition: not a perp DEX | — |
| KiloEx | new token | excluded | TGE source | volume series |
| Derive | new token | excluded | volume series | allocation source, TGE source, price series |
| Parcl | new token | not a candidate | candidate definition: a source says points did not come from trading | — |
| ApeX Omni | existing token | not a candidate | candidate definition: rewards in an existing token | — |
| VOOI | new token | excluded | — | TGE source, price series, volume series |
| LogX | new token | excluded | — | TGE source, price series, volume series |
| Aark Digital | new token | excluded | allocation source | TGE source, price series, volume series |

Of the 9 excluded candidates with a new token, 3 fail the volume series test (a search found no series this repo may use) and for 6 it was not checked. The test passes only with a sum in `data/derived.csv`, which needs one of the series read on 2026-11-25 or a venue's own public data: it is a property of this repo's data access, not of the programme.
Named in review and not evaluated (9): RollX, DESK, Merkle Trade, Polynomial, IntentX, Storm Trade, BSX, Drift FUEL, Decibel (`data/not_evaluated.csv`). The lists are not a census.
<!-- EXCLUDED:END -->

Full columns, including the implied FDV at day 30 where the supply is known, are in [`tables/usd_per_million.csv`](tables/usd_per_million.csv); the inputs are in [`data/programs.csv`](data/programs.csv) and [`data/derived.csv`](data/derived.csv). The figures use prices around day 30; today's prices can be far lower.

## Use it

Python 3.9 or later, standard library only. No installs and no API keys. From a fresh clone:

```bash
python3 scripts/build_tables.py --check
python3 -m unittest discover -s tests
```

`--check` writes nothing. Without a local `cache/` it checks the data and the generated text and says that nothing was re-derived from raw data. `./check.sh` runs both commands and then repeats the commands of this section in a fresh copy of the tracked files.

**Calculator: a known airdrop.** The numbers below are Lighter's row: 250 M tokens, a day-30 mean price of 1.719 USD, 1,307,421 M USD of volume and zero fees.

```bash
python3 scripts/usd_per_million.py --tokens-m 250 --price 1.719 --volume-m 1307421 --taker-fee-bps 0
```
```
usd_per_m: 329
cost_base_per_m: 600
cost_base_range: 0-750
cost_cheap_per_m: 250
cost_cheap_range: 0-450
verdict_base: can't tell
verdict_cheap: can't tell
unlocked_pct: 100.0
mode: known_airdrop
note: the verdicts vary the cost assumptions and halve the value (README limit 2); your other inputs are not varied: run once per alternative
```

**Calculator: a program with no token yet.** This program is invented: 30 % of a 1,000 M supply goes to points, 8 M points so far, 200,000 per week, 20,000 M USD of volume in the last 30 days, and 26 more weeks before TGE.

```bash
python3 scripts/usd_per_million.py --points-share 0.30 --supply-m 1000 --points-so-far 8e6 \
  --points-per-week 200000 --volume-30d-m 20000 --taker-fee-bps 2 --weeks-to-tge 26
```
```
  FDV      200 M ->     195 USD per 1 M volume  (base: no, cheap: can't tell)
  FDV      500 M ->     487 USD per 1 M volume  (base: can't tell, cheap: can't tell)
  FDV    1,000 M ->     974 USD per 1 M volume  (base: can't tell, cheap: can't tell)
  FDV    2,000 M ->   1,948 USD per 1 M volume  (base: yes, cheap: yes)
breakeven_fdv_m_base: 821
breakeven_fdv_m_cheap: 339
```
(output trimmed to the scenario lines)

**Prices for any token** (calls DefiLlama's free coins API and prints; writes nothing): `python3 scripts/fetch_prices.py --id lighter --tge 2025-12-30`.

**Re-checking the derived figures.** `python3 scripts/fetch_prices.py --all` downloads prices into an untracked `cache/prices/`; `--check` then re-derives each price and checksum whose raw file is in `cache/prices/`, compares it with `data/derived.csv` and says how many rows it re-derived. Volume sums are re-derived only from a series you may use, saved as `cache/volume/<slug>.csv` with columns `date,volume_usd_thousands` and any date range that covers the window; `--check` then compares the window sum and the SHA-256 of the window slice. The `check` workflow has no cache, so it cannot detect an edited volume in `data/derived.csv`: review such changes by hand.

**With Claude Code.** Open this folder and ask, for example, *"Did farming points on <platform> pay?"* or *"What FDV would <platform>'s token need for farming to break even?"* The skill in [`.claude/skills/airdrop-usd-per-million/SKILL.md`](.claude/skills/airdrop-usd-per-million/SKILL.md) tells Claude how to collect sourced inputs, run the calculator, compare the result with this dataset, and state the limits. Other agents: see [`AGENTS.md`](AGENTS.md). What reviewers tried and what it did: [`ATTACKS.md`](ATTACKS.md).

## Method

- **USD per 1 M** = tokens to points × share unlocked by day 30 × price ÷ volume in USD millions.
- **Volume**: the sum of the daily perps series over the row's window (limit 1).
- **Prices**: DefiLlama coins API, by CoinGecko id. The "close" of a day is the price point nearest 00:00 UTC of the next day, within 6 hours; it is not an exchange's daily close. "First-day close" is the close of the TGE day. "Day 30" is the mean of the closes for days TGE+27 to TGE+33.
- **Fee cost per 1 M**, point value: base = (venue taker fee + 1 bp slippage + 4.5 bps hedge fee + 0.5 bp hedge spread) × 100 USD; cheap = (venue maker fee, or 40 % of the taker fee where no maker fee is sourced, + 1 bp + 1.5 bps maker hedge) × 100 USD. The ranges use the values in [`data/cost_model.json`](data/cost_model.json).
- **Verdicts** are computed over every combination of the varied inputs; see the notes under the table.

## Contributing

Corrections that come with a better source are the most useful contribution. To add a candidate:
1. Add it to `data/excluded.csv` with what you found for each test (`unchecked` where you did not look, `none` where a search found nothing). `--check` says whether the rule puts it in the table.
2. If it passes every test, move it to `data/programs.csv` with a URL in every source column, put a volume series you may use in `cache/volume/<slug>.csv` (not committed), run `python3 scripts/fetch_prices.py --all`, `python3 scripts/build_tables.py --derive` and `python3 scripts/build_tables.py --check`, and open a pull request.

## Data and terms

- **Where each number comes from, and who can check it.**

  | Input | Source | Can a reader check it? |
  |---|---|---|
  | Allocation, TGE date, unlock, window dates, fees | the URL in the row's source field | Yes: open the URL. Fields labelled `assumption:` state no value. |
  | Prices (first-day close, day-30 mean and close) | DefiLlama's free coins API (`coins.llama.fi`) | Yes: `fetch_prices.py --all`, then `build_tables.py --check` |
  | Volume sums (`data/derived.csv`) | DefiLlama daily perps series, read on 2026-11-25 from its public protocol pages with a browser script | Only with DefiLlama's paid API or its permission: save the series as `cache/volume/<slug>.csv`, then `build_tables.py --check` compares sum and checksum |
  | Fee cost | `data/cost_model.json` | Yes: each value names its source or says it is an assumption |

- **DefiLlama.** Its Terms of Use (https://defillama.com/terms, effective 2025-06-24) license the site "for personal, non-commercial purposes" (clause 7). Clause 8 says you agree not to, among other things: "transfer or "mirror" the materials on another server" (8.4); "republish the data in any form without permission" (8.7); "programmatically access any API other than our official public API" (8.9); "copy, scrape, harvest or otherwise exploit the Content & Data for commercial purposes without prior written consent" (8.10); and "use robots, spiders or other automated means to access the Site for any purpose" (8.12). Clause 14 sets "liquidated damages up to USD 100,000 per violation, or the amount of actual damages proven, whichever is greater". Its API docs (https://api-docs.defillama.com/) list `coins.llama.fi` among the free hosts; derivatives volume is served by the paid API.
- **What this repo does.** It does not redistribute DefiLlama's daily series or raw price files, and it ships no tool that reads DefiLlama's web pages. The volume sums were read on 2026-11-25 with a browser script, as limit 1 says; `fetch_prices.py` calls the free coins API. Per program it publishes one window sum, two prices, their dates and SHA-256 checksums, each attributed to DefiLlama.
- **Permission.** Written permission to publish these derived figures was requested from DefiLlama on 2026-11-26. No permission that a reader can check is recorded in this repository.
- **CoinGecko.** Prices are requested from DefiLlama's coins API by CoinGecko ids. CoinGecko's own API terms (https://www.coingecko.com/en/api_terms) restrict redistribution of data obtained from CoinGecko's API; this repo does not call CoinGecko's API. Whether DefiLlama's coins prices originate from CoinGecko was not confirmed.
- Using `fetch_prices.py` is subject to DefiLlama's terms; you are responsible for complying with them.

## License

- Code: [MIT](LICENSE).
- Curated data (`data/programs.csv`, `data/excluded.csv`, `data/not_evaluated.csv`, `data/cost_model.json`): [CC BY 4.0](LICENSE-DATA). Credit "airdrop-ledger".
- `data/derived.csv` and `tables/` hold figures derived from DefiLlama data. This repository does not license them for reuse; see "Data and terms".
