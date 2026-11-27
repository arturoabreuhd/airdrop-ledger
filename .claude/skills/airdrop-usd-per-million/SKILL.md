---
name: airdrop-usd-per-million
description: Measure how many USD a perp-DEX points program's airdrop paid (or, for a program with no token yet, would pay at a given FDV) per 1 M USD of trading volume, and compare it with the fee cost of generating that volume and with the airdrop-ledger dataset. Use when someone asks whether farming points on a derivatives exchange paid or would pay, what a past airdrop paid per million traded, or what FDV a token needs for volume farming to break even. Do not use for spot DEX, NFT, testnet, social-task or staking airdrops, or for predicting a token's price.
---

# Airdrop USD per million

You answer one question: **for each 1 M USD traded during a points program, how many USD did the airdrop pay (or would it pay at a given FDV), and is that more than the fees needed to trade that million?** Work from this repository. Everything runs with `python3`, with no installs and no API keys.

## 0. Scope: check it first

Use this skill for **points programs on perpetual-futures (derivatives) DEXs.** Whether points tracked trading volume is shown per row (`volume_criterion` in `data/programs.csv`): for most paid rows no page states it, so say so when you compare a volume-based program with them.

Outside that scope, say so in your first sentence. Then either stop, or run the arithmetic only if the user insists, labelled "outside the dataset's scope":
- spot DEX, NFT, testnet, social-task, staking or restaking airdrops;
- "what will the token price be?" — this repo records past payouts and runs FDV scenarios, it does not forecast;
- "how much will *I* get?" — figures are averages per million across all volume; programs weight other things and strip "abnormal" volume;
- full profitability of a strategy — the cost here is fees and slippage only.

**A program listed in `data/excluded.csv`** (for example Backpack): say the dataset gives no figure, and give the tests it failed or that were not checked, from the "Candidates not in the table" block of `tables/main.md`. Compute nothing unless the user insists. If they do, label every number "outside the dataset, not comparable" and name each assumption. **A program in `data/not_evaluated.csv`**: say it was named in review and not evaluated; the dataset says nothing about it.

Never describe or suggest wash trading, self-trading or Sybil farming. Venues prohibit them and they may be illegal.

## 1. Collect inputs, each with a source

Write the URL or document next to every number. If a number has no source, call it an **assumption** in your answer. Numbers the user gives you count as **user-provided**: use them, say so, and do not present them as verified. If you cannot browse, say which inputs you could not check. Do not invent allocations, dates, volumes or fees.

**A past airdrop**
- `tokens_m`: tokens allocated to **trading points** (millions). If the allocation also pays LPs, referrals, vaults, NFT holders or other users, say so and call the result an **upper bound**.
- `unlocked_pct`: share of those tokens liquid by day 30. Check the official tokenomics or claim page for vesting. If nothing is found, say the unlock is unknown and run the calculator at 100 and at a low value you name.
- `price`: for a program in the dataset, use `price_first_day_close` and `price_30d_mean` from `data/derived.csv` (no network needed). Otherwise run `python3 scripts/fetch_prices.py --id <coingecko_id> --tge YYYY-MM-DD` (it only prints). It shows the first-day close and the day-30 mean (the mean of the closes on days 27–33). Lead with the day-30 mean. For a program in the dataset the id is in `data/programs.csv`. Otherwise take it from the token's CoinGecko page URL and check that the symbol matches. A wrong id that exists returns some other token's price without any error.
- `volume_m`: USD volume over the points window (millions). DefiLlama's derivatives API is paid (HTTP 402). For a program in the dataset, use `volume_usd_m` from `data/derived.csv`. Otherwise use the venue's own public data or a dated press figure, and say which. Do **not** scrape DefiLlama's web pages or use any automated means on its site: its terms prohibit it (README "Data and terms"); its derivatives volume is a paid API. If no usable volume exists, say the figure cannot be computed. If the user points out that the dataset's own volume series were read from DefiLlama's pages on 2026-11-25, agree: the README discloses it, no permission that a reader can check is recorded, and that is why no new series are added that way. Apply the README window rule and say which end dates came from a source and which from the rule. If your volume figure counts each trade once and both counterparties earned points, say the result may be about half for a farmer and also report it at half. If the figure already counts both sides, use it as is. If you cannot tell, report both. If the only figure is company-reported, call it a floor for volume, which makes the USD per 1 M a ceiling.
- `taker_fee_bps` and, if published, `maker_fee_bps`: the venue's base fees during the program (official fee page, or its web.archive.org snapshot).
- If two sources disagree (allocation, window, fee), compute both and report the range; do not pick one silently.
- If you cannot find an input at all, the answer for that program is "can't tell", with the missing input named. That is a complete answer; do not fill the gap with a guess.

**A program with no token yet (scenario)**
- share of supply for points (`--points-share`, a fraction such as 0.30), total supply, points emitted so far, points per week now, the platform's last-30-day volume, and the taker fee;
- FDV scenarios: `--fdv-m 200,500,1000,2000` (USD millions, comma-separated; that list is also the default). Price = FDV ÷ total supply;
- `--unlocked-pct` if the tokenomics say part of the points allocation vests;
- **weeks of emission still expected before TGE** (`--weeks-to-tge`). If the user gives a date or "about N months", convert it (1 month ≈ 4.3 weeks) and also run 0 and 26. If unknown, run 0 and 26. Report every run: points emitted later dilute today's points, so 0 gives only a floor for the breakeven FDV.

