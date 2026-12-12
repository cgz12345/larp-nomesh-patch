# LARP NoMesh

[**Download LARP v0.7.0 for Windows x64**](https://github.com/cgz12345/larp-nomesh-patch/releases/download/v0.7.0/larp-nomesh-v0.7.0-win64.zip) · [SHA-256](https://github.com/cgz12345/larp-nomesh-patch/releases/download/v0.7.0/SHA256SUMS.txt) · [Release notes](https://github.com/cgz12345/larp-nomesh-patch/releases/tag/v0.7.0)

This branch maintains the original LARP compatibility path for Direct3D 12 GPUs without native mesh shaders, barycentrics or hardware ray tracing. **v0.7.0 is the recommended LARP download.** The branch tip includes later development changes.

For the current Vodka release, XeSS frame generation and the graphical launcher, see [Vodka NoMesh v0.8.0](https://github.com/cgz12345/larp-nomesh-patch/tree/vodka-patch). Each branch has its own executable and runtime folders.

> **v0.7.1 was withdrawn** after reports of crashes and rendering regressions. I released it without enough gameplay testing, and I’m sorry for the time you spent troubleshooting. Please keep your saves and shader cache when changing versions.

## First launch

1. Extract the full LARP Windows ZIP into a dedicated writable folder. Keep `larp.exe`, `shader-replace/`, the launcher and the supplied runtime directories together.
2. Run `Play-LARP-NoMesh.cmd` and select the game executable. Leave memory budgets automatic for the first run.
3. Let shader preparation finish. The default launcher keeps saves under `data/`, compiled shaders under `cache/` and logs under `logs/`.
4. Press **F10** to adjust settings. Start with frame generation off to measure native performance. To repeat setup, run `Play-LARP-NoMesh.cmd -Reconfigure`.

## Hardware reports

| GPU family | Reported behavior |
| --- | --- |
| NVIDIA Volta | The Tesla V100 is the maintainer’s test platform. |
| NVIDIA Pascal | GTX 1070 users have reported lighting flicker and device hangs in some scenes. [#18](https://github.com/cgz12345/larp-nomesh-patch/issues/18) · [#48](https://github.com/cgz12345/larp-nomesh-patch/issues/48) |
| AMD RDNA 1 | RX 5600 XT and RX 5700 XT users reported successful v0.7.0 runs. Hair rendering and performance vary by scene. [#6](https://github.com/cgz12345/larp-nomesh-patch/issues/6) · [#19](https://github.com/cgz12345/larp-nomesh-patch/issues/19) |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Slow first launch | Let shader and pipeline preparation finish. Compare the same scene after restarting with the same cache. |
| Low FPS or input lag | Turn frame generation off, check native FPS, then try 1280×720. Leave memory budgets on automatic for the first run. |
| Missing geometry, flicker or crashes | Record the scene, GPU, VRAM, driver, build and settings. Include a screenshot and the latest log from `logs/` when using the command launcher. |

For a D3D12 crash, run `Play-LARP-NoMesh.cmd -DebugDred` from a terminal in the extracted folder. The debug layer requires Windows Graphics Tools. Review logs for personal paths before attaching them to an [issue](https://github.com/cgz12345/larp-nomesh-patch/issues).

This community project uses AI-assisted development and testing. Hardware reports from players help us verify behavior beyond the maintainer’s test system.

## Development

The patched source lives in [larp/](larp/). For the published baseline, check out the [v0.7.0 tag](https://github.com/cgz12345/larp-nomesh-patch/tree/v0.7.0). See the [Windows build workflow](.github/workflows/build-test.yml) for prerequisites and packaging. The [previous technical guide](https://github.com/cgz12345/larp-nomesh-patch/blob/5c6e555727f5498162c2dcab062aa4115c869f1c/README.md) preserves historical benchmarks, tuning flags and diagnostics.

[Contribution history](docs/contributions.md) · [Third-party notices](THIRD-PARTY-NOTICES.md) · [Source license](larp/LICENSE)

## License & Credits

GPL-3.0-or-later (matching upstream LARP / Darner).

**Community code contributors:** [itszzshotz](https://github.com/itszzshotz) and [cicicitroen](https://github.com/cicicitroen). See the [original patch material and contribution provenance](docs/contributions.md) for the exact contributions and historical author attribution.

- **[@itszzshotz](https://github.com/itszzshotz)**: GTX/Pascal compatibility patches, shader optimizer and hot-path ideas, and same-GPU gameplay comparisons ([integration notes](docs/contributor-gtx-audit.md), [#25](https://github.com/cgz12345/larp-nomesh-patch/issues/25)).
- **Upstream**: [LARP](https://git.gtahub.st/gamingwithhomie69/larp) / Darner contributors.
- **Windows AMD pixel-shader fixes (`LARP_HEAP_FIRST_LANE`, `LARP_NO_LIVE_QUADS`)**: ported from upstream `v1.3.0-amd-rc.2` (with RX 5600 XT root-cause isolation by `@1titcharito-ops` in [#6](https://github.com/cgz12345/larp-nomesh-patch/issues/6)).
- **Non-DXR-1.1 clean ray-query miss lowering (`LARP_RT_MISS`) & unbuilt-BVH indoor skip list**: credited to [`cicicitroen/pascal-gtx10`](https://github.com/cicicitroen/pascal-gtx10) (GPL-3.0-or-later).
