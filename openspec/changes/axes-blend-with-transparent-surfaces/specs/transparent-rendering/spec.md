## MODIFIED Requirements

### Requirement: Transparent meshes composite over opaque geometry and world axes
The renderer SHALL draw opaque geometry and world axes before translucent geometry. Translucent geometry SHALL be depth-tested against opaque geometry and world axes without preventing later translucent fragments from contributing through depth writes. When a translucent surface is closer to the camera than an axis, its material color and opacity SHALL composite over the axis color.

#### Scenario: Opaque geometry occludes translucent geometry behind it
- **WHEN** an opaque surface lies between the camera and a translucent surface
- **THEN** the translucent surface does not alter pixels covered by the nearer opaque surface

#### Scenario: Translucent geometry does not occlude later translucent fragments through depth writes
- **WHEN** multiple translucent fragments overlap and are submitted in the renderer's compositing order
- **THEN** each fragment that passes the opaque depth test contributes according to its material opacity

#### Scenario: Translucent geometry blends over an axis in front of it
- **WHEN** a translucent surface lies between the camera and a world axis
- **THEN** the surface composites its material color over the axis instead of the axis replacing the surface as an opaque overlay

#### Scenario: An axis remains visible through translucent geometry behind it
- **WHEN** a world axis lies between the camera and a translucent surface
- **THEN** the axis remains visible and the farther translucent surface composites according to its material opacity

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
