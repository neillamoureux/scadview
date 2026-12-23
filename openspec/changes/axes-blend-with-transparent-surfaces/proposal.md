## Why

The world axes are currently rendered after transparent model surfaces, with
blending disabled and with transparent surfaces excluded from the depth buffer.
As a result, an axis can appear fully opaque on top of a translucent face even
when the axis is physically behind that face. The axes should participate in
the scene's normal depth and alpha compositing so translucent geometry can tint
them naturally.

## What Changes

- Render world axes in a depth-tested pass that occurs before transparent model
  surfaces are composited.
- Preserve opaque geometry occlusion of axes through the existing depth buffer.
- Ensure transparent faces blend over axes when the faces are closer to the
  camera.
- Add regression coverage for transparent faces in front of and behind axes,
  while retaining the opaque-geometry occlusion behavior.
- Define the layering behavior of axis labels separately from the world-axis
  geometry.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `transparent-rendering`: Transparent model surfaces must alpha-composite with
  depth-tested world axes instead of having axes appear as an opaque overlay.

## Impact

- Rendering orchestration in `src/scadview/render/renderer.py`.
- Axis and label render-state handling in the rendering layer.
- Offscreen rendering tests under `tests/render/`.
- No public Python API, mesh contract, or external dependency changes are
  expected.
