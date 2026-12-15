## 1. Correct Opaque Occlusion for Translucent Meshes

- **Depends on:** None.
- **Demonstration:** Render an opaque cube and a semi-transparent red plane arranged so the cube is in front of the plane in one region and beside it in another. Read back the framebuffer: cube pixels match the opaque-only baseline, while uncovered plane pixels blend with the background. Add a second translucent plane and verify both contribute where they overlap.

- [ ] 1.1 Add a failing offscreen renderer regression that draws opaque and translucent geometry together; verify opaque foreground pixels remain unchanged and translucent depth does not block later translucent fragments.
- [ ] 1.2 Implement an explicit opaque-then-translucent draw sequence with depth testing against opaque geometry and depth writes disabled for translucent draws; verify the offscreen regression passes.
- [ ] 1.3 Run the demonstration above and record the opaque-only baseline comparison and overlapping-translucent result.

## 2. Preserve Opacity in Shading Modes

- **Depends on:** Group 1, so opacity is evaluated with the corrected opaque/translucent pass.
- **Demonstration:** Render identical zero-alpha and half-alpha meshes over a contrasting opaque background. Capture a baseline with Grid and Edges off, then toggle each mode separately and together. Zero-alpha pixels must remain identical to the background; half-alpha pixels must retain the same compositing opacity while their RGB shading may change.

- [ ] 2.1 Add failing shader or framebuffer regressions for zero-alpha and partial-alpha meshes with lighting, Grid, and Edges enabled; verify the tests detect alpha changes caused by shading.
- [ ] 2.2 Update fragment shading to apply lighting, Grid, and Edges to RGB while retaining material alpha; verify all opacity regressions pass.
- [ ] 2.3 Run the demonstration above and record pixel comparisons with Grid and Edges independently and together.

## 3. Make Transparent Face Rendering Independent of Opaque State

- **Depends on:** Group 1, to establish the transparent pass and depth behavior; independent of Group 2.
- **Demonstration:** Render an open translucent triangle with front and reversed winding, plus a closed translucent shell. View each from both sides after an opaque draw that enables face culling. The documented transparent policy must produce consistent visibility from either winding and leave the next opaque draw's state and output unchanged.

- [ ] 3.1 Add failing renderer regressions for front- and back-facing translucent triangles after an opaque draw changes culling; verify both winding cases expose inherited-state behavior.
- [ ] 3.2 Set transparent face-culling policy explicitly and restore relevant GL state after the pass; verify winding and state-restoration regressions pass.
- [ ] 3.3 Run the demonstration above and record both winding/view directions and the subsequent opaque-draw result.

## 4. Integrated Viewport Validation

- **Depends on:** Groups 1, 2, and 3.
- **Demonstration:** In the wx viewport, load a translucent shell around an opaque part and two intersecting colored translucent meshes. Orbit in perspective and orthographic views; toggle Grid, Edges, Axes, Gnomon, and Debug features. Confirm opaque occlusion, stable opacity, both-side visibility, and overlay layering; record any residual sorting artifacts at intersecting surfaces.

- [ ] 4.1 Run targeted renderer and mesh-payload tests; verify all affected automated tests pass.
- [ ] 4.2 Run the demonstration above and record visual results and remaining limitations.
