## MODIFIED Requirements

### Requirement: Rendering behavior is preserved
The compact-payload stage SHALL preserve observable rendering of geometry,
default and explicit mesh-level colors, transparency ordering, framing,
feature-debug lists, incremental results, and triangle-edge display. Translucent
geometry SHALL composite over opaque geometry without writing depth, and shading
modes SHALL preserve material opacity.

#### Scenario: Opaque mesh is displayed
- **WHEN** an opaque payload is loaded
- **THEN** its geometry, flat shading, color, framing bounds, and optional triangle edges match the existing rendering path

#### Scenario: Transparent mesh list is displayed
- **WHEN** payloads with different colors and alpha values are loaded together
- **THEN** the renderer composites translucent triangles in its supported back-to-front order, preserves each payload's mesh-level color, and depth-tests them against opaque geometry without translucent depth writes

#### Scenario: Shading modes are applied to translucent meshes
- **WHEN** Grid or Edges visualization is enabled for a payload with material opacity
- **THEN** the visualization preserves the payload's material opacity

#### Scenario: Edge display is toggled
- **WHEN** the user enables edge display for a compact payload
- **THEN** all triangle boundaries are displayed with the same corner-marker semantics as the existing renderer
