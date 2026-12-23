## 1. Explicit Render-Phase Boundary

- [ ] 1.1 Write a renderer test that observes the required opaque-model → world-axis → translucent-model order, then add the minimal render-phase methods as stubs so the test runs and fails for the missing ordering; verify the new test is red for the expected reason.
- [ ] 1.2 Fill in the render-phase stubs so opaque model geometry, world-axis geometry, and translucent model geometry execute in the specified order; verify the ordering test passes and produces a demonstrable correctly layered offscreen frame.
- [ ] 1.3 Add or update a focused test for axis-label layering, then stub the label-pass decision if needed so the test runs and fails before implementation; implement the explicit label placement and verify labels retain their intended demonstrable overlay behavior.

## 2. Depth and Compositing State

- [ ] 2.1 Write offscreen tests for a translucent face in front of an axis, an axis in front of a translucent face, and opaque foreground occlusion; add state/configuration stubs as needed so the tests run and fail before the behavior is implemented; verify the red failures identify the missing compositing/depth behavior.
- [ ] 2.2 Fill in axis depth-test/depth-write state and preserve transparent-surface depth-write suppression so the new scenarios composite and occlude correctly; verify the offscreen tests pass with expected RGB and depth assertions.
- [ ] 2.3 Add a regression test that renders a subsequent opaque or transparent probe after the axis/model passes, then stub any required state restoration; implement restoration and verify the probe demonstrates no GL-state leakage.

## 3. Demonstration and Validation

- [ ] 3.1 Run the targeted render tests with `uv run` and verify the complete axis/transparency scenario set passes as a demonstrable automated result.
- [ ] 3.2 Run formatting, linting, type checks, and the repository preflight command from `CONTRIBUTING.md`; verify no new diagnostics are reported.
- [ ] 3.3 Manually inspect the wx viewport with axes enabled over translucent geometry and verify the visual layering matches the passing offscreen scenarios.
