# viewport-rendering Specification

## Purpose

Defines viewport shading and grounding cues that help users read model shape and placement while inspecting generated geometry.

## Requirements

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
The viewport SHALL display a soft-edged, elliptical ground shadow to indicate the model's position and scale. The ground plane SHALL be tangent to the bottom of the sphere enclosing the model's bounds. The sphere SHALL be centered at the midpoint of the bounds with a radius of half the bounds diagonal. The footprint SHALL be centered under the sphere and remain fixed relative to the model as the camera moves.

The shadow SHALL reach 70% opacity at its center when the normalized viewing direction has a downward component of at least 0.2. The peak opacity SHALL fade linearly to zero as that component approaches zero. The shadow SHALL be hidden when the camera looks horizontally or upwards. For visible shadows, opacity SHALL stay constant across the inner quarter of the elliptical radius and fall smoothly to zero at the outer edge.

#### Scenario: Camera moves around a model above the ground
- **WHEN** the user orbits, pans, or zooms while viewing a model from above its ground plane
- **THEN** the shadow stays centered at the bottom of the enclosing sphere in model space and appears to move with the model in the viewport
- **AND THEN** its edge remains soft and its opacity does not obscure the model

#### Scenario: The model is wide and shallow
- **WHEN** the bottom of the enclosing sphere sits below the model's lowest geometry
- **THEN** the shadow stays on the sphere's tangent plane, leaving the resulting vertical gap

#### Scenario: Camera views the model from below
- **WHEN** the camera looks horizontally or upwards
- **THEN** the ground shadow is hidden

#### Scenario: Ground shadow appears with viewport references
- **WHEN** the ground shadow is visible while the grid or axes are displayed
- **THEN** the shadow remains visually distinct without preventing the user from reading those references
