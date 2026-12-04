# Maintainer notes: Lending Club loans, in plain English

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Checked against independent pandas computations on `data/loans.parquet`:

| Question | Chat answer (claude-haiku-5-5) | pandas |
|---|---|---|
| Which loan purpose has the highest average interest rate? | Renewable Energy, 13.54% (10 loans) | Renewable Energy, 13.543% (10 loans) |
| (lasso) the full-width grade C band, as in the screenshot | 3,284 loans; grade C 2,653 (80.8%), grade B 631 (19.2%); median loan $15,000; median rate 13.6%; median income $64,000; Debt Consolidation 1,753, Credit Card 708, Other 298 | the exact same `loan_id`s read back from the plot and filtered in pandas: an exact match |

A filter matching zero loans (e.g. "Show Vermont loans graded F or G") should not raise --
it zeroes the stat strip and swaps every chart for an empty-state message. Lassoing
nothing, or double-clicking to deselect, should hide the "Ask about" pill rather than
showing "Ask about these 0 loans". `website/_tools/smoke.py` passes both with and
without `ANTHROPIC_API_KEY` set.

## Findings

Model choice: `claude-haiku-5-5` over `claude-sonnet-5-5` -- both answered every test
question correctly, but haiku responded in ~5.4-5.9s against sonnet's ~7.7s for the same
query, and `map-chart-chat` and `issue-atlas` already default to haiku, so this keeps the
gallery consistent. `extra_instructions` asks for a one-sentence answer plus at most 3
bullets and no generic hedging, which both the query answers and the lasso tool's
summaries follow.
