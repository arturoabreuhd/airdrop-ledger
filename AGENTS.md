# AGENTS.md — airdrop-ledger

A record of what perp-DEX points airdrops paid per 1 M USD of volume, compared with the fee cost of generating that volume. Read the README section "What it is / What it is not / Known limits" before you answer anyone with these numbers.

## Layout
- `data/programs.csv`: one row per program (27), with declared alternatives (`tokens_alt_m`, `window_alt`, `fee_alt_bps`). Each row has a status (`paid`, `not_yet` or `dead`), its sources, its window and a `confidence`.
- `data/excluded.csv`: candidates left out, each with the one inclusion test it failed (`failed_test`).
- `data/derived.csv`: per paid program, the volume window sum, the two prices and SHA-256 checksums of the raw series they came from.
- `cache/` (local only, git-ignored): raw prices (`cache/prices/`) and, if you have legitimate access, daily volume series (`cache/volume/`). Not redistributed because of DefiLlama's terms (README "Data and terms").
- `data/cost_model.json`: fee-cost assumptions, each with a note.
- `scripts/build_tables.py`: rebuilds `tables/` and the README table. `--check` fails on a missing source or stale output. `--today` also writes `tables/today.csv` (untracked). `--derive` updates `data/derived.csv` for rows whose raw data is in `cache/`.
- `scripts/fetch_prices.py`: `--all` re-downloads prices into `cache/prices/`; `--current` refreshes only today's price. With no flag it prints usage. `--id <coingecko_id> --tge YYYY-MM-DD` prints the prices for any token.
- `scripts/usd_per_million.py`: the calculator, for a past airdrop or a no-token scenario.
- `.claude/skills/airdrop-usd-per-million/SKILL.md`: the procedure to follow for any "did farming X pay" question, including when **not** to use it.
- `tests/`: `python3 -m unittest discover -s tests`.

## Rules
- Use Python 3.9+ with the standard library only. No dependencies, no API keys.
- Never edit `tables/` or the README table by hand. Change `data/`, then run `build_tables.py`.
- Every fact needs a URL in its row. "From memory" is not a source. An assumption must be labelled as one, and an assumed fee requires `confidence = low`.
- New candidates follow the README inclusion and window rules: in the table with a URL for every input, or in `data/excluded.csv` with the failing input.
- Do not commit raw DefiLlama or price data. Do not scrape DefiLlama's site or add tools that do (its terms 8.10 and 8.12).
- Keep unpaid programs in the data. Call them "not paid yet" (`not_yet`) or "shut down" (`dead`), never "never paid".
- Quote numbers from `tables/` rather than from prose.
- Do not describe or suggest wash trading or self-trading. Not financial advice.

## Test
```bash
python3 scripts/build_tables.py --check
python3 -m unittest discover -s tests
```
