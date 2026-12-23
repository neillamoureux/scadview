## Context

The renderer currently submits the complete model, including its translucent
pass, before drawing world axes. Translucent draws keep depth testing enabled
but disable depth writes, so a later axis draw cannot be occluded by a
translucent face. See `proposal.md` and the transparent-rendering delta for the
desired observable behavior.

## Goals / Non-Goals

**Goals:**

- Make world axes participate in normal scene depth ordering.
- Allow translucent model surfaces to blend over axes.
- Preserve the existing transparent-face policy: depth testing remains enabled
  and translucent faces do not write depth.
- Keep opaque model geometry able to occlude axes.

**Non-Goals:**

- Redesigning transparent-face sorting or depth-buffer semantics.
- Changing the public mesh or renderer API.
- Making axis labels world-occluded; labels remain a separate readability
  decision unless tests show the current behavior is coupled to the axis draw.

## Decisions

1. Draw world-axis geometry before the model's translucent pass.

   The smallest compatible change is to expose or arrange the existing model
   renderee phases so opaque geometry is drawn, then axes, then translucent
   geometry. Existing opaque and translucent state setup can remain responsible
   for their respective depth and blend behavior. Drawing axes before the whole
   model would also allow depth occlusion, but would place axes before opaque
   geometry unnecessarily and makes the pass contract less explicit.

2. Keep axis geometry depth-tested with depth writes enabled.

   This lets axes establish depth where they are visible and lets nearer opaque
   model geometry replace them. Turning depth writes off for axes would retain
   the overlay problem for subsequent translucent compositing.

3. Keep axis labels in their existing overlay-style pass initially.

   Labels use separate render-state handling and are intended to remain legible.
   Their behavior will be covered or documented independently rather than
   implicitly changing as a side effect of moving world-axis geometry.

4. Verify with offscreen pixel tests.

   Tests will use controlled geometry and compare pixels where an axis is in
   front of or behind a translucent face, plus an opaque occlusion control.
   This validates compositing and depth behavior without relying on visual GUI
   inspection.

## Risks / Trade-offs

- [Risk] Axes may become less visually prominent through translucent models.
  → Mitigate with explicit regression tests and preserve label visibility.
- [Risk] Reordering existing renderee calls may leak GL state between passes.
  → Mitigate by retaining each renderee's explicit depth, blend, culling, and
  depth-mask setup and testing subsequent draws.
- [Risk] The model renderee currently groups opaque and translucent work behind
  one public `render()` call.
  → Mitigate by introducing the smallest internal phase boundary needed for the
  renderer, without changing the public rendering service boundary.

## Migration Plan

No migration or compatibility work is required. The change is local to the
rendering pipeline and can be rolled back by reverting the render-pass and
regression-test changes.
