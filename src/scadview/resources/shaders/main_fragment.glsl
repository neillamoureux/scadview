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

void main() {
    vec3 light_dir = normalize(vec3(-1.0, 1.0, 1.0));
    vec3 shaded_rgb = color.rgb;
    if (show_grid) {
        vec3 grid = combined_grid_color(w_pos, 3, float[5](0.1, 1.0, 10.0, 0.0, 0.0), 0.05);
        if (dot(grid, vec3(1.0)) > 0.0) {
            shaded_rgb = mix(shaded_rgb, grid, 0.5);
        }
    }

    float light_alignment = dot(light_dir, normal);
    float diffuse = smoothstep(-1.0, 1.0, light_alignment);
    float steeper_diffuse = smoothstep(0.05, 0.90, diffuse);
    float brightness = mix(0.69, 1.0, mix(diffuse, steeper_diffuse, 0.9));

    if (show_edges) {
        float edge_nearness = min(min(edge_detect.x, edge_detect.y), edge_detect.z);
        edge_nearness = pow(edge_nearness, 0.1);
        shaded_rgb = mix(shaded_rgb, vec3(edge_nearness), 0.5);
    } else {
        float highlight = smoothstep(0.90, 1.0, brightness);
        float off_axis = 1.0 - smoothstep(0.92, 1.0, light_alignment);
        float grazing = 1.0 - abs(normal.z);
        brightness -= 0.04 * highlight * off_axis * grazing;
    }
    fragColor = vec4(shaded_rgb * brightness, color.a);
}

