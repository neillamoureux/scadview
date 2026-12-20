from collections import defaultdict
from unittest.mock import MagicMock, call, patch

import moderngl
import numpy as np
import pytest
from trimesh.creation import box

from scadview.api.colors import set_mesh_color
from scadview.mesh_payload import mesh_to_payload
from scadview.render.camera import CameraPerspective
from scadview.render.renderer import Renderer
from scadview.scene_assets import SceneAssets


@pytest.fixture
def shadow_scene():
    context = MagicMock()

    def program(**sources):
        uniforms = defaultdict(MagicMock)
        uniforms["show_grid"].gl_type = 0x8B56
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

    bounds = np.array([[2, -8, -4], [8, -4, -2]], dtype="f4")
    center, radii = ground_footprint(bounds)
    np.testing.assert_allclose(center[:2], [5, -6])
    assert center[2] == pytest.approx(-3 - np.sqrt(14))
    assert np.all(radii > [3, 2])

    shift = np.array([5, 2, -7], dtype="f4")
    translated_center, translated_radii = ground_footprint(bounds + shift)
    np.testing.assert_allclose(translated_center, center + shift)
    np.testing.assert_allclose(translated_radii, radii)


@pytest.mark.parametrize(
    ("extent", "ground_z"),
    [
        ((24, 3, 2), 1 - np.sqrt(589) / 2),
        ((3, 2, 24), 12 - np.sqrt(589) / 2),
        ((6, 8, 0), -5),
    ],
    ids=["long", "tall", "flat"],
)
def test_shadow_plane_is_at_bottom_of_enclosing_sphere(extent, ground_z):
    from scadview.render.ground_shadow import ground_footprint

    bounds = np.array([(0, 0, 0), extent], dtype="f4")
    center, _ = ground_footprint(bounds)

    assert center[2] == pytest.approx(ground_z)


def test_shadow_footprint_stays_narrow_along_short_model_axis():
    from scadview.render.ground_shadow import ground_footprint

    _, radii = ground_footprint(np.array([(0, 0, 0), (24, 3, 2)], dtype="f4"))

    assert radii[0] > 12
    assert 1.5 < radii[1] < 3


def test_shadow_opacity_fades_near_horizon_and_vanishes_from_below():
    from scadview.render.ground_shadow import shadow_opacity

    above = shadow_opacity(np.array([0, 0, -1], dtype="f4"))
    near_horizon = shadow_opacity(np.array([1, 0, -0.02], dtype="f4"))
    assert above == pytest.approx(0.7)
    assert 0 < near_horizon < above
    assert shadow_opacity(np.array([1, 0, 0], dtype="f4")) == 0
    assert shadow_opacity(np.array([1, 0, 0.02], dtype="f4")) == 0


def test_renderer_draws_ground_shadow_before_mesh(shadow_scene):
    renderer, _, context = shadow_scene
    draws = MagicMock()
    context.vertex_array.side_effect = [draws.shadow, draws.mesh]

    renderer.render(show_grid=True, show_edges=True, show_gnomon=False, show_axes=False)

    assert draws.mock_calls == [call.shadow.render(vertices=4), call.mesh.render()]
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


@pytest.mark.parametrize("show_grid", [False, True])
@pytest.mark.parametrize("show_axes", [False, True])
def test_shadow_blends_before_mesh_and_axes_without_writing_depth(
    shadow_scene, show_grid, show_axes
):
    renderer, _, context = shadow_scene
    translucent = box()
    set_mesh_color(translucent, (1.0, 0.0, 0.0), alpha=0.5)
    renderer.load_mesh([mesh_to_payload(box()), mesh_to_payload(translucent)])
    context.fbo.depth_mask = True
    draws = []

    def vertex_array(program, *_args, **_kwargs):
        index = len(draws)
        vao = MagicMock()

        def render(*_args, **_kwargs):
            draws.append((index, context.fbo.depth_mask, program["show_grid"].value))

        vao.render.side_effect = render
        return vao

    context.vertex_array.side_effect = vertex_array
    renderer.render(show_grid, False, False, show_axes)

    assert [(index, depth) for index, depth, _ in draws[:3]] == [
        (0, False),  # shadow
        (1, True),  # opaque mesh
        (2, False),  # translucent mesh
    ]
    assert [grid for _, _, grid in draws[1:3]] == [show_grid, show_grid]
    if show_axes:
        assert draws[3] == (3, True, True)
    else:
        assert len(draws) == 3
    assert context.fbo.depth_mask is True
    assert context.blend_func == (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
    assert context.scope.call_args_list[0].kwargs["enable_only"] == (
        moderngl.DEPTH_TEST | moderngl.BLEND
    )
