import logging
import sys
from dataclasses import replace
from unittest.mock import patch

import moderngl
import numpy as np
import pytest
from trimesh import Trimesh
from trimesh.creation import box

from scadview.api.colors import set_mesh_color
from scadview.mesh_loader_process import LoadEventChannel, LoadWorker
from scadview.mesh_payload import mesh_to_payload
from scadview.render.camera import CameraOrthogonal
from scadview.render.mesh_renderee import (
    OpaqueMeshRenderee,
    create_mesh_renderee,
    create_vao_from_payload,
)
from scadview.render.renderer import Renderer
from scadview.render.shader_program import ShaderProgram, ShaderVar
from scadview.scene_assets import SceneAssets, create_scene_assets

logger = logging.getLogger(__name__)
SIZE = (64, 64)


def test_translucent_planes_respect_opaque_depth(offscreen_context, framebuffer):
    cube_mesh = box(extents=(0.6, 0.6, 0.6))
    cube_mesh.apply_translation((-0.5, 0, 0.45))
    cube = mesh_to_payload(cube_mesh)
    # Sorting by nearest vertex draws blue first, even where red is behind blue.
    red = _plane(-0.5, 0.5, (1.0, 0.0, 0.0))
    blue = _plane(0.2, 0.2, (0.0, 0.0, 1.0))
    foreground = _plane(0.85, 0.85, (1.0, 0.0, 0.0))
    camera = CameraOrthogonal()
    renderer = Renderer(offscreen_context, camera, SIZE, SceneAssets(cube, cube, cube))
    renderer.background_color = (0.0, 0.0, 0.0, 1.0)
    mixed_meshes = [red, blue, cube]
    renderer.load_mesh(mixed_meshes)
    renderer.frame(np.array([0, 0, -1]), np.array([0, 1, 0]))

    opaque = _render_rgb(renderer, framebuffer, cube)
    opaque_depth = _read_depth(framebuffer)
    red_only = _render_rgb(renderer, framebuffer, [red, cube])
    blue_only = _render_rgb(renderer, framebuffer, [blue, cube])
    mixed = _render_rgb(renderer, framebuffer, mixed_meshes)
    mixed_depth = _read_depth(framebuffer)
    foreground_blend = _render_rgb(renderer, framebuffer, [foreground, cube])
    foreground_depth = _read_depth(framebuffer)
    assert framebuffer.depth_mask

    covered = opaque_depth < 1.0
    overlap = _pixel_at(camera, (0.0, 0.1, 0.0))
    logger.info(
        "Cube pixels=%d, RGB at overlap %s: opaque=%s red=%s blue=%s mixed=%s",
        np.count_nonzero(covered),
        overlap,
        opaque[overlap],
        red_only[overlap],
        blue_only[overlap],
        mixed[overlap],
    )
    assert covered.any()
    np.testing.assert_array_equal(mixed[covered], opaque[covered])
    assert not covered[overlap]
    np.testing.assert_array_equal(opaque[overlap], [0, 0, 0])
    assert 0 < red_only[overlap][0] < 255
    assert 0 < blue_only[overlap][2] < 255
    assert mixed[overlap][0] == red_only[overlap][0]
    assert 0 < mixed[overlap][2] < blue_only[overlap][2]
    np.testing.assert_array_equal(mixed_depth, opaque_depth)

    cube_center = _pixel_at(camera, (-0.5, 0.0, 0.85))
    assert covered[cube_center]
    assert 0 < foreground_blend[cube_center][1] < opaque[cube_center][1]
    np.testing.assert_array_equal(foreground_depth, opaque_depth)


def _plane(left_z, right_z, color, *, alpha=0.5, face_down=False):
    faces = [[0, 2, 1], [0, 3, 2]] if face_down else [[0, 1, 2], [0, 2, 3]]
    mesh = Trimesh(
        vertices=[
            [-1.0, -0.7, left_z],
            [1.0, -0.7, right_z],
            [1.0, 0.7, right_z],
            [-1.0, 0.7, left_z],
        ],
        faces=faces,
        process=False,
    )
    set_mesh_color(mesh, color, alpha=alpha)
    return mesh_to_payload(mesh)


