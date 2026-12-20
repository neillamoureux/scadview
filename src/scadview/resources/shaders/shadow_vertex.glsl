#version 330

uniform mat4 m_model;
uniform mat4 m_camera;
uniform mat4 m_proj;
uniform vec3 shadow_center;
uniform vec2 shadow_radii;

out vec2 footprint;

void main() {
    footprint = vec2((gl_VertexID % 2) * 2 - 1, (gl_VertexID / 2) * 2 - 1);
    vec3 position = shadow_center + vec3(footprint * shadow_radii, 0.0);
    gl_Position = m_proj * m_camera * m_model * vec4(position, 1.0);
}
