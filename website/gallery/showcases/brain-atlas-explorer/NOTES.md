# Maintainer notes: Brain atlas explorer

Not published. Context for whoever next edits or re-checks this page.

## Requirements

Needs `nibabel` (used for affine math), not in the project's locked venv. The app also
fetches the MNI152 template and AAL atlas images from niivue.com at startup.

## Re-checking

Selecting a landmark from the dropdown should move the crosshair, but the region/MNI
coordinate card should stay on its placeholder text -- see Findings. A real click on the
canvas should populate the region card, e.g. `"Occipital Sup L", MNI (-14, -88, 10) mm`.
`website/_tools/smoke.py` is the baseline check.

## Findings

`location()` only fires on a real user click, not when Python sets `scene.crosshair_pos`
(as the landmark dropdown does). So selecting a landmark from the dropdown moves the
crosshair but leaves the region card on its placeholder until the user clicks the canvas
themselves.
