# Vodka offline indoor scene lab

This is a game-independent D3D12 fixture for the no-ray ambient pipeline. It uses the actual embedded HLSL from each materialized Vodka revision and the same D3DCompile profile (`cs_5_1`) as production. A procedural room renders depth and HDR radiance; the native pass chain executes keep, mean, place, gather, raise and bound, followed by a fixture composite. A 32-frame deterministic camera tilt includes eight initially stationary frames, a red emitter moving out of view and the return sweep. Room geometry includes floor, ceiling, walls, furniture and a bright window. No game data is used.

The Windows workflow runs the D3D12 debug layer on WARP and compares 0.8.0 against the candidate. Identical extracted HLSL skips redundant rendering. Raw RGBA32F images, timings, luminance/black-pixel metrics, and a PNG comparison are retained. The alpha channel stores red reflection contrast rather than opacity. A GPU black or nonfinite frame and D3D12 error fail the test. Temporal deltas and A/B error are diagnostics, not proof of a regression. The fixture truth uses synthetic analytic reflection, not the game's renderer.

CPU geometry preview (no Direct3D or game required):

```bash
python tools/vodka-scene-lab.py preview --out scene-preview
```

A local Windows run after building `scene_lab.exe` and extracting the HLSL:

```powershell
$env:LARP_FIXTURE_INDOOR = '1'
.\scene_lab.exe --frame candidate.hlsl candidate 256 144 warp
.\scene_lab.exe --frame candidate.hlsl hardware 256 144 hardware:0
python tools/vodka-scene-lab.py report candidate.actual.bin hardware.actual.bin --out scene-results
```

Hardware runs require an actual D3D12 adapter and the debug layer. WARP validates shader and resource behavior but does not reproduce proprietary AMD/NVIDIA drivers. This harness does not execute the game's original bindless postprocess, mesh translation, texture streaming, or complete game command stream. It cannot yet prove issue #60 is reproduced or resolved. Capture/replay of the affected frame or dedicated fixtures for its replacement shader and resource bindings are the next coverage boundary.
