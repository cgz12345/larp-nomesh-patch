# Vodka 0.7.5 synchronization candidate (Legacy 0.8.8)

The development branch is based on Legacy candidate `a6bac01` and stock Vodka `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf` (0.7.5, 21 commits since 0.7.2). It does not advance the public release branch. The core integration tree is `861589d6715d2fd7afb4ef7092015aafe98a5cee` (1367 files). The community follow-up tree is `61047aef1eb4e3206f2894edab2e2f0ea10e7c72` (1368 files). The compatibility follow-up tree is `bfd78899020e3b4b88e103a49b2f33d49bdcf271` (1368 files).

## Synchronized

- 0.7.3/0.7.4/0.7.5 upstream launcher features, including Japanese, Auto subrender workers (retains the Legacy explicit async-compute preference), Rain Fix controls, Reflex 2 Frame Warp runtime installation, DLSS 5 runtime choices and localized status.
- Stock NVIDIA sun-tile unpromoted compute guard, runtime shader replacement binding/digest validation adapted to the three still-promoted Legacy shaders, and the Issue #128 ambient binding and unpromoted GI replacement fix.
- Fast BCPack 0.2.0 with the upstream exact decoder-parity guards, XMA/audio updates, DirectStorage scheduling, detile scratch pools, opt-in detile wave batching, mip background maintenance, sharded heap pools and descriptor change tracking, RAM telemetry, core-aware subrender scheduling, input, DXGI and settings fixes.
- Existing NoMesh mesh emulation (including replacement retention), Legacy barriers, cross-queue safety, HD/SD and wide/no-ray variants, pager pause-loan policy, graphics PSO compatibility, old launcher NVIDIA heap requests and independent updater restrictions are retained.

## Deliberate exceptions and risks

The follow-up core integration adds the upstream pager's arena publication, warm committed-block pool and off-lock bounded reclaim/retry while retaining Legacy category budgets, streaming-pause loans and refusal rollback. The upstream command-list recording ownership/pinning and thin direct translation now retain Legacy mesh batch ordering, indirect-emulation fallback and HUD-less cleanup. The new submission snapshot/card planner preserves Legacy indexed writes and its cross-queue synchronization. The promoted-stage cache, per-stage epoch checking, typed raw views and target-specific retirement invalidation are integrated; the cache is not used when mesh emulation binds a stage with different title and host root domains. The scoped texture/barrier experiment remains opt-in and is disabled on Legacy barriers; the upstream rain constant-buffer copy barriers run only with enhanced barrier support, while the existing explicit legacy transitions and UAV ordering are retained. Detile batching still respects ordering and remains opt-in.

The upstream auto-repair of stock shader sidecars and stock pack digest remain deliberately excluded, since Legacy has different compiled replacements and deliberately deletes four ambient promotion sidecars. Upstream stock cache snapshot tests are replaced by the Legacy VSH6 contract test plus pinned source and deployment checks. The upstream release claims of zero shader rebuild are not applicable to this fork. New architecture and GPU-dependent behavior require actual Windows/GPU regression testing before release.

## Validation

- Both integration patch SHA-256 digests and source tree replay from stock 0.7.5; all 1367 files checked against ledger.
- Windows-target Rust type checks for the app, GPU, HLE, game and tests with diagnostics/replay passed in an isolated cross-check that stubs native SDK, DXC, Opus, libdeflate and allocator build/link steps. This is not a complete Windows build.
- Linux x86-64 format library: 96 tests passed, 2 ignored by upstream.
- Launcher frontend: 167 tests passed and TypeScript check succeeded.
- First-pass native Windows CI passed shader, runtime type checks and runtime regression tests; the follow-up runs a separate gate including pager, barriers, thin recording, promoted stage cache, card planning and legacy copy tests. Native Windows CI is required for the follow-up shader compilation/runtime tests, launcher backend and package; actual GPU testing is still required. No release or tag is created.

## Reproduce

```powershell
git clone --branch vodka-dev https://github.com/cgz12345/vodka-legacy.git
cd vodka-legacy
git init vodka-base
git -C vodka-base fetch --no-tags https://github.com/skuza-oss/vodka.git 926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf:refs/heads/vodka075
python tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json
python tools/verify-vodka071-source.py --source vodka-candidate --ledger candidate075.json --expected-tree 5b8797af2395ada500cfc6059fd26183bd66673d
```

