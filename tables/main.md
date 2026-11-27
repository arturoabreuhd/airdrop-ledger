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
