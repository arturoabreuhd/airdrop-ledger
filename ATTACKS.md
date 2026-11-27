# ATTACKS.md

The BLOCKING and IMPORTANT findings of five rounds of blind review (two reviewers per round in rounds 1-4, one in round 5), plus the smaller ones
that led to a change, what the repo does about each today, how big the effect was, and the test that covers it.
The reviewers were AI models (Claude) with no knowledge of the author, told to find a false figure or a statement in
the repo that the code or data does not honour. No human expert has audited the project.

**Fixed** = the false statement or figure is gone and the named test fails if it returns. **Declared** = not fixed; a
stated limit (README "Known limits" or the generated "What they do not vary" list). **Removed** = the feature or
sentence is gone. Tests are in `tests/`; run them with `./check.sh`. Sizes are as measured when the finding was made.

## What no test in this repo covers

- Whether a row matches its source page. Tests check that every required field has a URL, not that the page says it.
- The volume sums. They divide every non-zero figure and cannot be re-derived without DefiLlama's paid API or its
  permission. An edited sum in `data/derived.csv` passes CI (shown by a reviewer: Lighter's sum divided by ten passed
  `--check` and turned Lighter into a "yes").
- Candidates not in any list (`data/not_evaluated.csv` holds the ones reviewers named).
- How an agent words its answer. The skill tells it what to quote; reviewers' test agents mostly followed it.

## Round 1 (version 0.1.0)

| # | Attack | Size | Today | Test |
|---|---|---|---|---|
| R1-1 | "Rebuilds every number from raw data" while volumes were typed by hand | every row | Fixed: volumes come from `data/derived.csv` with checksums; the sentence is gone. The sums themselves are declared not checkable by a reader | `CheckFails.test_committed_files_are_not_stale` |
| R1-2 | "Paid well until September 2025", "every airdrop since then paid less than it costs": Lighter beat the cheap cost | headline | Removed: no period claims; no by-year table (round 4 I7) | `NoHandTypedFigures.test_every_number_outside_generated_blocks_is_an_allowed_and_checked_phrase` |
| R1-3 | Aster's volume had no source | Aster 16,575 → 11,122 | Fixed: sourced series | `CheckFails.test_every_required_source_of_every_row` |
| R1-4 | "Never paid" for live programs; one bold median | 9 rows | Fixed: `not_yet`, `dead`, `paid_unknown`; verdict "not yet" | `NoHandTypedFigures.test_never_paid_is_not_said` |
| R1-5 | GRVT counted locked tokens | GRVT 126 → 51 | Fixed: unlocked share; the share itself is an assumption, varied 0 to 100 % (round 4) | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R1-6 | Fees "from memory" | several rows | Fixed: archived pages or `assumption:`; "from memory" fails `--check` | `CheckFails.test_every_required_source_of_every_row` |
| R1-7 | No inclusion rule; missing programs | coverage | Fixed in round 4: the rule is code | `InclusionRule.*` |
| R1-8 | Calculator accepted a zero price and a share of 32 | crash or nonsense | Fixed; non-finite numbers too (round 4) | `Calculator.test_every_numeric_argument_with_every_impossible_value` |
| R1-9 | Price dates off by one day; ambiguous "close" | small | Fixed: documented convention | `test_core.Prices` |
| R1-10 | Hedging Hyperliquid on Hyperliquid; hedge fee of today for every period | cost | Declared, and varied over Hyperliquid's sourced schedules (round 4) | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R1-11 | Early-weeks file not reproducible | file | Removed | — |

## Round 2 (version 0.2.0)

| # | Attack | Size | Today | Test |
|---|---|---|---|---|
| R2-1 | Malformed CSV line (Aevo, 23 fields) | silent truncation | Fixed: `--check` fails on any line of any data file with the wrong field count | `CheckFails.test_every_line_of_every_csv_with_a_field_too_many_or_too_few` |
| R2-2 | Limit 2 had the direction wrong (double-sided volume) | factor 2 | Fixed; halving is varied in every range | `Ranges.test_every_varied_id_has_an_independent_check` |
| R2-3 | Skill told agents to run a command that fails | procedure | Fixed | `DocumentedCommands.test_every_documented_command` |
| R2-4 | edgeX counted inconsistently (tokens vs window) | 361 → 417 | Fixed | `CheckFails.test_committed_files_are_not_stale` |
| R2-5 | "5 of 11" did not survive the factor 2 | headline | Fixed in round 4: headline is yes / no / can't tell over every varied input | `Ranges.*` |
| R2-6 | TGE dates had no source column | every row | Fixed | `CheckFails.test_every_required_source_of_every_row` |
| R2-7 | Aster, Drift mixed allocations not declared | upper bound | Fixed: `upper_bound`, and the lowest value uses a sourced trader share or 0 | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R2-8 | KiloEx, Zeta, Variational, Derive missing | coverage | Fixed: each placed by the rule | `InclusionRule.test_every_row_of_both_files_is_where_the_rule_puts_it` |
| R2-9 | DefiLlama data republished without reading the terms | legal | Declared: raw series out of the repo; terms quoted; permission requested, none checkable recorded | — |

