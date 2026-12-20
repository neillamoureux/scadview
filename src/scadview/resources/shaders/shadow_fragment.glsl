#version 330

uniform float shadow_opacity;

in vec2 footprint;
out vec4 fragment_color;

void main() {
    float alpha = shadow_opacity * (1.0 - smoothstep(0.25, 1.0, length(footprint)));
    fragment_color = vec4(0.0, 0.0, 0.0, alpha);
}
