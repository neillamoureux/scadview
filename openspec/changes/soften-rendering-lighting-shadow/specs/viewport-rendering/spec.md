## Purpose

Defines viewport shading and grounding cues that help users read model shape and placement while inspecting generated geometry.

## ADDED Requirements

### Requirement: Mesh lighting preserves color with gentle face contrast
The viewport SHALL shade opaque mesh surfaces with enough directional contrast to communicate face orientation while avoiding harsh dark or over-bright faces. Lighting SHALL preserve the mesh's authored color and opacity.

#### Scenario: A user orbits an opaque model
- **WHEN** the camera moves around an opaque model
- **THEN** surface shading communicates changes in face orientation with gentle contrast
- **AND THEN** the mesh colors remain recognizable

#### Scenario: A user views a colored or translucent mesh
- **WHEN** the viewport shades a mesh with authored color or opacity
- **THEN** lighting changes the surface brightness without changing its authored opacity

### Requirement: Ground shadow remains attached to the model
The viewport SHALL display a subtle, soft-edged ground shadow beneath the model to provide a visual cue of its position and scale. The shadow SHALL remain fixed relative to the model as the camera moves and SHALL fade or disappear when the camera views the model from below.

#### Scenario: Camera moves around a model above the ground
- **WHEN** the user orbits, pans, or zooms while viewing a model from above its ground plane
- **THEN** the shadow remains beneath the model in model space and appears to move with the model in the viewport
- **AND THEN** its edge remains soft and its opacity does not obscure the model

#### Scenario: Camera views the model from below
- **WHEN** the camera looks at the model from below its ground plane
- **THEN** the ground shadow fades or is not displayed

#### Scenario: Ground shadow appears with viewport references
- **WHEN** the ground shadow is visible while the grid or axes are displayed
- **THEN** the shadow remains visually distinct without preventing the user from reading those references
