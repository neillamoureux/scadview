## 1. Lighting

- **Depends on:** None.
- **Demonstration:** Render the engraved XYZ cube and a representative translucent mesh with the existing and tuned lighting equations. Compare face-to-face brightness, authored RGB, alpha, CAD edges, and engraved details; the tuned result should reduce harsh contrast without changing authored color or opacity.

- [ ] 1.1 Add or adjust executable shader test seams for the lighting equation and verify the tests fail against the current harsh response. Deferred until GPU-backed rendering coverage is available.
- [x] 1.2 Tune diffuse and ambient shading while preserving authored RGB identity and alpha; verify shader tests pass and rendered opaque and translucent examples remain readable.

## 2. Ground Shadow

- **Depends on:** Group 1, so the shadow is evaluated with the finalized lighting response.
- **Demonstration:** Orbit, pan, and zoom around representative models with the ground shadow enabled, then view from below. The footprint should remain attached to the model, scale consistently with it, and fade or disappear from below without obscuring the model.

- [x] 2.1 Add renderer and drawable test stubs for ground-shadow placement, camera visibility, and render ordering; verify the tests fail before implementation.
- [ ] 2.2 Implement a soft, bounds-sized ground footprint with model-relative placement; verify it tracks camera orbit, pan, and zoom and fades or disappears from below.
- [ ] 2.3 Verify shadow blending and ordering with opaque and translucent meshes, grid, and axes using targeted renderer checks or manual viewport captures.

## 3. Visual Review

- **Depends on:** Groups 1 and 2, because the review covers the combined lighting and shadow behavior.
- **Demonstration:** Capture the engraved XYZ cube and representative opaque, translucent, and assembly models with lighting and shadow toggled in combination with grid and axes. Review the captures for surface detail, color and opacity, grounding, overlay readability, and the absence of detached or distracting shadow artifacts.

- [ ] 3.1 Capture representative models including the engraved XYZ cube with lighting and shadow combinations; review surface detail, color, transparency, grid, and axes readability.
- [ ] 3.2 Adjust the lighting curve, shadow footprint, and opacity from visual review; verify the final captures satisfy the viewport-rendering scenarios.