## Round 3 (version 0.3.0)

| # | Attack | Size | Today | Test |
|---|---|---|---|---|
| R3-1 | The terms section left out the clauses the scraping snippet ran into | legal | Fixed: snippet removed from repo and history; clauses quoted in full (clause 14 completed in round 4) | `SmallClaims.test_scripts_call_no_defillama_host_but_the_free_coins_api` |
| R3-2 | "Mechanical" inclusion rule with discretionary exclusions | rule | Fixed in round 4: `classify()` applied to both files, pass / fail / not checked | `InclusionRule.*` |
| R3-3 | Aevo's options volume missing from the denominator | Aevo | Fixed: `volume_incomplete`, lowest value 0 | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R3-4 | The range varied one uncertainty of several | headline | Fixed in round 4 | `Ranges.*` |
| R3-5 | Rule built in survivorship; a median depended on list length | median | Removed: no median counts unknown values as 0 | `CheckFails.test_committed_files_are_not_stale` |
| R3-6 | `--check` said "all matched" when nothing was re-derived | message | Fixed: says "none of the N paid rows was re-derived" | `FreshCopy.test_use_it_commands_in_a_fresh_copy` |
| R3-7 | "Every row sourced" claimed more than the check proves | claim | Reduced: a URL shows where a fact was looked for; `assumption:` and `secondary:` counted | `CheckFails.test_every_required_source_of_every_row` |
| R3-8 | Hyperliquid's closed alpha left out | 19,881 → 18,203 | Fixed | `CheckFails.test_committed_files_are_not_stale` |
| R3-9 | Commit metadata (author, AI co-author line) | publication | Declared: the author's decision | — |

## Round 4 (version 0.3.0, two reviewers)

