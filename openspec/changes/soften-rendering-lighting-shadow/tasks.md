## 1. Lighting

- **Depends on:** None.
- **Demonstration:** Render the engraved XYZ cube and a representative translucent mesh with the existing and tuned lighting equations. Compare face-to-face brightness, authored RGB, alpha, CAD edges, and engraved details; the tuned result should reduce harsh contrast without changing authored color or opacity.

- [x] 1.1 Add or adjust executable shader test seams for the lighting equation and verify the tests fail against the current harsh response.
- [x] 1.2 Tune diffuse and ambient shading while preserving authored RGB identity and alpha; verify shader tests pass and rendered opaque and translucent examples remain readable.

## 2. Ground Shadow

- **Depends on:** Group 1, so the shadow is evaluated with the finalized lighting response.
- **Demonstration:** Orbit, pan, and zoom around representative models with the ground shadow enabled, then view from below. The footprint should remain attached to the model, scale consistently with it, and fade or disappear from below without obscuring the model.

- [x] 2.1 Add renderer and drawable test stubs for ground-shadow placement, camera visibility, and render ordering; verify the tests fail before implementation.
- [x] 2.2 Implement a soft, bounds-sized ground footprint with model-relative placement; verify it tracks camera orbit, pan, and zoom and fades or disappears from below.
- [x] 2.3 Verify shadow blending and ordering with opaque and translucent meshes, grid, and axes using targeted renderer checks or manual viewport captures.

## 3. Visual Review

- **Depends on:** Groups 1 and 2, because the review covers the combined lighting and shadow behavior.
- **Demonstration:** Capture the engraved XYZ cube and representative opaque, translucent, and assembly models with lighting and shadow toggled in combination with grid and axes. Review the captures for surface detail, color and opacity, fixed placement at the enclosing sphere's bottom, overlay readability, and shadow ordering.

- [x] 3.1 Capture representative models including the engraved XYZ cube with lighting and shadow combinations; review surface detail, color, transparency, grid, and axes readability.
- [x] 3.2 Adjust the lighting curve and horizontal footprint from visual review while preserving the enclosing-sphere placement and the original shadow opacity. Verify the final captures satisfy the viewport-rendering scenarios.

### Visual review record

The [baseline model captures](visual-review/baseline-models.webp) show the engraved
XYZ cube, a saturated orange bored plate, a translucent blue shell, and an
assembly with opaque supports and a translucent cover. The offscreen review used
the production renderer on Apple M3 Max OpenGL 4.1. It covered all 16 combinations
of lighting, shadow, grid, and axes per model. Lighting and shadow were toggled
in the capture harness.

The baseline lighting revealed the engravings and bore, but the darkest faces
lost detail and the orange highlights shifted toward yellow as red clipped.
The shell and cover blended with the scene. The surface grid and axes remained
visible, though the dark shadow reduced contrast around axis markings.

The [baseline camera captures](visual-review/baseline-camera.webp) show the cube
and assembly in perspective and orthographic views. The footprints followed the
models through orbit, pan, and zoom and disappeared from below. At low angles,
the sphere-tangent ground plane left a visible gap beneath wide models. The gap
and the 70% peak shadow opacity are intentional.

The [final model captures](visual-review/final-models.webp) show softer shading
with readable engravings and bore detail, recognizable colors, and the grid and
axes visible over the grounded scenes. Visual feedback prompted a modest lift
for dim faces. The darkest faces now receive 66% of authored RGB, up from 58%,
and faces with normals perpendicular to the light receive 83%, up from 79%.
Fully lit faces receive 100%. GPU pixel tests confirmed the RGB ratios and alpha,
including the translucent rendering path.

The [final camera captures](visual-review/final-camera.webp) show the footprint
staying at the bottom of the enclosing sphere throughout orbit, pan, and zoom.
The footprint follows the horizontal proportions more closely on wide models.
The largest background change across these camera poses was 137 of 255 levels,
matching the baseline. Near the horizon it was at most nine levels, and views
from below matched the shadow-disabled images.
Native-window interaction and overlay legibility at other display scales remain
manual review items.