## 2. Run the calculator

```bash
python3 scripts/usd_per_million.py --tokens-m 250 --price 1.719 --volume-m 1307421 --taker-fee-bps 0
# -> usd_per_m: 329; cost_base_range: 0-750; cost_cheap_range: 0-450; verdict_base: can't tell

python3 scripts/usd_per_million.py --points-share 0.30 --supply-m 1000 --points-so-far 8e6 \
  --points-per-week 200000 --volume-30d-m 20000 --taker-fee-bps 2 --weeks-to-tge 26
# -> breakeven_fdv_m_base: 821; breakeven_fdv_m_cheap: 339  (an invented program)
```

Add `--unlocked-pct` when part of the allocation is locked. The calculator's verdicts (`yes` / `no` / `can't tell`) vary the cost assumptions and halve the value (limit 2), as the table does; your other inputs are not varied, so run it once per alternative and report the range. A scenario uses today's points-per-volume rate, while dataset rows are averages over a whole window; say so when you compare them. The calculator rejects impossible inputs with a message, for example a price of 0, a non-finite number or a points share above 1. Fix the input; do not work around the check.

How the numbers are built:
- `USD per 1 M = tokens to points × unlocked share × price ÷ volume in millions`.
- **Base cost** = venue taker fee + slippage + a taker hedge on a second venue; **cheap cost** = the venue maker fee (`--maker-fee-bps`; 40 % of the taker fee if none is published) + slippage + a maker hedge. The cheap cost is optimistic. Point values and ranges come from `data/cost_model.json`; README "Method" gives them.
- Both are **fee costs only**. For a zero-fee venue that earns on spread, pass a sourced average spread as `--taker-fee-bps`. If you have none, keep 0 and say the cost is a floor.

## 3. Compare with the dataset

Run `python3 scripts/build_tables.py --check` (it only verifies), then read `tables/main.md`, `tables/summary.json` and `tables/usd_per_million.csv`. Quote numbers from those files, not from memory or from this skill. When you compare:
- say where the result falls among the paid programs. Give the dataset's verdict counts as they are: `base_yes` beat the base cost at every combination of the varied inputs, `base_no` at none, and for `base_cant_tell` the data can't tell (same for cheap). If the user wants one number, give `base_yes` and `base_no` and say the rest can't be told; `beats_base_as_published` is the count with every input at its point value and is not a finding;
- for a program in the dataset, quote its verdict from the table (`verdict_base`, `verdict_cheap`: yes / no / can't tell) and its range, and say which inputs the ranges do not vary (`not_varied` in `summary.json`, explained under the README table). The range already includes halving (limit 2), so do not halve again;
- for a scenario, compare the breakeven FDV (base and cheap) with the implied FDVs of past airdrops in `tables/usd_per_million.csv` (`fdv_30d_usd_m`; blank where the supply is not sourced). Say how many of the paid programs with a sourced supply (the denominator; not all have one) landed above it. That is a comparison, not a forecast;
- report the medians (`median_paid_only`, `median_paid_and_dead_as_0`) and, separately, how many listed programs have not paid yet (`not_yet`), how many excluded candidates paid a token with no figure here (`excluded_new_token`) and how many were named but not evaluated (`not_evaluated`). Do not compute a median that counts not-yet or excluded programs as 0: their values are unknown. Programs with no token yet **have not paid yet**; do not say they "never" paid;
- do not present any before/after split or trend by year. The sample is small and hand-picked.

## 4. Answer

State these in order:
1. The USD per 1 M at day 30, and at first-day close. For a scenario: the breakeven FDV, base and cheap, and the weeks-to-TGE you assumed.
2. The fee cost it is compared with.
3. Where it sits in the dataset.
4. How many of your inputs are official, press or assumed. Give a low–high range when volume, the window or the allocation is uncertain.
5. These caveats:
   - points are rarely proportional to volume, so the figure is an average and probably more than a pure volume farmer got;
   - programs without a token may never pay, and a program that pays 0 still cost its fees;
   - platform risk: a hack or shutdown can lose the deposit;
   - wash trading and self-trading are prohibited;
   - this is arithmetic on public data, not financial advice.

## 5. Adding a program to the dataset

Only if the user asks.
1. Add the program to `data/excluded.csv` with what you found for each inclusion test (`unchecked` where you did not look, `none` where a search found nothing). `--check` says whether the rule puts it in the table; only then move it to `data/programs.csv`.
2. Add a row to `data/programs.csv` with a source in every source column. A fee you assume needs `confidence = low`.
3. Run `python3 scripts/fetch_prices.py --all`.
4. Put a volume series you may use in `cache/volume/<slug>.csv` (columns `date,volume_usd_thousands`; not committed). Without one, the program fails the volume test and stays in `data/excluded.csv`.
5. Run `python3 scripts/build_tables.py --derive`, then `python3 scripts/build_tables.py --check`.
6. Declare alternatives (`tokens_alt_m`, `window_alt`, `fee_alt_bps`) with `alternatives_source` when sources disagree. Start a source field with `assumption:` when no page states the value, and with `secondary:` when it comes from a press or aggregator page.
7. A program without a token is `not_yet`. One that shut down or cancelled its token is `dead`, or `paid_unknown` if it paid something of undisclosed size.
