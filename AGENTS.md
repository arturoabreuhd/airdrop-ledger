# AGENTS.md — airdrop-ledger

A record of what perp-DEX points airdrops paid per 1 M USD of volume, compared with the fee cost of generating that volume. Read the README section "What it is / What it is not / Known limits" before you answer anyone with these numbers.

## Layout
- `data/programs.csv`: one row per program, with declared alternatives (`tokens_alt_m`, `window_alt`, `fee_alt_bps`) and the inclusion facts (`product`, `volume_criterion`). Status `paid`, `not_yet`, `dead` or `paid_unknown`; sources, window and a `confidence`.
- `data/excluded.csv`: candidates not in the table, with what was found for each inclusion test. The rule itself is `classify()` in `scripts/build_tables.py`; the generated block in README lists the tests each candidate failed or that were not checked.
- `data/not_evaluated.csv`: candidates named in review and not evaluated.
- `data/derived.csv`: per paid program, the volume window sum, the prices and SHA-256 checksums of the raw series they came from.
- `cache/` (local only, git-ignored): raw prices (`cache/prices/`) and, if you have legitimate access, daily volume series (`cache/volume/`). Not redistributed because of DefiLlama's terms (README "Data and terms").
- `data/cost_model.json`: fee-cost point values, sourced alternatives and labelled assumptions.
- `scripts/build_tables.py`: rebuilds `tables/` and the generated README blocks. `--check` writes nothing and fails on a data problem or stale output. `--derive` updates `data/derived.csv` for rows whose raw data is in `cache/`.
- `scripts/fetch_prices.py`: `--all` downloads prices into `cache/prices/`. `--id <coingecko_id> --tge YYYY-MM-DD` prints the prices for any token. With no flag it prints usage.
- `scripts/usd_per_million.py`: the calculator, for a past airdrop or a no-token scenario.
- `.claude/skills/airdrop-usd-per-million/SKILL.md`: the procedure to follow for any "did farming X pay" question, including when **not** to use it.
- `ATTACKS.md`: what blind reviewers tried, what it did, and the test that covers it.
- `tests/`: `python3 -m unittest discover -s tests`. `check.sh` runs everything.

## Rules
- Use Python 3.9+ with the standard library only. No dependencies, no API keys.
- Never edit `tables/` or the README table by hand. Change `data/`, then run `build_tables.py`.
- Every source field needs a URL (`--check` enforces it for the required ones). "From memory" is not a source. A value no page states starts with `assumption:`, one from a press or aggregator page with `secondary:`. An assumed fee requires `confidence = low`.
- New candidates go to `data/excluded.csv` first, with what was found for each test; `--check` says where the inclusion rule puts them.
- No figure is typed by hand in README, SKILL or AGENTS outside a generated block or a command example; `tests/test_claims.py` checks it.
- Do not commit raw DefiLlama or price data. Do not scrape DefiLlama's site or add tools that do (its terms 8.10 and 8.12).
- Keep unpaid programs in the data. Call them "not paid yet" (`not_yet`) or "shut down" (`dead`), never "never paid". "Can't tell" is an answer.
- Quote numbers from `tables/` rather than from prose.
- Do not describe or suggest wash trading or self-trading. Not financial advice.

## Test
```bash
./check.sh
```
