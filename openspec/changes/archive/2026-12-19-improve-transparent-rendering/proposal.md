## Why

Transparent meshes can obscure later geometry, appear despite zero material opacity, or disappear depending on inherited render state. Correct transparency is important for ordinary colored meshes and feature-debug views; resolving these defects first also establishes a sound baseline for assessing remaining sorting artifacts.

## What Changes

- Define explicit opaque and translucent rendering behavior, including depth testing, depth writes, and face culling.
- Preserve material opacity through lighting, grid, and edge shading.
- Keep transparent geometry composited over opaque geometry and maintain predictable layering for scene overlays.
- Add regression coverage for transparency and render-state behavior, plus documented visual checks.
- Defer order-independent transparency techniques unless sorted transparency remains inadequate after correctness fixes.

## Capabilities

### New Capabilities

- `transparent-rendering`: Correct, predictable compositing of translucent meshes with opaque geometry and shading modes.

### Modified Capabilities

- `mesh-payload-transfer`: Clarify and strengthen the existing requirement for preserving transparency ordering in payload-based rendering.

## Impact

- Affects the renderer's opaque and translucent draw paths, fragment shading, and related render tests.
- Does not change the public mesh API or add dependencies.
- Requires GPU-backed regression coverage where available and manual viewport validation for visual layering.
