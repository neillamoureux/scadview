## Why

The current single-light shading creates strong face contrast that can make models feel harsh, while the viewport gives little visual cue that a model is grounded. Softer shading and a subtle shadow could improve readability and depth during routine model inspection.

## What Changes

- Adjust mesh shading to reduce harsh contrast while preserving readable face details and existing color and opacity behavior.
- Add a soft ground shadow at the bottom of the model's enclosing sphere so it remains positioned relative to the model as the camera moves.
- Make the shadow fade or disappear when viewed from below.
- Compare the appearance with representative models and viewport options, including the grid and axes.

## Capabilities

### New Capabilities
- `viewport-rendering`: Requirements for gentler mesh shading and a camera-independent ground shadow.

### Modified Capabilities

## Impact

- Rendering shaders and renderer drawables or passes.
- Viewport visual behavior, including interactions with the grid, axes, transparency, and camera controls.
- No public mesh API or dependency changes are expected.
- Related issue: #180.
