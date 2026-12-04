# Maintainer notes: Chemical explorer

Not published. Context for whoever next edits or re-checks this page.

## Requirements

No extra packages beyond `shinywidgets[mols2grid]` + `shinywidgets[plotly]` -- RDKit
ships with mols2grid.

## Re-checking

Click a molecule's image in the grid (the `.m2g-callback` cell mols2grid adds under
`clicks=True`). The "Click a molecule" card should switch from its placeholder to a real
RDKit depiction and descriptor line, e.g. `MW 86.2 LogP 2.44 LogS -3.68`.
`website/_tools/smoke.py` is the baseline check.
