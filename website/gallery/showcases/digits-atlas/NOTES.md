# Maintainer notes: Handwritten digits, with the average of your selection

Not published. Context for whoever next edits or re-checks this page.

## Requirements

Needs `scikit-learn` (for `load_digits()` and PCA), not in the project's locked venv.
Testing the canvas lasso needs a WebGPU-capable browser; headless Chromium needs
`--enable-unsafe-webgpu --use-angle=metal`, served over a secure context (e.g.
`http://localhost`).

## Re-checking

Click the "3" bar in the digit histogram: the selection should narrow from `1,797 of
1,797` to `183 of 1,797`, and the average-digit image should change from a blurry
superposition of all ten digits to a recognizable blurry "3". Arm the embedding canvas's
rectangle-selection mode in the toolbar first, then drag a box over a cluster: the
selection should narrow (e.g. to `684 of 1,797`) with the digit breakdown updating to
match. `website/_tools/smoke.py` is the baseline check.

## Findings

The canvas's selection gesture only works once the toolbar's selection mode is armed; a
plain drag pans instead.
