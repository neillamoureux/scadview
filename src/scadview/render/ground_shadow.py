from math import hypot

import moderngl
import numpy as np
from moderngl import Uniform
from numpy.typing import NDArray


class GroundShadow:
    def __init__(self, ctx: moderngl.Context, program: moderngl.Program) -> None:
        self._ctx = ctx
        self._program = program
        self._vao: moderngl.VertexArray | None = None
        self._footprint: tuple[NDArray[np.float32], NDArray[np.float32]] | None = None

    def set_points(self, points: NDArray[np.float32]) -> None:
        bounds = np.array([points.min(axis=0), points.max(axis=0)], dtype="f4")
        self._footprint = None
        if np.any(bounds[1] > bounds[0]):
            self._footprint = ground_footprint(bounds)

    def clear(self) -> None:
        self._footprint = None

    def render(self, direction: NDArray[np.float32]) -> None:
        footprint = self._footprint
        if footprint is None:
            return
        opacity = shadow_opacity(direction)
        if opacity == 0:
            return
        self._set_uniforms(*footprint, opacity)
        if self._vao is None:
            self._vao = self._ctx.vertex_array(
                self._program, [], mode=moderngl.TRIANGLE_STRIP
            )
        self._draw(self._vao)

    def _set_uniforms(
        self, center: NDArray[np.float32], radii: NDArray[np.float32], opacity: float
    ) -> None:
        self._uniform("shadow_center").write(center.tobytes())
        self._uniform("shadow_radii").write(radii.tobytes())
        self._uniform("shadow_opacity").value = opacity

    def _uniform(self, name: str) -> Uniform:
        uniform = self._program[name]
        if not isinstance(uniform, Uniform):
            raise TypeError(f"{name!r} is not a uniform")
        return uniform

    def _draw(self, vao: moderngl.VertexArray) -> None:
        framebuffer = self._ctx.fbo
        depth_mask = framebuffer.depth_mask
        scope = self._ctx.scope(
            framebuffer=framebuffer, enable_only=moderngl.DEPTH_TEST | moderngl.BLEND
        )
        try:
            with scope:  # ty: ignore[invalid-context-manager]
                framebuffer.depth_mask = False
                vao.render(vertices=4)
        finally:
            framebuffer.depth_mask = depth_mask
            scope.release()


def ground_footprint(
    bounds: NDArray[np.float32],
) -> tuple[NDArray[np.float32], NDArray[np.float32]]:
    lower, upper = bounds
    extent = upper - lower
    scale = extent.max()
    half_extent = extent * np.float32(0.5)
    center = lower + half_extent
    sphere_radius = hypot(*half_extent)
    center[2] = float(lower[2]) + (float(half_extent[2]) - sphere_radius)
    radii = np.maximum(extent[:2] * np.float32(0.80), scale * np.float32(0.09))
    return center, radii


def shadow_opacity(direction: NDArray[np.float32]) -> float:
    length = float(np.linalg.norm(direction))
    if length == 0:
        return 0.0
    elevation = -float(direction[2]) / length
    return 0.7 * min(max(elevation / 0.2, 0.0), 1.0)
