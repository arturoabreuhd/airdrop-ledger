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
