# transparent-rendering Specification

## Purpose

Defines predictable display behavior for translucent meshes, including their interaction with opaque geometry and renderer shading modes.

## Requirements

### Requirement: Transparent meshes composite over opaque geometry
The renderer SHALL draw opaque geometry before translucent geometry. Translucent geometry SHALL be depth-tested against opaque geometry without preventing later translucent fragments from contributing through depth writes.

#### Scenario: Opaque geometry occludes translucent geometry behind it
- **WHEN** an opaque surface lies between the camera and a translucent surface
- **THEN** the translucent surface does not alter pixels covered by the nearer opaque surface

#### Scenario: Translucent geometry does not occlude later translucent fragments through depth writes
- **WHEN** multiple translucent fragments overlap and are submitted in the renderer's compositing order
- **THEN** each fragment that passes the opaque depth test contributes according to its material opacity

### Requirement: Shading preserves material opacity
Lighting, grid visualization, and edge visualization SHALL preserve the material's alpha value when calculating the displayed color.

#### Scenario: Fully transparent material remains invisible with shading modes enabled
- **WHEN** a mesh has zero material opacity and Grid or Edges visualization is enabled
- **THEN** the mesh does not contribute visible color

#### Scenario: Partially transparent material retains its opacity
- **WHEN** lighting, grid, or edge shading is applied to a translucent mesh
- **THEN** shading may alter its displayed RGB color but does not increase its material opacity

### Requirement: Transparent rendering state is explicit
The renderer SHALL configure face-culling behavior for translucent draws explicitly rather than inheriting state left by opaque draws.

#### Scenario: Transparent surface is rendered independent of prior opaque culling state
- **WHEN** a translucent surface is rendered after an opaque draw configured face culling
- **THEN** the visible sides follow the renderer's documented transparent-surface culling policy
