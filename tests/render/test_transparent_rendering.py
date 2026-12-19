import logging
import sys

import moderngl
import numpy as np
import pytest
from trimesh import Trimesh
from trimesh.creation import box

from scadview.api.colors import set_mesh_color
from scadview.mesh_payload import mesh_to_payload
from scadview.render.camera import CameraOrthogonal
from scadview.render.renderer import Renderer
from scadview.scene_assets import SceneAssets

logger = logging.getLogger(__name__)
SIZE = (64, 64)


def test_translucent_planes_respect_opaque_depth(offscreen_context):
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

    framebuffer = offscreen_context.simple_framebuffer(SIZE)
    framebuffer.use()
    try:
        opaque = _render_rgb(renderer, framebuffer, cube)
        opaque_depth = _read_depth(framebuffer)
        red_only = _render_rgb(renderer, framebuffer, [red, cube])
        blue_only = _render_rgb(renderer, framebuffer, [blue, cube])
        mixed = _render_rgb(renderer, framebuffer, mixed_meshes)
        mixed_depth = _read_depth(framebuffer)
        foreground_blend = _render_rgb(renderer, framebuffer, [foreground, cube])
        foreground_depth = _read_depth(framebuffer)
        assert framebuffer.depth_mask
    finally:
        framebuffer.release()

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


def _plane(left_z, right_z, color, *, alpha=0.5):
    mesh = Trimesh(
        vertices=[
            [-1.0, -0.7, left_z],
            [1.0, -0.7, right_z],
            [1.0, 0.7, right_z],
            [-1.0, 0.7, left_z],
        ],
        faces=[[0, 1, 2], [0, 2, 3]],
        process=False,
    )
    set_mesh_color(mesh, color, alpha=alpha)
    return mesh_to_payload(mesh)


def _render_rgb(renderer, framebuffer, mesh, *, show_grid=False, show_edges=False):
    renderer.load_mesh(mesh)
    renderer.render(
        show_grid=show_grid, show_edges=show_edges, show_gnomon=False, show_axes=False
    )
    return np.frombuffer(framebuffer.read(components=3), dtype=np.uint8).reshape(
        SIZE[1], SIZE[0], 3
    )


def _read_depth(framebuffer):
    return np.frombuffer(
        framebuffer.read(components=1, attachment=-1, dtype="f4"), dtype=np.float32
    ).reshape(SIZE[1], SIZE[0])


def _pixel_at(camera, point):
    clip = np.array([*point, 1.0]) @ camera.view_matrix @ camera.projection_matrix
    x, y = ((clip[:2] / clip[3] + 1) * np.array(SIZE) / 2).astype(int)
    return y, x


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
    opaque = _plane(0.0, 0.0, color, alpha=1.0)
    translucent = _plane(0.0, 0.0, color, alpha=alpha)
    renderer = Renderer(
        offscreen_context, CameraOrthogonal(), SIZE, SceneAssets(opaque, opaque, opaque)
    )
    renderer.load_mesh(opaque)
    renderer.frame(np.array([0, 0, -1]), np.array([0, 1, 0]))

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