def _render_rgb(
    renderer,
    framebuffer,
    mesh,
    *,
    show_grid=False,
    show_edges=False,
    show_gnomon=False,
    show_axes=False,
):
    renderer.load_mesh(mesh)
    renderer.render(show_grid, show_edges, show_gnomon, show_axes)
    width, height = framebuffer.size
    return np.frombuffer(framebuffer.read(components=3), dtype=np.uint8).reshape(
        height, width, 3
    )


def _read_depth(framebuffer):
    return np.frombuffer(
        framebuffer.read(components=1, attachment=-1, dtype="f4"), dtype=np.float32
    ).reshape(SIZE[1], SIZE[0])


def _pixel_at(camera, point):
    clip = np.array([*point, 1.0]) @ camera.view_matrix @ camera.projection_matrix
    x, y = ((clip[:2] / clip[3] + 1) * np.array(SIZE) / 2).astype(int)
    return y, x


@pytest.mark.parametrize("reverse_winding", [False, True], ids=["ccw", "cw"])
@pytest.mark.parametrize("view_side", [1, -1], ids=["positive-z", "negative-z"])
def test_translucent_triangle_ignores_opaque_culling(
    offscreen_context, framebuffer, reverse_winding, view_side
):
    context = offscreen_context
    program, model, view = _face_program(context, view_side)
    seed = _opaque_culling_draw(context, program)
    triangle = _face_triangle(reverse_winding, (1.0, 0.0, 0.0), alpha=0.5)
    translucent = create_mesh_renderee(context, program, triangle, model, view)
    opaque = _face_triangle(reverse_winding, (0.0, 1.0, 0.0), alpha=1.0)
    opaque_probe = create_vao_from_payload(context, program, opaque)

    framebuffer.clear()
    seed.render()
    opaque_probe.render()
    baseline = _center_rgb(framebuffer)
    assert bool(baseline[1]) == (reverse_winding == (view_side < 0))

    framebuffer.clear()
    seed.render()
    translucent.render()
    blended = _center_rgb(framebuffer)
    assert framebuffer.depth_mask
    framebuffer.clear()
    # Submit without resetting GL state so a culling leak changes the output.
    opaque_probe.render()
    subsequent = _center_rgb(framebuffer)
    logger.info(
        "Triangle view Z=%+d reverse=%s, blended=%s, opaque baseline=%s subsequent=%s",
        view_side,
        reverse_winding,
        blended,
        baseline,
        subsequent,
    )
    assert 0 < blended[0] < 255
    assert subsequent == baseline


@pytest.mark.parametrize(
    ("draw_error", "depth_writes"),
    [
        pytest.param(False, False, id="successful-draw"),
        pytest.param(True, True, id="failed-draw"),
    ],
)
def test_translucent_draw_restores_render_state(
    offscreen_context, framebuffer, draw_error, depth_writes
):
    context = offscreen_context
    program, model, view = _face_program(context, 1)
    triangle = _face_triangle(True, (1.0, 0.0, 0.0), alpha=0.5)
    translucent = create_mesh_renderee(context, program, triangle, model, view)
    probe = create_vao_from_payload(context, program, triangle)

    context.enable_only(0)
    framebuffer.clear(depth=0.0)
    probe.render()
    baseline = _center_rgb(framebuffer)
    assert baseline[0] > 0

    framebuffer.clear(depth=0.0)
    framebuffer.depth_mask = depth_writes
    if draw_error:
        with (
            patch.object(
                moderngl.VertexArray, "render", side_effect=RuntimeError("draw failed")
            ),
            pytest.raises(RuntimeError, match="draw failed"),
        ):
            translucent.render()
    else:
        translucent.render()
    assert _center_rgb(framebuffer) == (0, 0, 0)
    assert framebuffer.depth_mask == depth_writes
    probe.render()
    assert _center_rgb(framebuffer) == baseline


