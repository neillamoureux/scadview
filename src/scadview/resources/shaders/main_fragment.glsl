#version 330
out vec4 fragColor;
uniform bool show_grid;
uniform bool show_edges;

in vec3 pos;
in vec3 w_pos;
in vec3 w_normal; // expected to be normalized
in vec4 color;
in vec3 normal; // expected to be normalized
in vec3 edge_detect; // if one component is close to 0, then close to edge

float on_grid(float pos, float spacing, float frac_width) {
    // return 1.0 if pos is between spacing * n - spacing * frac_width and spacing * n + spacing * frac_width
    return step(pos / spacing - floor(pos/spacing), frac_width)
    + step(1.0 - frac_width, pos / spacing - floor(pos/spacing));
}

vec3 grid_color(vec3 pos, float spacing, float frac_width) {
    return vec3(
        on_grid(pos.x, spacing, frac_width) * sqrt(dot(w_normal.yz, w_normal.yz)),
        on_grid(pos.y, spacing, frac_width) * sqrt(dot(w_normal.xz, w_normal.xz)),
        on_grid(pos.z, spacing, frac_width) * sqrt(dot(w_normal.xy, w_normal.xy))
    );
}

vec3 combined_grid_color(vec3 pos, int levels, float[5] spacings, float frac_width) {
    vec3 combined_color = vec3(0.0);
    for (int i = 0; i < levels; i++) {
        combined_color += grid_color(pos, spacings[i], frac_width);
    }
    return combined_color / levels;
}

float lighting_gain(float light_alignment, vec3 rgb) {
    // Ease deep shadows into the ambient floor. The linear highlight response
    // keeps engraved bevels distinct as their angle to the camera-space light changes.
    const float shadow_knee = 1.0 / 3.0;
    const float diffuse_floor = 0.5 * shadow_knee;
    const float highlight_gain = 1.6;
    float diffuse = clamp(0.5 + 0.5 * light_alignment, 0.0, 1.0);
    float below_knee = max(shadow_knee - diffuse, 0.0);
    float softened_diffuse = diffuse + below_knee * below_knee / (2.0 * shadow_knee);
    float light = (softened_diffuse - diffuse_floor) / (1.0 - diffuse_floor);

    // Limit the common RGB gain to avoid hue shifts from framebuffer clipping.
    // OpenGL 3.3 Core, section 2.1.5, equation 2.4
    // https://registry.khronos.org/OpenGL/specs/gl/glspec33.core.pdf#page=27
    float max_channel = max(max(rgb.r, rgb.g), rgb.b);
    float peak_gain = highlight_gain / max(1.0, highlight_gain * max_channel);
    return mix(0.35, peak_gain, light);
}

void main() {
    vec3 light_dir = normalize(vec3(-1.0, 1.0, 1.0));
    vec3 shaded_rgb = color.rgb;
    if (show_grid) {
        vec3 grid = combined_grid_color(w_pos, 3, float[5](0.1, 1.0, 10.0, 0.0, 0.0), 0.05);
        if (dot(grid, vec3(1.0)) > 0.0) {
            shaded_rgb = mix(shaded_rgb, grid, 0.5);
        }
    }

    if (show_edges) {
        float edge_nearness = min(min(edge_detect.x, edge_detect.y), edge_detect.z);
        edge_nearness = pow(edge_nearness, 0.1);
        shaded_rgb = mix(shaded_rgb, vec3(edge_nearness), 0.5);
    }
    float brightness = lighting_gain(dot(light_dir, normal), shaded_rgb);
    fragColor = vec4(shaded_rgb * brightness, color.a);
}

