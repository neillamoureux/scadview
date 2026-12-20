from collections import defaultdict
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from trimesh.creation import box

from scadview.mesh_payload import mesh_to_payload
from scadview.render.camera import CameraPerspective
from scadview.render.renderer import Renderer
from scadview.scene_assets import SceneAssets


@pytest.fixture
def shadow_scene():
    context = MagicMock()

    def program(**sources):
        uniforms = defaultdict(MagicMock)
        if "shadow_opacity" in sources["fragment_shader"]:
            uniforms["shadow_opacity"] = MagicMock()
        return uniforms

    context.program.side_effect = program
    payload = mesh_to_payload(box())
    camera = CameraPerspective()
    with patch("scadview.render.shader_program.isinstance", return_value=True):
        renderer = Renderer(
            context, camera, (320, 200), SceneAssets(payload, payload, payload)
        )
        yield renderer, camera, context


@pytest.mark.xfail(
    strict=True, raises=ModuleNotFoundError, reason="Ground shadow pending task 2.2"
)
def test_ground_footprint_follows_offset_model_bounds():
    from scadview.render.ground_shadow import ground_footprint

    bounds = np.array([[2, -8, -4], [8, -4, 2]], dtype="f4")
    center, radii = ground_footprint(bounds)
    np.testing.assert_allclose(center[:2], [5, -6])
    assert center[2] < -4
    assert np.all(radii > [3, 2])

    shift = np.array([5, 2, -7], dtype="f4")
    translated_center, translated_radii = ground_footprint(bounds + shift)
    np.testing.assert_allclose(translated_center, center + shift)
    np.testing.assert_allclose(translated_radii, radii)


@pytest.mark.xfail(
    strict=True, raises=ModuleNotFoundError, reason="Ground shadow pending task 2.2"
)
def test_shadow_opacity_fades_near_horizon_and_vanishes_from_below():
    from scadview.render.ground_shadow import shadow_opacity

    above = shadow_opacity(np.array([0, 0, -1], dtype="f4"))
    near_horizon = shadow_opacity(np.array([1, 0, -0.02], dtype="f4"))
    assert 0 < near_horizon < above < 1
    assert shadow_opacity(np.array([1, 0, 0], dtype="f4")) == 0
    assert shadow_opacity(np.array([1, 0, 0.02], dtype="f4")) == 0


@pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="Ground shadow pending task 2.2"
)
def test_renderer_draws_ground_shadow_before_mesh(shadow_scene):
    renderer, _, context = shadow_scene
    shadow, mesh = MagicMock(), MagicMock()
    context.vertex_array.side_effect = [shadow, mesh]

    renderer.render(show_grid=True, show_edges=True, show_gnomon=False, show_axes=False)

    shadow.render.assert_called_once()
    mesh.render.assert_called_once()
    shadow_program, mesh_program = [
        call.args[0] for call in context.vertex_array.call_args_list
    ]
    assert "shadow_opacity" in shadow_program
    assert "shadow_opacity" not in mesh_program