@pytest.mark.parametrize("view_side", [1, -1], ids=["positive-z", "negative-z"])
def test_translucent_shell_blends_both_faces(offscreen_context, framebuffer, view_side):
    context = offscreen_context
    program, model, view = _face_program(context, view_side)
    seed = _opaque_culling_draw(context, program)
    mesh = box(extents=(0.8, 0.8, 0.4))
    set_mesh_color(mesh, (1.0, 0.0, 0.0), alpha=0.5)
    shell = mesh_to_payload(mesh)
    culled_shell = create_vao_from_payload(context, program, shell)
    translucent = create_mesh_renderee(context, program, [shell], model, view)

    framebuffer.clear()
    seed.render()
    context.enable(moderngl.BLEND)
    framebuffer.depth_mask = False
    culled_shell.render()
    one_sided = _center_rgb(framebuffer)

    framebuffer.depth_mask = True
    framebuffer.clear()
    seed.render()
    translucent.render()
    two_sided = _center_rgb(framebuffer)
    logger.info(
        "Shell view Z=%+d, culled=%s, two-sided=%s", view_side, one_sided, two_sided
    )
    assert 0 < one_sided[0] < two_sided[0] < 255


def _face_program(context, view_side):
    shader = ShaderProgram(
        context,
        "main_vertex.glsl",
        "main_fragment.glsl",
        {
            ShaderVar.MODEL_MATRIX: "m_model",
            ShaderVar.VIEW_MATRIX: "m_camera",
            ShaderVar.PROJECTION_MATRIX: "m_proj",
        },
    )
    model = np.eye(4, dtype="f4")
    view = np.diag([view_side, 1, view_side, 1]).astype("f4")
    projection = np.diag([1, 1, -1, 1]).astype("f4")
    shader.update_program_var(ShaderVar.MODEL_MATRIX, model)
    shader.update_program_var(ShaderVar.VIEW_MATRIX, view)
    shader.update_program_var(ShaderVar.PROJECTION_MATRIX, projection)
    return shader.program, model, view


def _opaque_culling_draw(context, program):
    mesh = box(extents=(0.2, 0.2, 0.2))
    mesh.apply_translation((0.7, 0, 0))
    return OpaqueMeshRenderee(
        context, program, mesh_to_payload(mesh), cull_back_face=True
    )


def _face_triangle(reverse_winding, color, alpha):
    mesh = Trimesh(
        vertices=[[-0.4, -0.4, 0.0], [0.4, -0.4, 0.0], [0.0, 0.4, 0.0]],
        faces=[[0, 2, 1] if reverse_winding else [0, 1, 2]],
        process=False,
    )
    set_mesh_color(mesh, color, alpha=alpha)
    return mesh_to_payload(mesh)


