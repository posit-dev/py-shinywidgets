# Maintainer notes: pythreejs orrery

Not published. Context for whoever next edits or re-checks this page.

## Re-checking

Click the canvas center (the sun always renders there, since it sits at the scene
origin): **Picked body** should change from its placeholder to `"clicked the sun"`. This
confirms the shared `Picker` resolves clicks to the correct object across re-renders of
the moving scene.