Compare against the validated 0.7.2 Legacy candidate `a6bac01` before switching hardware testing over. In particular, check the Issue #128 day/night and vehicle geometry, shader-cache warm and cold behavior, long driving, pressure and frame-time pacing. The branch contains source integration and a CI gate, not a tested public build.

## Community contribution follow-up

Credit: [@65tiankehan](https://github.com/65tiankehan), [larp-gtx10xx source and documented measurements at 47d541b](https://github.com/65tiankehan/larp-gtx10xx/blob/47d541b639d08ba740ecf2a35d1fb1156bb87a67/docs/fork.md), GPL-3.0-or-later.

- [Warm manifest checkpoint (477d4fe)](https://github.com/65tiankehan/larp-gtx10xx/commit/477d4fe): keep Legacy's existing asynchronous startup and render-phase checkpoint; incorporate explicit disk-cache-disabled and missing-host messages. This avoids adding synchronous I/O.
- [Descriptor reservations (d7c6288)](https://github.com/65tiankehan/larp-gtx10xx/commit/d7c6288): the fixed experimental 1M-slot compact profile already enlarges title capacity from 606,782 to 901,694 slots; preserve separate matching shader packs. It remains opt-in; no arbitrary reservation values or heap-limit override.
- [Descriptor table demand (f40fe1c)](https://github.com/65tiankehan/larp-gtx10xx/commit/f40fe1c): adapt the peer's counters to the shared direct/thin state application point. Set `LARP_DESC_STATS=1` for a diagnostic run; normal frame reports log interval request counts, same-slot repeats without a refill, and distinct title base handles. The set is bounded to 65,536 distinct handles; `truncated=true` means a lower bound, not a precise working-set size. No raw addresses are written and the diagnostic does not change cache identity, heap layout, or bindings. Turn it off for performance benchmarks.
- Software BVH traversal (3e0212b) is not enabled: bypassing all recognized ray sites on the newer architecture can change non-RT replacement/AS behavior. Dual heaps (5a–5e) crashed on the peer’s actual GTX 1060. The paging dry run is not actual paging; these experimental paths are not merged.

The peer follow-up contains no shader source edits and changes neither default rendering nor heap reservations. Rebuilding the executable can change the existing warm-manifest executable identity. Its new Rust tests and the compact generator are included in native CI. Actual GPU validation is still required.


## Compatibility follow-up: community comparisons

No public release was created. The following are independently adapted changes, not cherry-picks. All cited compatibility forks are GPL-3.0-compatible:

| Reference | Finding and decision |
|---|---|
| [vix0e0e/VIctory-LITE](https://github.com/vix0e0e/VIctory-LITE), [issue #4](https://github.com/vix0e0e/VIctory-LITE/issues/4) | Their post-scene OOM investigation uses WDDM non-local pressure and idle window reclamation. Legacy already normalizes placed SRV/UAV and resource description padding and already samples non-local pressure (80/88% with hysteresis), but the latter previously only logged. Connect it to idle upload pools and loose shadow windows; at critical pressure also trim empty host heaps and completed staging arenas. Existing reference/fence/idle checks remain required. Do not lower live texture resolution or shrink the title's descriptor capacity as part of this change. |
| [bymsec/victory-rx580 technical notes](https://github.com/bymsec/victory-rx580/blob/main/rx580/NOTES.md), [RX5700XT-Larp's comparison](https://github.com/ahmedahah4/RX5700XT-Larp/blob/main/docs/oldwolf-v0.3.3-review.md) | On six-thread CPUs overly aggressive scheduling and undersized mesh output slots caused periodic missing geometry and stalls. Legacy already splits oversized emulated mesh dispatches and caps title priority on small CPUs. Its opt-in submit-ahead worker still used HIGHEST unconditionally; use NORMAL with at most eight available logical processors, retaining the former priority on larger pools. Do not adopt half-rate shadows, unverified skip lists or incompatible shader replacement descriptor layouts. |
| [gabztoo/LumeGX-RDNA1](https://github.com/gabztoo/LumeGX-RDNA1), [ahmedahah4/RX5700XT-Larp](https://github.com/ahmedahah4/RX5700XT-Larp) | Measured RDNA1 nonuniform heap index hang. The existing AMD first-lane/no-live-quads defaults and guarded non-RT lighting are retained. No interior stencil-mask port yet: the peer's own tests did not establish the interior bit on character faces. |
| [vkd3d-proton](https://github.com/HansKristian-Work/vkd3d-proton) | Linux/Proton translation context: keep removal detection separate from successful fence completion. Legacy had unchecked fallback Win32 event waits. All host card waits now require WAIT_OBJECT_0; device removal is checked even in report/off modes. No new time limit is imposed in those modes. |

Additional local defects addressed: the legacy buffer read state is restricted to compute-legal bits on compute lists; resolve validates host sample counts/subresource ranges and uses actual mip extents rather than base dimensions before recording (invalid host resolves are logged and omitted). Thin-list and frame-generation fence waits now report their own stall categories. The resolve guard can leave a destination unchanged when the title sends an invalid host resolve; the warning identifies the case for follow-up rather than claiming the image is correct.

**Still open:** the exact cause of the Vega invalid command-list close (#142/#152), GTX 1070M stalls/removal (#137), RDNA1 descriptor overflow/lighting (#154), and night/geometry flicker (#158). Neither the 1M host heap nor its compact experimental layout covers every declared title slot; actual descriptor paging/binding coverage requires hardware validation and matching shader ABI. Do not increase the driver heap limit, disable the AMD pixel-shader workarounds, or change exposure defaults to mask these issues without measurements.

Source replay/ledger verification succeeded locally for all 1368 files; memory lifecycle (8) and compact layout generator (2) tests passed. This environment does not contain Rust/MSVC or a physical GPU. Native Windows CI now includes the new `compat_` tests and the modified upload pool test, but those tests and actual GPU playback of this follow-up are not yet verified.


## Terrain, lighting and XeSS follow-up

Final candidate tree: `5b8797af2395ada500cfc6059fd26183bd66673d` (1368 tracked source files). The artifact, VERSION.txt and source ledger now consistently identify the unpublished 0.8.8 candidate rather than the previous 0.8.7 sync label.

- [Vodka PR #2571](https://github.com/skuza-oss/vodka/pull/2571), [@ripsnortntear](https://github.com/ripsnortntear): apply the existing sun-tile unpromoted guard to the same two single-compute pipelines on every adapter. Binding layout and translation are selected together; all unrelated promotion remains enabled. Neither hash has a deployed replacement in this candidate. Upstream issue #2516 reports that disabling promotion globally helped RDNA4; this narrow guard still needs hardware validation.
- [Vodka PR #2209](https://github.com/skuza-oss/vodka/pull/2209), [@HombaGay420](https://github.com/HombaGay420): match the required shoreline RGBA32F UAV and R11G11B10_FLOAT RTV+UAV flags by containment instead of equality. Keep the existing full-overlap exception and other format/dimension exclusions. This can allocate separate memory for affected partial overlaps.
- [Vodka PR #1910](https://github.com/skuza-oss/vodka/pull/1910), [@whiledos](https://github.com/whiledos): include a live XeSS frame-generation swapchain in the existing 512 MiB copy-placement reserve on budgets under 10 GiB; no reserve is added on larger budgets and multiple upscalers do not stack the reserve. Also adapt the 35 exact terrain-transform / cascade shader hashes from the PR. On AMD using the strict floating-point defaults these use the existing legacy multiplication shortcut only if the current bounded-operand, class-check and finite-value guards allow it. No global fast-math change. Set `LARP_SHORE_MUL=0` for a comparison run; explicit `LARP_SHADER_OPT` or `LARP_AMD_FAST_FP` takes precedence. The per-shader rule and effective translation settings participate in shader and warm-manifest cache identity. Changing translator source can require recompilation.
- The packed fog/water coordinate UINT view transport from #1910 requires matching producer/consumer descriptors, host binding and cache serialization changes. It is not ported in this follow-up. The original terrain disappearance reported by Legacy #146/#153/#155/#159 and stock Vodka #2058/#2369/#2839 cannot yet be marked fixed. In particular, the sun guard was introduced after the initial 0.7.1 regression.

Native CI includes the new exact compute guard, shoreline alias, XeSS budget and per-shader selection tests. Test the same beach/mud/forest and indoor scenes with 0.8.5, 0.8.7 and this 0.8.8 candidate, cold and warm cache; then compare `LARP_SHORE_MUL=0` on AMD at the same settings. Check 8 GB RDNA1 with XeSS FG off/on and record actual base FPS and DXGI budget. No public release was created; no local GPU playback is claimed.


## RX 580 8 GB performance follow-up (`rx580-perf-followup.patch`)

Final candidate tree: `4f39fe980057f5d9a435054361e8ad24445ba66c` (1368 tracked source files). Adapts three single-variable changes that were benchmarked across repeatable 2-run warm A/B sessions on a physical AMD Radeon RX 580 2048SP 8 GB (Ryzen 5 5500, 16 GB RAM, Windows 11 Pro 25H2, 1280x720, FSR FG 2x, 0 crashes / 0 dropped frames / 0 refused PSOs) on the v0.8.6 baseline (cumulative native world FPS `9.15 -> 11.05 FPS`, `+20.8%`):

- **8 GB `LARP_SHADOW_SLABS` default threshold (`crates/larp-gpu/src/ownedslab.rs`)**: real 8 GB GPUs on Windows report slightly below `8192 MiB` via DXGI `DedicatedVideoMemory` due to driver/firmware reservations (e.g. RX 580 8 GB reports `8170 MiB`), so `dedicated_bytes >= (8u64 << 30)` left `LARP_SHADOW_SLABS` off by default on 8 GB cards. Lower the default floor to `7500 MiB` (`7_500u64 << 20`) so 8 GB cards opt in by default while 4–6 GB cards remain off. Verified `+8.1%` (`9.15 -> 9.89 FPS`, 2 warm runs `9.88` / `9.90`, `0/0/0/0`) on RX 580.
- **Event-driven frame-generation fence wait (`crates/larp-gpu/src/dlssfg.rs`)**: replace the `200 µs` sleep-poll loop in `Presenting::wait_value` with an owned auto-reset Win32 event (`CreateEventW`, `ResetEvent`, `ID3D12Fence::SetEventOnCompletion`, `WaitForSingleObject` in `1..=100 ms` slices, closed on `Drop`). Preserves `crate::stall::doing(Doing::FrameGenWait, target)`, preserves `completed()` device-removal detection (`u64::MAX` is never treated as completion), and keeps the `200 µs` sleep fallback if `SetEventOnCompletion` fails. Verified `+7.4%` (`10.29 -> 11.05 FPS`, 2 warm runs `11.24` / `10.86`, `p99 117.7–126.9 ms`, `0/0/0/0`) on RX 580.
- **Opt-in `LARP_LEGACY_MUL_ADD_ZERO=1` switch (`crates/larp-shader/src/emit/{lower.rs,mod.rs}`, `crates/larp-shader/src/lib.rs`)**: off by default so strict floating-point safety defaults and `LARP_SHORE_MUL` behavior remain untouched. When explicitly enabled, `legacy_product` emits `a * b + 0.0` instead of the 2-compare + `or` + `select` sequence for legacy float products (`v_mul/mac/mad_legacy_f32`), and participates in `larp_shader::SWITCHES` so shader cache keys stay isolated. Verified `+4.0%` (`9.89 -> 10.29 FPS`, `p99 132.4 -> 128.4 ms`, `0/0/0/0`) on RX 580 when opted in.

Source replay/ledger verification (`prepare-vodka075.py` + `verify-vodka071-source.py`) and local Windows unit tests (`larp-shader --lib`, `larp-gpu --lib ownedslab`, `dlssfg::tests`, `frame_generation_`, `shader_cache::tests`) pass on the 0.8.8 candidate; gameplay A/B numbers above are from the v0.8.6 RX 580 test harness and should be re-validated on the 0.8.8 candidate build.
