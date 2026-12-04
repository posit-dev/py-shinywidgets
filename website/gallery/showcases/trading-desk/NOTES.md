# Maintainer notes: Live trading desk

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

**Trades matching your filter** should read a count at page load (e.g. `680 / 680`) and
grow a few seconds later (e.g. `880 / 880` after ~2.5s) with streaming on at the default
rate -- confirming it's a real, growing count, not a static display. Switching **Left
viewer layout** to Pivot should visibly regroup the blotter by sector/symbol/side and
change the treemap's labels.
