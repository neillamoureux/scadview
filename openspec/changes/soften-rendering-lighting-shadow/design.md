## Context

See proposal.md for motivation and specs/viewport-rendering/spec.md for user-visible requirements. The main mesh fragment shader currently applies one directional term to mesh color. Renderer owns the OpenGL context, shaders, camera, and drawables, and opaque geometry is rendered through the main mesh program.

## Goals / Non-Goals

**Goals:**
- Keep lighting changes in the rendering layer and preserve mesh alpha.
- Render a subtle ground shadow in model space so camera transforms naturally affect its viewport position and apparent shape.
- Keep shadow rendering independent from mesh payload and user module contracts.

**Non-Goals:**
- Physically based materials, multiple user-configurable lights, or a general lighting control panel.
- Accurate cast shadows for every concavity and overlapping component in arbitrary assemblies.

## Decisions

- Tune the existing diffuse response first, using a restrained brightness range and a small ambient contribution. This keeps flat-shaded CAD faces legible and avoids introducing a material system.
- Prototype the ground shadow as a soft elliptical footprint sized from model bounds and placed just beneath the model's lower Z extent. This avoids a shadow-map pass and keeps the implementation lightweight. A blurred silhouette can be considered later if the footprint fails representative assembly cases.
- Draw the shadow as a dedicated renderer-owned drawable before opaque geometry, with depth and blending configured so it sits on the ground plane and does not replace mesh rendering. Evaluate ordering against the existing grid and axes.
- Derive visibility from the camera direction relative to the ground plane. Fade the shadow near the horizon and suppress it when viewed from below to avoid a detached-looking projection.
- Preserve authored mesh alpha by applying lighting only to RGB. Validate transparent meshes because their sorting and blending already use a separate path.

## Risks / Trade-offs

- [Elliptical footprint may poorly represent irregular assemblies] → Compare representative examples and keep opacity low; use a silhouette technique only if the simple footprint is visibly inadequate.
- [Ground plane may intersect models or appear detached for negative/offset geometry] → Derive placement from the rendered model bounds and apply a small scale-relative offset.
- [Shadow can compete with grid and axes] → Review captures with those references both enabled and disabled and adjust blending and draw order.
- [Lighting curve can wash out colors or alter alpha if applied incorrectly] → Clamp the diffuse contribution and change RGB channels only.

## Migration Plan

No data migration is required. The renderer can revert to the previous shader equation and omit the shadow drawable if visual review identifies regressions.