| # | Attack | Size | Today | Test |
|---|---|---|---|---|
| R4-B1 | The denominator is not verifiable and was obtained against the source's terms; the CC BY line for derived files meant nothing | every non-zero figure | Declared: README "Data and terms" says who can check each input; `derived.csv` and `tables/` are not licensed for reuse; permission requested on 2026-11-26, none checkable recorded | — |
| R4-B2 | Headline "with every declared uncertainty" ignored upper bounds, the maker stand-in, the hedge and slippage | headline 2–6 / 2–9 was really 1–7 / 1–10 | Fixed: every listed uncertainty is varied; README lists what is and is not varied; each limit is tagged | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation`, `Ranges.test_every_varied_id_has_an_independent_check`, `Limits.test_every_limit_is_tagged_with_known_ids` |
| R4-I1 | Inclusion rule applied unevenly (LogX vs Drift, MYX vs Avantis, Aark's conflict) | Drift moved the median by about 12 % | Fixed: one function for both files; volume criterion "not stated" no longer excludes; secondary pages pass and are labelled; the README says every excluded paid candidate fails the volume test, a property of this repo's data access | `InclusionRule.test_every_combination_of_evidence` |
| R4-I2 | Candidates in neither list (Merkle Trade, Polynomial, IntentX, Storm Trade, BSX, Drift FUEL, Decibel) | median 114.5 → 51 with one more | Declared: `data/not_evaluated.csv`; the "extreme lower bound" median is removed | — |
| R4-I3 | Aster's upper bound left out of the firm count | 2 → 1 firm | Fixed (part of R4-B2) | `Ranges.test_switching_off_one_varied_input_never_widens_the_range` |
| R4-I4 | "Traders only" contradicted by Hyperliquid's own page (affiliate points) | Hyperliquid low end × 0.8 | Fixed: Hyperliquid is `upper_bound` with a sourced minimum trader share; the "traders only" fact is removed; `upper_bound = no` means none found | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R4-I5 | `--check` counted four assumptions; at least five more existed | labels | Fixed: those fields now start with `assumption:` or `secondary:`, and the ranges vary assumed fees and unlocks | `CheckFails.test_every_required_source_of_every_row` |
| R4-I6 | GRVT's 40 % unlock is an example on its page | GRVT up to 2.5x | Fixed: labelled assumption, varied 0 to 100 % | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R4-I7 | By-year table invited a trend reading | presentation | Removed | — |
| R4-N | Clause 14 quoted in part; Paradex start date ignored a stated date; Hyperliquid's pre-March fee missing; StandX shown as 0 | small | Fixed | `CheckFails.test_committed_files_are_not_stale` |
| R4-D | Wash trading, points not proportional to volume, secondary pages, costs beyond fees | unknown | Declared: "What they do not vary" | `Limits.test_every_limit_is_tagged_with_known_ids` |

## Round 5 (version 0.4.0, one reviewer)

The reviewer's own recomputation matched every point value, range, cost range and verdict, and the price checks matched.

| # | Attack | Size | Today | Test |
|---|---|---|---|---|
| R5-B1 | "Secondary pages are labelled" was false: most press and aggregator fields had no label | about twenty fields; no figure changed | Fixed: every cited host is classed official or secondary in code; `--check` fails on an unclassed host or an unlabelled all-secondary field | `SourceLabelsAndRanges.test_every_source_field_of_every_row_with_an_unknown_host_or_without_its_label`, `SourceLabelsAndRanges.test_every_all_secondary_field_is_labelled` |
| R5-B2 | Every "no" depended on hedging at Hyperliquid's fees; the repo's own data cites a zero-fee venue | base 1 / 3 / 8 became 1 / 0 / 11 | Fixed: the hedge is also varied at a zero-fee venue; there is no "no" row left, and the headline says so | `Ranges.test_ranges_and_verdicts_match_the_independent_implementation` |
| R5-I1 | The calculator's scenario "yes" was weaker than the table's and said nothing | README example 974 "yes" | Fixed: the calculator halves the value like the table and prints what it varies in both modes | `Ranges.test_calculator_uses_the_same_costs_and_verdict_rule`, `SourceLabelsAndRanges.test_calculator_says_what_its_verdicts_vary_in_both_modes` |
| R5-I2 | The volume test could only fail for an excluded row, so "all fail" was true by construction | nine candidates | Fixed: `volume_series` column (`none` or `unchecked`); the README gives both counts | `InclusionRule.test_every_combination_of_evidence` |
| R5-I3 | Fees from current undated pages labelled for Orderly but not Lighter or Paradex | two rows medium → low | Fixed: `--check` requires an archived page or the `assumption:` label for every venue fee | `SourceLabelsAndRanges.test_every_paid_fee_without_archive_or_label_is_caught` |
| R5-I4 | `--check` accepted an unlock of 300 %, negative fees and tokens, and an alternative window with no sum | no current row | Fixed | `SourceLabelsAndRanges.test_every_paid_row_with_impossible_numbers`, `SourceLabelsAndRanges.test_every_paid_row_with_an_alternative_window_without_sum_or_after_tge` |
| R5-I5 | The skill was scoped to volume-based programmes while most paid rows are not shown to be | scope | Fixed: the skill's scope matches the inclusion rule and tells the agent to say so | — |
| R5-N | Eleven small findings, not fixed in this version by choice: CI cannot detect an edited price either (no price cache); Hyperliquid's main window includes the weeks between its two phases; Paradex's 300 M alternative may misread its sources and its 1,000 M supply has no URL in the row; LogX's TGE date is in its notes but not in `tge_date`; `--js` is accepted as `--json` but prints text; the generated README table is covered by no licence line; window starts from the series' first day cannot be checked by opening a URL; the checkout action is not pinned | classed small by the reviewer | Declared here | — |

## Passes made before round 5, without a reviewer

| # | What was checked | Today | Test |
|---|---|---|---|
| P-1 | Every number in README, SKILL and AGENTS outside generated blocks | Each is a method constant, a command input or a quotation, and each is checked against the code or data | `NoHandTypedFigures.test_every_number_outside_generated_blocks_is_an_allowed_and_checked_phrase` |
| P-2 | The README examples print what the README shows | Compared line by line | `DocumentedCommands.test_examples_print_what_the_docs_say` |
| P-3 | Installing from a fresh copy | The README "Use it" commands run in a copy of the tracked files and a new virtual environment with no packages; `--check` writes nothing | `FreshCopy.test_use_it_commands_in_a_fresh_copy` |
| P-4 | The calculator and the tables use the same costs | Same function; compared on generated inputs | `Ranges.test_calculator_uses_the_same_costs_and_verdict_rule` |
