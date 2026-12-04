# Maintainer notes: The Shiny issue atlas

Not published. Context for whoever next edits or re-checks this page.

## Requirements

Testing the map needs a WebGPU-capable browser; headless Chromium needs
`--enable-unsafe-webgpu --use-angle=metal`. Summarize selection needs a live
`ANTHROPIC_API_KEY`.

## Re-checking

Shift-drag a selection box over a dense cluster: it should narrow the point count (e.g.
from `6,088` to `1,492`) and populate the "Asked twice" list with real issue pairs (e.g.
py-shiny #1770 next to the older shiny #2922 it echoes). Click **Summarize selection**: it
should return an on-topic Claude summary of the selected issues.
