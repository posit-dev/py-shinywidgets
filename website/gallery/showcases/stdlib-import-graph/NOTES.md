# Maintainer notes: Python stdlib import graph

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Click the "os" node: the sidebar should change from `"import asyncio"` (28 modules, 1
importer) to `"import os"` (0 modules, 28 importers), confirming `selected_node` fires on
a genuine click and the full round trip (click -> `.read()` -> sidebar selectize ->
re-render -> recolored graph) works.
