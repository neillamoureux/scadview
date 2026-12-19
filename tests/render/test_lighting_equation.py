from pathlib import Path
import re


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
        r"fragColor = fragColor \* (?P<response>[^;]+);",
        shader_source,
        re.MULTILINE,
    )
    assert match is not None, "main fragment shader must expose its lighting equation"
    return match.group("diffuse"), match.group("response")


def test_lighting_equation_uses_bounded_diffuse_and_ambient_response():
    diffuse, response = _lighting_equation(SHADER_PATH.read_text())

    assert diffuse == "dot(light_dir, normal)"
    assert response == "(0.25 + max(l, 0.0) * 0.75)"
