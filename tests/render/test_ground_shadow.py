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
    with (
        patch("scadview.render.shader_program.isinstance", return_value=True),
        patch("scadview.render.ground_shadow.isinstance", return_value=True),
    ):
        renderer = Renderer(
            context, camera, (320, 200), SceneAssets(payload, payload, payload)
        )
        yield renderer, camera, context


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


def test_shadow_opacity_fades_near_horizon_and_vanishes_from_below():
    from scadview.render.ground_shadow import shadow_opacity

    above = shadow_opacity(np.array([0, 0, -1], dtype="f4"))
    near_horizon = shadow_opacity(np.array([1, 0, -0.02], dtype="f4"))
    assert 0 < near_horizon < above < 1
    assert shadow_opacity(np.array([1, 0, 0], dtype="f4")) == 0
    assert shadow_opacity(np.array([1, 0, 0.02], dtype="f4")) == 0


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


def test_camera_moves_keep_the_same_footprint_and_hide_it_from_below(shadow_scene):
    renderer, camera, context = shadow_scene
    shadow = MagicMock()
    context.vertex_array.side_effect = [shadow, MagicMock()]
    renderer.render(False, False, False, False)
    program = context.vertex_array.call_args_list[0].args[0]
    initial_center = program["shadow_center"].write.call_args
    initial_radii = program["shadow_radii"].write.call_args
    initial_view = program["m_camera"].write.call_args.args[0].copy()
    shadow.render.assert_called_once()

    renderer.orbit(0.2, 0.08)
    renderer.move_right(0.1)
    renderer.move(0.1)
    renderer.render(False, False, False, False)

    assert shadow.render.call_count == 2
    assert program["shadow_center"].write.call_args == initial_center
    assert program["shadow_radii"].write.call_args == initial_radii
    assert not np.allclose(program["m_camera"].write.call_args.args[0], initial_view)

    camera.frame(
        np.array([[-1, -1, -1], [1, 1, 1]], dtype="f4"),
        np.array([0, 0, 1]),
        np.array([0, 1, 0]),
    )
    renderer.render(False, False, False, False)

    assert shadow.render.call_count == 2
