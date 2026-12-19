## Context

See `proposal.md` for motivation and the change specs for observable requirements. The renderer currently batches translucent triangles and sorts them back to front. Existing inspection identified defects in depth-write configuration, alpha handling in shading, and inherited face-culling state. The renderer and its shaders own these behaviors; public mesh and loader contracts need not change.

## Goals / Non-Goals

**Goals:**
- Separate opaque and translucent draw-state setup clearly.
- Preserve depth testing against opaque geometry while preventing translucent draws from updating the depth buffer.
- Keep material alpha independent from RGB shading adjustments.
- Make transparent face-culling policy explicit and predictable.
- Test behavior through renderer seams, including real framebuffer checks where the test environment supports them.

**Non-Goals:**
- Replace sorted transparency with weighted blended transparency or depth peeling.
- Eliminate all artifacts from intersecting transparent surfaces.
- Change the public mesh API, mesh payload format, or loader protocol.
- Optimize camera-driven sorting and GPU buffer lifetime in this change.

## Decisions

### Retain sorted alpha blending and make the passes explicit

Keep the existing back-to-front triangle ordering. Render opaque geometry first, then translucent geometry with depth testing against opaque depth enabled and framebuffer depth writes disabled. Configure and restore relevant GL state at the pass boundary rather than relying on state left by another drawable. This addresses the confirmed depth interaction without introducing additional framebuffers or approximation choices. The known limitation is that a global triangle order cannot correctly handle every intersecting surface.

### Preserve alpha through shading

Treat payload/material alpha as the opacity used for compositing. Lighting, grid, and edge effects may adjust RGB while retaining alpha. This prevents visualization overlays from making zero-opacity geometry visible or silently making translucent geometry more opaque.

### Disable face culling for transparent draws

Disable face culling for the transparent pass and restore the prior state afterward. This makes both sides of translucent surfaces visible regardless of the opaque pass's state. Cover both face windings in renderer tests; two-sided rendering may add overdraw for closed meshes, which is preferable here to camera-dependent missing surfaces.

### Validate at both framebuffer and viewport levels

Use unit tests for sorting/state decisions and offscreen framebuffer readback tests for depth and composited color where GL is available. Manually inspect the wx viewport for axes, labels, gnomon, and debug-feature layering, since offscreen checks do not establish final visual correctness.

## Risks / Trade-offs

- Disabling depth writes can change interactions with later scene overlays → define draw order for axes and labels and verify it in both tests and the viewport.
- Two-sided rendering adds overdraw for closed transparent meshes → accept this bounded cost for correct visibility and verify representative models in the viewport.
- Sorted blending remains incorrect for some intersecting surfaces → document the limitation and consider order-independent methods in a separately measured change.
- GPU-backed tests may be unavailable on some CI hosts → keep deterministic non-GL tests and make environment-dependent framebuffer checks explicit.
