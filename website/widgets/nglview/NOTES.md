# nglview guide notes

- Every `NGLWidget` starts background threads that poll forever in a notebook; shinywidgets stops them when the
  widget closes instead of leaking a pair per re-render. nglview also constructs a process-global color-scheme
  registry at import time, which shinywidgets exempts from Shiny's "no widgets outside a session" rule (the same
  treatment as lonboard's own process-global registry).
- nglview issues many of its own update calls (representation changes, frame scrubbing) from a background
  thread rather than the main one; this only lands safely under `shiny>=1.9`, which is shinywidgets' own minimum
  pinned version, so every supported install already has it.
- `camera_orientation()` is opt-in because nglview streams the orientation matrix to Python continuously while
  the camera moves; shinywidgets gates it behind `listen_to` (or `native_events=True` app-wide) to avoid
  flooding sessions that don't need it. The underlying `_camera_orientation` trait is private API upstream
  (nglview's docs call camera control "unstable"), but it has been stable across the versions this integration
  has tracked.
