# Maintainer notes: Which US counties are alike?

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Click a silhouette point to move `k` (e.g. 5 to 6): the map should recolor and the
profile heatmap reflow within about a second, no server error. Click King County, WA: it
should select King County and its five closest matches -- Broomfield County, CO;
Middlesex County, MA; Alameda County, CA; Montgomery County, MD; Bergen County, NJ --
dimming the base map and drawing a ring and line to each, all five listed in the sidebar.
Re-clicking a different k with that county still selected should keep the same five
twins while the segment label and map colors update. `website/_tools/smoke.py` is the
baseline check (it should pass with no server-log errors or page exceptions).
