# Notes for maintainers

- **`labels=` docstring mismatch**: `EmbeddingAtlasWidget(labels=...)` is documented as accepting the strings
  `"automatic"` or `"disabled"`, or a list of your own label dicts, but passing those strings has no observed
  effect -- leave `labels=` unset to get automatic cluster labels, which is what the page's action-only sentence
  says. Re-check this against the installed `embedding-atlas` version before dropping the note; if upstream
  fixes it, the page's "Auto-generated cluster labels" section can say what the strings do instead.
- **Screenshot environment**: every before/after screenshot on this page that shows the embedding (scatter) map
  was produced with headless Chromium launched as `channel="chromium"` plus `--enable-unsafe-webgpu
  --use-angle=metal`, served from a real `http(s)://` origin (WebGPU needs a secure context; `about:blank`/`data:`
  URLs don't qualify). Re-shooting those screenshots needs the same setup.
- **`examples/data/issues.parquet`**: built by `docs/showcase/issues/embed.py` from public GitHub issues via
  `embedding_atlas.projection.compute_projection()` (real `sentence-transformers` text embeddings, not the
  vector stand-in in `examples/02_compute_projection.py`). Re-run that script to refresh the dataset.
- **`examples/10_selection_summary_stub.py`**: a keyword-frequency stand-in for the release showcase's real LLM
  call (`docs/showcase/issues/summarize.py`, `chatlas.ChatAnthropic(...).chat_async(prompt)`); this guide can't
  call a real LLM (no API keys) so the example keeps the same shape with a local stand-in.
- `### Linked detail cards` and `### Selection summary` (under Reacting to interaction) aren't "Linking widgets"
  patterns -- neither renders a second ipywidget, so per the widget-guide-brief's "section headings must
  describe their content" rule they stayed out of that section even though the original draft grouped them
  with the one true widget-to-widget pairing (`### Feed a plotly chart`).
