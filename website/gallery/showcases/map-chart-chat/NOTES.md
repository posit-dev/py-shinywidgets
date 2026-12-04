# Maintainer notes: Map + chart + chat

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Ask the chat "what's visible on the map right now?" -- it should call `summarize_view`
and its counts should match the bar chart exactly. Ask it to "fly to the west island" --
the map should recenter and the bar chart should drop to a single "evening" bar.
`shinychat.playwright.ChatController` is useful for driving the chat from Playwright.
