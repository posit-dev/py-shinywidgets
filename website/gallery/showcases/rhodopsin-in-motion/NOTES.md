# Maintainer notes: Rhodopsin in motion

Not published. Context for whoever next edits or re-checks this page.

## Requirements

Needs `mdtraj`, not in the project's locked venv (harmless to overlay; nothing else in
the venv depends on a specific mdtraj version).

## Re-checking

Click a marker on the RMSD chart's line plot: the frame slider should move (e.g. from
`0` to `20`) and both the chart's reference line and the highlighted residue range in the
3D view should shift to match. Click an atom in the 3D structure: the **Picked atom**
card should identify it (e.g. `TRP 265 chain B`).
