## 1. Correct Opaque Occlusion for Translucent Meshes

- **Depends on:** None.
- **Demonstration:** Render an opaque cube and a semi-transparent red plane arranged so the cube is in front of the plane in one region and beside it in another. Read back the framebuffer: cube pixels match the opaque-only baseline, while uncovered plane pixels blend with the background. Add a second translucent plane and verify both contribute where they overlap.

- [x] 1.1 Add a failing offscreen renderer regression that draws opaque and translucent geometry together; verify opaque foreground pixels remain unchanged and translucent depth does not block later translucent fragments.
- [x] 1.2 Implement an explicit opaque-then-translucent draw sequence with depth testing against opaque geometry and depth writes disabled for translucent draws; verify the offscreen regression passes.
- [x] 1.3 Run the demonstration above and record the opaque-only baseline comparison and overlapping-translucent result.

The [offscreen regression](../../../tests/render/test_transparent_rendering.py)
used a 64 × 64 framebuffer on an Apple M3 Max (OpenGL 4.1 Metal - 91.7).
All 196 cube pixels matched the opaque-only RGB baseline exactly in the mixed
scene. The full depth readback also matched the opaque-only baseline.

At the uncovered overlap pixel (x=36, y=34, measured from the lower left), the
readback showed the red plane blending with the background and both planes
contributing in the mixed scene.

| Scene | RGB |
| --- | --- |
| Cube only | `(0, 0, 0)` |
| Cube and red plane | `(183, 0, 0)` |
| Cube and blue plane | `(0, 0, 164)` |
| Cube and both planes | `(183, 0, 46)` |

Before the fix, both planes produced `(0, 0, 164)` at the overlap because the
blue plane's depth write blocked the later red fragment. The renderer,
mesh-payload, and scene asset validation run passed all 182 tests.

## 2. Preserve Opacity in Shading Modes

- **Depends on:** Group 1, so opacity is evaluated with the corrected opaque/translucent pass.
- **Demonstration:** Render identical zero-alpha and half-alpha meshes over a contrasting opaque background. Capture a baseline with Grid and Edges off, then toggle each mode separately and together. Zero-alpha pixels must remain identical to the background; half-alpha pixels must retain the same compositing opacity while their RGB shading may change.

- [x] 2.1 Add failing shader or framebuffer regressions for zero-alpha and partial-alpha meshes with lighting, Grid, and Edges enabled; verify the tests detect alpha changes caused by shading.
- [x] 2.2 Update fragment shading to apply lighting, Grid, and Edges to RGB while retaining material alpha; verify all opacity regressions pass.
- [x] 2.3 Run the demonstration above and record pixel comparisons with Grid and Edges independently and together.

The [offscreen regression](../../../tests/render/test_transparent_rendering.py)
rendered identical planes over opaque black and white backgrounds in a 64 × 64
framebuffer on an Apple M3 Max (OpenGL 4.1 Metal - 91.7). Lighting was active in
all four modes. The zero-alpha plane matched both backgrounds pixel for pixel.

Half-alpha RGB at (x=32, y=32), measured from the lower left:

| Mode | Over black | Over white | White minus black |
| --- | --- | --- | --- |
| Grid and Edges off | `(82, 17, 0)` | `(209, 144, 127)` | `(127, 127, 127)` |
| Grid only | `(96, 63, 0)` | `(223, 190, 127)` | `(127, 127, 127)` |
| Edges only | `(88, 55, 46)` | `(215, 182, 173)` | `(127, 127, 127)` |
| Grid and Edges | `(94, 78, 46)` | `(221, 205, 173)` | `(127, 127, 127)` |

Subtracting the two composites isolates the background contribution, which
stayed within one 8-bit level of 127 at every covered pixel in all four modes,
as expected for material alpha of 128/255. Before the shader fix, the same
regression failed in all four half-alpha cases and all three zero-alpha cases
with an overlay enabled. All nine offscreen tests passed after the fix.

## 3. Make Transparent Face Rendering Independent of Opaque State

- **Depends on:** Group 1, to establish the transparent pass and depth behavior; independent of Group 2.
- **Demonstration:** Render an open translucent triangle with front and reversed winding, plus a closed translucent shell. View each from both sides after an opaque draw that enables face culling. The documented transparent policy must produce consistent visibility from either winding and leave the next opaque draw's state and output unchanged.

- [x] 3.1 Add failing renderer regressions for front- and back-facing translucent triangles after an opaque draw changes culling; verify both winding cases expose inherited-state behavior.
- [x] 3.2 Set transparent face-culling policy explicitly and restore relevant GL state after the pass; verify winding and state-restoration regressions pass.
- [x] 3.3 Run the demonstration above and record both winding/view directions and the subsequent opaque-draw result.