def _center_rgb(framebuffer):
    center = (SIZE[0] // 2, SIZE[1] // 2, 1, 1)
    return tuple(framebuffer.read(viewport=center, components=3))


@pytest.mark.parametrize(
    ("color", "peak_gain"),
    [
        ((0.5, 0.25, 0.125), 1.6),
        ((0.25, 0.5, 0.8), 1.25),
        ((0.25, 1.0, 0.5), 1.0),
    ],
    ids=["muted", "limited-headroom", "saturated"],
)
@pytest.mark.parametrize(
    ("normal", "expected_response"),
    [
        ((1, -1, -1), 0.0),
        ((1, 0, 0), 0.080),
        ((1, 1, 0), 0.4),
        ((0, 0, 1), 0.746),
        ((-1, 1, 0.35), 0.959),
        ((-1, 1, 1), 1.00),
    ],
    ids=[
        "away-from-light",
        "oblique-away",
        "perpendicular",
        "lit-face-on",
        "lit-bevel",
        "towards-light",
    ],
)
def test_mesh_lighting_preserves_color_with_gentle_contrast(
    offscreen_context, framebuffer, color, peak_gain, normal, expected_response
):
    program, _, _ = _face_program(offscreen_context, view_side=1)
    triangle = _face_triangle(False, color, alpha=0.5)
    triangle = replace(triangle, face_normals=np.array([normal], dtype="f4"))
    vao = create_vao_from_payload(offscreen_context, program, triangle)
    offscreen_context.enable_only(0)
    framebuffer.clear()
    try:
        vao.render()
        center = (SIZE[0] // 2, SIZE[1] // 2, 1, 1)
        red, green, blue, alpha = framebuffer.read(viewport=center, components=4)
    finally:
        vao.release()
        program.release()

    assert alpha == 128
    brightness = 0.35 + (peak_gain - 0.35) * expected_response
    np.testing.assert_allclose(
        [red, green, blue], triangle.color[:3] * brightness, atol=1, rtol=0
    )


@pytest.fixture
def framebuffer(offscreen_context, request):
    framebuffer = offscreen_context.simple_framebuffer(getattr(request, "param", SIZE))
    framebuffer.use()
    offscreen_context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
    try:
        yield framebuffer
    finally:
        framebuffer.release()


@pytest.mark.parametrize("alpha", [0.0, 0.5])
@pytest.mark.parametrize(
    ("show_grid", "show_edges"),
    [(False, False), (True, False), (False, True), (True, True)],
    ids=["lighting", "grid", "edges", "grid-and-edges"],
)
def test_shading_preserves_material_opacity(
    offscreen_context, alpha, show_grid, show_edges
):
    color = (0.5, 0.1, 0.0)
    opaque = _plane(0.0, 0.0, color, alpha=1.0, face_down=True)
    translucent = _plane(0.0, 0.0, color, alpha=alpha, face_down=True)
    renderer = Renderer(
        offscreen_context, CameraOrthogonal(), SIZE, SceneAssets(opaque, opaque, opaque)
    )
    renderer.load_mesh(opaque)
    # View from below so the ground shadow does not alter the background.
    renderer.frame(np.array([0, 0, 1]), np.array([0, 1, 0]))

    framebuffer = offscreen_context.simple_framebuffer(SIZE)
    framebuffer.use()
    try:
        _render_rgb(renderer, framebuffer, opaque)
        covered = _read_depth(framebuffer) < 1.0
        renderer.background_color = (0.0, 0.0, 0.0, 1.0)
        black = _render_rgb(
            renderer,
            framebuffer,
            translucent,
            show_grid=show_grid,
            show_edges=show_edges,
        )
        renderer.background_color = (1.0, 1.0, 1.0, 1.0)
        white = _render_rgb(
            renderer,
            framebuffer,
            translucent,
            show_grid=show_grid,
            show_edges=show_edges,
        )
    finally:
        framebuffer.release()

    x, y = SIZE[0] // 2, SIZE[1] // 2
    assert covered[y, x]
    logger.info(
        "Alpha=%s Grid=%s Edges=%s pixel (%d, %d): black=%s white=%s",
        alpha,
        show_grid,
        show_edges,
        x,
        y,
        black[y, x],
        white[y, x],
    )
    if alpha == 0.0:
        np.testing.assert_array_equal(black, 0)
        np.testing.assert_array_equal(white, 255)
    else:
        # Subtracting the composites cancels the shaded RGB. Half alpha is
        # stored as 128/255, so the white background contributes 127 levels.
        background_contribution = white[covered].astype(int) - black[covered]
        np.testing.assert_allclose(background_contribution, 127, atol=1, rtol=0)


@pytest.mark.parametrize("framebuffer", [(256, 256)], indirect=True)
def test_debug_features_render_with_viewport_overlays(
    offscreen_context, framebuffer, tmp_path
):
    module = tmp_path / "debug_scene.py"
    module.write_text(
        """from trimesh.creation import box
from scadview import Color, feature, set_mesh_color

def create_mesh():
    part = box((0.7, 1.2, 0.3)).apply_translation((-0.5, 0, 0.35))
    panel = box((2.0, 1.4, 0.1)).apply_translation((0, 0, -0.3))
    return [
        feature("part", set_mesh_color(part, Color.RED)),
        feature("panel", set_mesh_color(panel, Color.BLUE, alpha=0.5)),
        set_mesh_color(box(), Color.MAGENTA),
    ]
"""
    )
    queue = LoadEventChannel()
    LoadWorker(str(module), queue, debug_features=True).load()
    result = queue.get_nowait()
    assert result.debug and result.complete
    assert isinstance(result.payload, list)
    opaque, translucent = result.payload
    assert translucent.color is not None and translucent.color[3] == 128

    assets = create_scene_assets()
    green_axes = replace(assets.base_axes, color=np.array([0, 255, 0, 255], "u1"))
    renderer = Renderer(
        offscreen_context,
        CameraOrthogonal(),
        framebuffer.size,
        replace(assets, base_axes=green_axes),
    )
    renderer.indicate_load_status(result.status)
    renderer.load_mesh(result.payload)
    renderer.frame(np.array([-0.4, 0.6, -1]), np.array([0, 1, 0]))

    options = dict(show_grid=True, show_edges=True)
    opaque_only = _render_rgb(renderer, framebuffer, opaque, **options)
    mixed = _render_rgb(renderer, framebuffer, result.payload, **options)
    with_axes = _render_rgb(
        renderer, framebuffer, result.payload, show_axes=True, **options
    )
    scene = _render_rgb(
        renderer,
        framebuffer,
        result.payload,
        show_axes=True,
        show_gnomon=True,
        **options,
    )
    red, green, blue = np.moveaxis(with_axes, -1, 0)
    assert ((green > red) & (green > blue)).any()
    assert np.all(with_axes == 0, axis=2).any()
    assert np.any(scene != with_axes)

    foreground = (opaque_only[:, :, 0] > opaque_only[:, :, 2]) & (
        opaque_only[:, :, 0] > opaque_only[:, :, 1]
    )
    unchanged_by_overlays = np.all(scene == mixed, axis=2)
    np.testing.assert_array_equal(
        scene[foreground & unchanged_by_overlays],
        opaque_only[foreground & unchanged_by_overlays],
    )
    assert (foreground & unchanged_by_overlays).any()
    assert (np.any(mixed != opaque_only, axis=2) & unchanged_by_overlays).any()
    assert framebuffer.depth_mask


@pytest.mark.parametrize("alpha", [1.0, 0.5], ids=["opaque", "translucent"])
def test_gnomon_draws_over_model_geometry(offscreen_context, framebuffer, alpha):
    anchor = mesh_to_payload(box())
    camera = CameraOrthogonal()
    renderer = Renderer(
        offscreen_context, camera, SIZE, SceneAssets(anchor, anchor, anchor)
    )
    renderer.background_color = (0, 0, 0, 1)
    empty = _render_rgb(renderer, framebuffer, [])
    gnomon_only = _render_rgb(renderer, framebuffer, [], show_gnomon=True)
    gnomon_pixels = np.any(gnomon_only != empty, axis=2)
    assert gnomon_pixels.any()

    # Fill the lower-left corner in front of the gnomon's depth range.
    corners = np.array(
        [
            [-1, -1, -0.98, 1],
            [-0.5, -1, -0.98, 1],
            [-0.5, -0.5, -0.98, 1],
            [-1, -0.5, -0.98, 1],
        ]
    )
    world = corners @ np.linalg.inv(camera.view_matrix @ camera.projection_matrix)
    mesh = Trimesh(vertices=world[:, :3], faces=[[0, 1, 2], [0, 2, 3]], process=False)
    panel = mesh_to_payload(set_mesh_color(mesh, (1.0, 1.0, 1.0), alpha=alpha))

    model = _render_rgb(renderer, framebuffer, panel)
    model_depth = _read_depth(framebuffer)
    with_gnomon = _render_rgb(renderer, framebuffer, panel, show_gnomon=True)
    assert np.all(np.any(model[gnomon_pixels] != empty[gnomon_pixels], axis=1))
    np.testing.assert_array_equal(
        with_gnomon[gnomon_pixels], gnomon_only[gnomon_pixels]
    )
    np.testing.assert_array_equal(with_gnomon[~gnomon_pixels], model[~gnomon_pixels])
    np.testing.assert_array_equal(_read_depth(framebuffer), model_depth)
    assert offscreen_context.viewport == (0, 0, *SIZE)


@pytest.fixture
def offscreen_context():
    options = {"backend": "egl"} if sys.platform == "linux" else {}
    try:
        context = moderngl.create_standalone_context(**options)
    except Exception as error:
        pytest.skip(f"Standalone OpenGL is unavailable: {error}")

    logger.info(
        "Offscreen GL renderer=%s version=%s",
        context.info["GL_RENDERER"],
        context.info["GL_VERSION"],
    )
    try:
        yield context
    finally:
        context.release()
