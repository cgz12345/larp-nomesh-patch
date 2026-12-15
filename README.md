# Vodka NoMesh

[**Download v0.8.5 for Windows x64**](https://github.com/cgz12345/larp-nomesh-patch/releases/tag/v0.8.5) · [Release notes](docs/releases/v0.8.5.md) · [Previous release v0.8.4](https://github.com/cgz12345/larp-nomesh-patch/releases/tag/v0.8.4)

Vodka NoMesh translates mesh shader work into compute and raster passes for Direct3D 12 GPUs without native mesh shaders. It also includes compatibility paths for missing barycentrics and ray tracing.

| Choose | When to use it | Executable |
| --- | --- | --- |
| **Vodka v0.8.5** · latest public release | Vodka 0.7.0 runtime, Radeon lighting changes and Mesh batch optimizations. Keep v0.8.4 available for rollback. | `vodka.exe` |
| [LARP v0.7.0](https://github.com/cgz12345/larp-nomesh-patch/tree/larp-patch) | Use the original LARP release if it runs better on your system or you need a comparison. | `larp.exe` |

> **v0.7.1 was withdrawn** after reports of crashes and rendering regressions. I released it without enough gameplay testing, and I’m sorry for the time you spent troubleshooting. Please keep your saves and shader cache when changing versions.

## Known issues — help wanted

Reports from v0.8.3 and v0.8.4 remain open until confirmed on the affected hardware.

| Priority | Issue | Current status |
| --- | --- | --- |
| **Highest** | AMD RDNA1 (RX 5600 XT / 5700 / 5700 XT): missing lighting and shadows, black or flat grey surfaces | Under investigation. [#73](https://github.com/cgz12345/larp-nomesh-patch/issues/73), [#91](https://github.com/cgz12345/larp-nomesh-patch/issues/91). Some players report improved stability over LARP but worse lighting. The root cause has not been confirmed. |
| High | GPU hangs or crashes on older cards | Keep AMD shader compatibility defaults. A test narrowing the `LARP_NO_LIVE_QUADS` workaround caused device removal on an RX 5700; that test has been withdrawn. [Test report](https://github.com/cgz12345/larp-nomesh-patch/issues/73#issuecomment-7666544782). |
| High | Indoor reflections, overexposed specular surfaces and phone-screen rendering artifacts | GTX 1060 workaround verified by [#78](https://github.com/cgz12345/larp-nomesh-patch/issues/78#issuecomment-7666647988); AMD remains unresolved. See the GTX-only instructions below. |
| Medium | Slow texture/object streaming, VRAM pressure and stutter on older GPUs | [#79](https://github.com/cgz12345/larp-nomesh-patch/issues/79), [#85](https://github.com/cgz12345/larp-nomesh-patch/issues/85). v0.8.4 includes a low-VRAM shadow allocation fix; further improvements are needed. |

**Already addressed:** the purple map triangle/topology regression was fixed in v0.8.4 by [#77](https://github.com/cgz12345/larp-nomesh-patch/pull/77). Please report a recurrence only with the exact version and scene.

**AMD players:** please keep default shader compatibility settings. Do not repeat the withdrawn PowerShell test. If you encounter a problem during ordinary gameplay, a screenshot, GPU/driver, version and launcher log are enough; there is no need to compile or perform repeated tests.

### GTX 1060: indoor lighting and phone-screen workaround (v0.8.4)

Thanks to [@realmalikov](https://github.com/realmalikov), who confirmed that this setting fixed the overblown reflections, indoor glare and pixelated phone screen on a **GTX 1060 6 GB** in [#78](https://github.com/cgz12345/larp-nomesh-patch/issues/78#issuecomment-7666647988).

**NVIDIA Pascal only; confirmed on GTX 1060. Do NOT use this on AMD.** An RX 5700 crashed with device removal when using the same setting ([#73 test result](https://github.com/cgz12345/larp-nomesh-patch/issues/73#issuecomment-7666544782)). Other NVIDIA models are not yet verified.

If you have a GTX 1060 and encounter these specific visual issues, close the game and launcher, open PowerShell in the extracted v0.8.4 folder, and run:

```powershell
$env:LARP_NO_LIVE_QUADS='35dff73759428365,43fc2af1f70920f1,59b1ba494f18c894,b37565055f2f7d3b,c10e7d95d8266d2a'
.\vodka-launcher.exe
```

This is a temporary, session-only workaround, not a new release. To undo it, close the game, launcher and PowerShell, then launch normally. AMD users should keep the original compatibility defaults.

## v0.8.5 testing

Use [the tagged source](https://github.com/cgz12345/larp-nomesh-patch/tree/v0.8.5) for this build. Follow its **Build from source** section. The Windows package includes matching shader replacements. Keep AMD shader defaults. If lighting or performance regresses, please include the same location, settings, base FPS and a redacted log in your report. Long-session stability and RDNA 1 visuals still need confirmation.

## ❤️ Contributors wanted — PRs are welcome!

**Let's make older GPUs playable together!** I'm building this with AI and currently only have a Tesla V100 for testing. Anyone is welcome to send a PR, whether you write the code yourself or use AI. Every little improvement counts.

[**Find an issue to work on**](https://github.com/cgz12345/larp-nomesh-patch/issues) · [**Fork this project**](https://github.com/cgz12345/larp-nomesh-patch/fork) · [**Open a pull request**](https://github.com/cgz12345/larp-nomesh-patch/compare) · [Build from source](#build-from-source)

### Can you help with AMD lighting?

I don't have an AMD card myself, so any help with the [RDNA1 lighting issue](https://github.com/cgz12345/larp-nomesh-patch/issues/73) would be really appreciated! Feel free to try fixing it yourself or with your AI assistant and send a PR. Even a small fix or a useful idea helps.

The next version is being developed on [`vodka-performance-dev`](https://github.com/cgz12345/larp-nomesh-patch/tree/vodka-performance-dev). You can find the [investigation notes](https://github.com/cgz12345/larp-nomesh-patch/blob/vodka-performance-dev/docs/rdna1-lighting-followup.md) here. No coding experience? That's fine too — just playing and sharing feedback helps a lot.

### Things we could use help with

| Area | Contributions we especially need |
| --- | --- |
| AMD & older NVIDIA GPUs | RX 5600/5700 XT and GTX 10-series compatibility, device hangs, crashes and long-session stability |
| Even older GPUs | Help bring support to AMD Polaris (RX 470/480/570/580/590), Vega (RX Vega 56/64 and Radeon VII), and other older GPUs where technically feasible. Hardware testing and compatibility patches are especially welcome. |
| Rendering correctness | RDNA1 lighting/shadows, rendering anomalies, reflections and missing geometry |
| Performance | CPU/GPU profiling, shader translation, memory management, stutter and 1% lows |
| Upscaling & frame generation | XeSS/FSR compatibility, ghosting and frame pacing |
| First-time contributors | Reproduction scripts, regression tests, build fixes and better documentation |

### Your first PR

1. Fork the repository and create a branch from `vodka-performance-dev` for full 0.7.0 migration work, `vodka-patch` for the public replay path, or `larp-patch` for LARP-specific changes.
2. Pick an open issue, investigate it, and make a focused change. For Vodka, keep the reproducible changes in `vodka-port/` and the integration tooling rather than committing the generated source tree.
3. Open a PR, link the issue, explain the suspected cause and what you changed. Include your GPU, driver, before/after results and what you have or have not tested.

**Small PRs are welcome!** You don't need to fix everything. Feel free to use Codex, Claude Code, Cursor or any other AI tool. Just tell us what you changed and whether you were able to test it. Thanks for helping!

For a starting point, see [AGENTS.md](AGENTS.md) and the [build instructions](#build-from-source). Submit source changes only, not game binaries, assets or compiled shader caches. Contributions will be reviewed, and accepted work will be credited to its authors.

## First launch

Extract the whole ZIP into a new writable folder. Keep the DLLs and shader folders together. Use the same launcher and cache for preparation and play.

### Recommended settings

On my **Tesla V100 16 GB**, I use **1664×936**, **XeSS Balanced** for upscaling and **XeSS frame generation 2×**. Selecting 1680×1050 fell back to 1664×936 on my system. Start with automatic memory budgets. Restart after changing resolution or frame generation. If performance is poor, try 1280×720 with frame generation off to check base FPS.

### Recommended — prepare shaders before playing

1. Open `vodka-launcher.exe` and select your game folder.
2. In **Settings → Advanced**, search for **Lazy Pipeline Compilation** and leave it **off**.
3. Click **Prepare Shaders** and wait for it to finish. Then click **Play**. Let the initial pipeline loading finish too.
4. Keep the cache between runs. Some effects can still stutter the first time you see them.

### Start sooner — skip the separate preparation step

In **Settings → Advanced**, enable **Lazy Pipeline Compilation**, then click **Play** directly. Skip **Prepare Shaders**. The game still prepares compute and previously used graphics pipelines while loading. New graphics pipelines compile as needed, so entering a new area can briefly reduce FPS. To return to full preloading, turn the option off and follow the recommended steps above.

### PowerShell alternative

Open PowerShell in the extracted folder. Choose **one** of the following methods. Replace the example path with the folder containing `game_scarlett_master.exe`.

**Prepare first, then play** (recommended)

```powershell
$game = 'D:\Games\YourGame'
$env:LARP_CACHE_DIR = Join-Path $PWD 'cache'
$env:LARP_SHADER_REPLACE = Join-Path $PWD 'shader-replace'
.\vodka.exe prepare-shaders "$game"
if ($LASTEXITCODE -eq 0) {
    .\Play-LARP-NoMesh.cmd -GameExe "$game\game_scarlett_master.exe"
}
```

If memory is tight, add `--jobs 4` to the preparation command. The launcher normally skips the optional `--pipelines` driver check. Leave that flag out for ordinary play.

**Start directly and allow menu input during warmup** (optional)

```powershell
$game = 'D:\Games\YourGame'
$env:LARP_LAZY_PIPELINES = '1'
$env:LARP_NO_HOLD = '1'
.\Play-LARP-NoMesh.cmd -GameExe "$game\game_scarlett_master.exe"
```

`LARP_LAZY_PIPELINES` defers unseen graphics pipelines. `LARP_NO_HOLD` releases the startup menu input hold. Neither removes all loading or compilation stalls. Close this PowerShell window after playing to discard these session settings.

## Hardware notes

To verify XeSS 2×, compare presents per second with pictures shown in the log during steady gameplay.

| GPU | Evidence and limits |
| --- | --- |
| NVIDIA Volta | Local V100 gameplay confirmed XeSS 2× output. |
| NVIDIA Pascal | GTX 10-series users have reported lighting artifacts and GPU hangs on earlier builds. [#18](https://github.com/cgz12345/larp-nomesh-patch/issues/18) · [#48](https://github.com/cgz12345/larp-nomesh-patch/issues/48) |
| AMD RDNA 1 | Some RX 5600/5700 XT users have entered and played the world; lighting/shadow loss and stability remain under investigation. [#73](https://github.com/cgz12345/larp-nomesh-patch/issues/73) · [#91](https://github.com/cgz12345/larp-nomesh-patch/issues/91) |

XeSS frame generation depends on the GPU and driver. Intel recommends Radeon RX 6000 or newer for AMD systems. [Intel XeSS hardware guidance](https://www.intel.com/content/www/us/en/developer/topic-technology/gamedev/xess.html)

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Slow first launch | Let shader and pipeline preparation finish. Compare the same scene after restarting with the same cache. |
| Low FPS or input lag | Turn frame generation off, check native FPS, then try 1280×720. Leave memory budgets on automatic for the first run. |
| Missing geometry, flicker or crashes | Record the scene, GPU, VRAM, driver, build and settings. Include a screenshot and the latest log from `logs/` when using the command launcher. |

For contributors investigating a D3D12 crash, run `Play-LARP-NoMesh.cmd -DebugDred` from a terminal in the extracted folder. The debug layer requires Windows Graphics Tools. Review logs for personal paths before attaching them to an [issue](https://github.com/cgz12345/larp-nomesh-patch/issues).

> **Security:** Do not run untrusted PowerShell scripts posted in issues. The v0.8.4 topology fix for the purple map triangle was verified by its contributor; report any recurrence with the exact build.

This community project uses AI-assisted development and testing. Hardware reports from players help us verify behavior beyond the maintainer’s test system.

## How the branches relate

Both branches share [fd650bb](https://github.com/cgz12345/larp-nomesh-patch/commit/fd650bb970f16ac4f08de8f9e99a187ee6c4d6b9). Vodka builds from a pinned [upstream Vodka](https://github.com/skuza-oss/vodka) checkout plus this repository’s migration patches. The `larp/` directory supplies inputs to that process. Compare the generated `vodka-integration/` tree with LARP before porting a change.

| Area | Vodka implementation |
| --- | --- |
| Already present | XeSS SR and FG, the FFX include path from [#43](https://github.com/cgz12345/larp-nomesh-patch/pull/43), device-removal fence handling, mono audio fallback, adaptive streaming budgets and in-world pipeline worker limits. |
| Texture memory | Vodka compacts sparse heaps by moving live textures and dropping cached ones. LARP has a separate optional heap eviction policy (`LARP_KEPT_BY_HEAP`). |
| XeSS history | Vodka checks the input epoch, dimensions and flags. LARP also compares successive camera views and explicitly pauses FG on bypassed presents. |
| Experimental features | LARP’s `LARP_FOCUS_MASK_CLEAR` switch has no corresponding Vodka implementation in this snapshot. |

This comparison covers [Vodka 89c42a0](https://github.com/cgz12345/larp-nomesh-patch/tree/89c42a0f62caa8344e1198f1013e0280325234fe) and [LARP 5c6e555](https://github.com/cgz12345/larp-nomesh-patch/tree/5c6e555727f5498162c2dcab062aa4115c869f1c). The LARP branch includes development work beyond the v0.7.0 download.

### Build from source

Use the [full development workflow](.github/workflows/vodka-070-full.yml) and [migration notes](docs/vodka-070-backport.md). This branch uses the complete 0.7.0 source reconstruction, not the old staged replay. In a clean checkout (Git with LF line endings, Python 3, PowerShell):

```powershell
git init vodka-base
git -C vodka-base config core.autocrlf false
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 8c65543e1b02bdb7c3c84e28a6f285f5685c7121:refs/heads/replay-base ad61e45734ef790fe2de3f16e425eb566e48fc2d:refs/heads/vodka070
git -C vodka-base checkout --detach refs/heads/replay-base
python tools/prepare-vodka070-full.py --vodka vodka-base --out vodka-integration --ledger full070.json
```

The output directory must be new. Fetch the FidelityFX SDK and build from `vodka-integration` as in the workflow. Preserve the generated shader replacement variants when deploying. The old `prepare-vodka-port.py` path is retained only as a staged fallback.

[Community contribution history](https://github.com/cgz12345/larp-nomesh-patch/blob/larp-patch/docs/contributions.md) · [Third-party notices](THIRD-PARTY-NOTICES.md) · [Earlier tuning guide](https://github.com/cgz12345/larp-nomesh-patch/blob/89c42a0f62caa8344e1198f1013e0280325234fe/README.md)

## License & Credits

GPL-3.0-or-later (matching upstream LARP / Darner).

- **[@itszzshotz](https://github.com/itszzshotz)**: GTX/Pascal compatibility patches, shader optimizer and hot-path ideas, and same-GPU gameplay comparisons ([integration notes](docs/contributor-gtx-audit.md), [#25](https://github.com/cgz12345/larp-nomesh-patch/issues/25)).
- **[@LRigsLana](https://github.com/LRigsLana)**: verified map topology and indoor ambient fixes ([#77](https://github.com/cgz12345/larp-nomesh-patch/pull/77), [#74](https://github.com/cgz12345/larp-nomesh-patch/pull/74)).
- **[@lucabae](https://github.com/lucabae)**: RX 580/Polaris PSO capability investigation, real-hardware validation, and the original rasterizer, blend, sampler and depth-bounds compatibility fix ([PR #144](https://github.com/cgz12345/vodka-legacy/pull/144), [#141](https://github.com/cgz12345/vodka-legacy/issues/141)); the fix was adapted for the 0.8.7 candidate's generated source and cache handling.
- **[@rafabots](https://github.com/rafabots)**: session-watch log parser and regression tests ([PR #126](https://github.com/cgz12345/vodka-legacy/pull/126)).
- **[@joacoaurinegro17-lgtm](https://github.com/joacoaurinegro17-lgtm)**: controlled low-VRAM measurements ([#85](https://github.com/cgz12345/larp-nomesh-patch/issues/85)).
- **[@KotTyzik](https://github.com/KotTyzik)**: RX 5700 compatibility testing and device-removal log ([#73](https://github.com/cgz12345/larp-nomesh-patch/issues/73#issuecomment-7666544782)).
- **[@realmalikov](https://github.com/realmalikov)**: GTX 1060 lighting and phone-screen workaround verification ([#78](https://github.com/cgz12345/larp-nomesh-patch/issues/78#issuecomment-7666647988)).
- **[@1titcharito-ops](https://github.com/1titcharito-ops)**: controlled RX 5600 XT performance/VRAM comparison and v0.8.4 fix verification ([#6](https://github.com/cgz12345/larp-nomesh-patch/issues/6#issuecomment-7666682420)).
- **Upstream**: [LARP](https://git.gtahub.st/gamingwithhomie69/larp) / Darner contributors.
- **Windows AMD pixel-shader fixes (`LARP_HEAP_FIRST_LANE`, `LARP_NO_LIVE_QUADS`)**: ported from upstream `v1.3.0-amd-rc.2` (with RX 5600 XT root-cause isolation by `@1titcharito-ops` in [#6](https://github.com/cgz12345/larp-nomesh-patch/issues/6)).
- **Non-DXR-1.1 clean ray-query miss lowering (`LARP_RT_MISS`) & unbuilt-BVH indoor skip list**: credited to [`cicicitroen/pascal-gtx10`](https://github.com/cicicitroen/pascal-gtx10) (GPL-3.0-or-later).