The [offscreen demonstration](../../../tests/render/test_transparent_rendering.py)
used the 64 × 64 framebuffer on an Apple M3 Max (OpenGL 4.1 Metal - 91.7)
with Grid and Edges disabled. Each translucent draw followed a culling-enabled
opaque draw. The subsequent opaque triangle was submitted with the restored
state. Its center pixel matched the opaque-only baseline in every case.

| View | Winding | Translucent RGB | Opaque-only RGB | Subsequent opaque RGB |
| --- | --- | --- | --- | --- |
| +Z | Counterclockwise | `(164, 0, 0)` | `(0, 255, 0)` | `(0, 255, 0)` |
| +Z | Clockwise | `(22, 0, 0)` | `(0, 0, 0)` | `(0, 0, 0)` |
| −Z | Counterclockwise | `(22, 0, 0)` | `(0, 0, 0)` | `(0, 0, 0)` |
| −Z | Clockwise | `(164, 0, 0)` | `(0, 255, 0)` | `(0, 255, 0)` |

Before the fix, both back-facing cases read `(0, 0, 0)`. The closed red
shell read `(172, 0, 0)` from +Z and −Z with both faces contributing.
With culling enabled, the front face alone read `(164, 0, 0)` from each
direction. All eight offscreen tests passed.

## 4. Integrated Viewport Validation

- **Depends on:** Groups 1, 2, and 3.
- **Demonstration:** In the wx viewport, load a translucent shell around an opaque part and two intersecting colored translucent meshes. Orbit in perspective and orthographic views; toggle Grid, Edges, Axes, Gnomon, and Debug features. Confirm opaque occlusion, stable opacity, both-side visibility, and overlay layering; record any residual sorting artifacts at intersecting surfaces.

- [x] 4.1 Run targeted renderer and mesh-payload tests; verify all affected automated tests pass.
- [x] 4.2 Run the demonstration above and record visual results and remaining limitations.

Automated validation on macOS passed all 201 tests, including the offscreen
OpenGL regressions, without skips. The overlay regression loads actual Debug
feature payloads and checks opaque occlusion, translucent contribution, Axes,
labels, and Gnomon with Grid and Edges enabled. Two gnomon regressions verify
that it appears over opaque and translucent geometry while preserving the
scene depth buffer and viewport.

```sh
uv run pytest -o log_cli=false -ra tests/render tests/test_mesh_payload.py tests/test_native_mesh_payload.py tests/test_scene_assets.py
```

The macOS wx viewport loaded a temporary Trimesh scene with an opaque yellow
box inside a 25%-opacity cyan box shell, 50%-opacity red and blue open panels
crossing at their centers, and a small unmarked magenta box. The shell and its
enclosed part shared a center left of the axes origin. The panels shared a
center right of the origin, with different rotations about Z. The four main
meshes were marked as features.

Captured the wx canvas at the standard XYZ view and at eight 45° orbit steps
in each of perspective and orthographic projection. Grid, Edges, Axes (with
numeric labels), and Gnomon were checked individually and together. Debug
features was toggled on and back off through the frame's action handler.

| Check | Observed in the wx viewport |
| --- | --- |
| Shell and opaque part | The yellow box stayed distinct inside the cyan shell. The front shell tinted the part and rear shell faces remained occluded where the part covered them. |
| Grid and Edges | Grid and triangle edges changed surface shading. The panels and shell still showed the background or geometry behind them. The framebuffer regressions cover exact alpha preservation. |
| Both sides and intersections | Both panels remained visible when viewed from opposite sides, with a thin silhouette near edge-on. The overlap showed both colors, with abrupt changes along triangle boundaries at some orbit angles. |
| Axes, labels, and gnomon | Axes and numeric labels remained visible across translucent regions. The gnomon stayed visible in the lower-left corner and rotated with the camera. Labels were crowded at a few oblique angles. |
| Debug features | In both projections, Debug hid the unmarked magenta box while the four marked meshes and overlays remained visible. After disabling Debug, the perspective viewport matched the 995 × 780 pre-toggle RGB capture pixel for pixel. |

A follow-up wx capture placed a gray panel directly under the entire gnomon.
The panel was rendered at full opacity and at 50% opacity with the same camera
and placement. Counts below compare each panel's Gnomon-on and Gnomon-off
captures against the gnomon drawn over the empty viewport.

| Projection | Reference gnomon pixels | Visible over opaque before / after | Visible over translucent before / after |
| --- | ---: | ---: | ---: |
| Perspective | 352 | 0 / 352 | 352 / 352 |
| Orthographic | 337 | 13 / 337 | 337 / 337 |

After isolating the gnomon draw from scene depth testing, all three lines were
visible over both materials in both projections. The toggle changed only
pixels in the reference gnomon footprint.

The intersection changes are a limitation of sorting whole triangles for alpha
blending. This check inspected discrete canvas captures from one macOS viewport
configuration. Live mouse interaction, animation smoothness, and other
platforms remain unverified.
