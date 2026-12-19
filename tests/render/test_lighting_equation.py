import re
from pathlib import Path


SHADER_PATH = (
    Path(__file__).parents[2]
    / "src"
    / "scadview"
    / "resources"
    / "shaders"
    / "main_fragment.glsl"
)


def _lighting_equation(shader_source: str) -> tuple[str, str]:
    match = re.search(
        r"float l = (?P<diffuse>[^;]+);\s*"
        r"fragColor = vec4\(fragColor\.rgb \* (?P<response>.+), fragColor\.a\);",
        shader_source,
        re.MULTILINE,
    )
    assert match is not None, "main fragment shader must expose its lighting equation"
    return match.group("diffuse"), match.group("response")


def test_lighting_equation_uses_bounded_diffuse_and_ambient_response():
    diffuse, response = _lighting_equation(SHADER_PATH.read_text())

    assert diffuse == "dot(light_dir, normal)"
    assert response == "(0.25 + max(l, 0.0) * 0.75)"


def test_lighting_shader_preserves_material_alpha():
    shader_source = SHADER_PATH.read_text()

    assert "fragColor = vec4(blended, color.a);" in shader_source
    assert (
        "vec4 edge_color = vec4(edge_nearness, edge_nearness, edge_nearness, color.a);"
        in shader_source
    )
    assert (
        "vec4(fragColor.rgb * (0.25 + max(l, 0.0) * 0.75), fragColor.a)"
        in shader_source
    )
