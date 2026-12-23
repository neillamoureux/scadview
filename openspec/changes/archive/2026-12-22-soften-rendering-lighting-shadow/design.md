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
- Size the soft elliptical footprint from the horizontal model bounds and place it at the bottom of the bounds' enclosing sphere. Use the bounds midpoint as the sphere center and half the bounds diagonal as its radius. This avoids a shadow-map pass and keeps the implementation lightweight.
- Draw the shadow as a dedicated renderer-owned drawable before opaque geometry, with depth and blending configured so it sits on the ground plane and does not replace mesh rendering. Evaluate ordering against the existing grid and axes.
- Preserve the 70% peak opacity and fade it linearly as the downward component of the normalized camera direction falls below 0.2. Hide the shadow for horizontal and upward directions. Keep a constant-opacity core through the inner quarter of the elliptical radius and use a smooth falloff to the edge.
- Preserve authored mesh alpha by applying lighting only to RGB. Validate transparent meshes because their sorting and blending already use a separate path.

## Risks / Trade-offs

- [Elliptical footprint may poorly represent irregular assemblies] → Size each radius from its corresponding horizontal extent with a minimum radius for narrow models.
- [The ground plane may sit visibly below wide, shallow geometry] → Preserve the sphere-tangent plane so the model has a consistent clearance reference. Its height follows the model bounds, including for translated geometry.
- [Shadow can compete with grid and axes] → Review captures with those references enabled and verify that draw order keeps them legible.
- [Lighting curve can wash out colors or alter alpha if applied incorrectly] → Clamp the diffuse contribution and change RGB channels only.

## Migration Plan

No data migration is required. The renderer can revert to the previous shader equation and omit the shadow drawable if visual review identifies regressions.
