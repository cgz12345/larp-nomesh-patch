# Vodka 0.7.1 NoMesh migration review

## Pinned inputs and scope

- Upstream Vodka: `v0.7.1`, `0585b4086b34ce767e0e2e16274ddab240ceba9a`.
- Previous cumulative NoMesh audit: `42aaf58866c015cb2b8b5680667d16536d18062f` (Vodka 0.7.0).
- The reproducible three-way merge resolves 122 conflict occurrences in 42 files. The reviewed resolution ledger and `integration.patch` are under `tools/vodka071_merge/`.
- `tools/prepare-vodka071-full.py` constructs a full source tree from the pinned upstream commits and local NoMesh overlays. The migration workflow checks that exact tree, rather than compiling an unrelated upstream checkout.
- This is a development branch, not a release or a main-branch merge.

## Upstream changes retained

- Particle single-wave path and its barrier changes.
- Upload failure propagation and descriptor publication discipline.
- Streaming retention improvements for 2D/3D textures, worker planning, and cache maintenance.
- Shader cache integrity checks, AMD floating-point and descriptor policies, and water reactive-mask updates.
- Launcher 0.7.1 source, its input and Linux-related improvements, with NoMesh identity and updater isolation retained.

## Integration corrections

| Area | Reviewed behavior |
| --- | --- |
| Hardware compatibility | Preserve automatic Mesh Shader, barycentrics and inline ray-query fallbacks; retain explicit user overrides and legacy barriers. Use the actual selected adapter for AMD/NVIDIA and RDNA2 detection. |
| Mesh emulation | Validate complete indirect records before accepting the emulated X-only representation; validate every X word, alignment and buffer bound. Do not turn transient root upload failure into a zero binding. Preserve batch scratch and descriptor rollback. |
| Shader and pipeline caches | Include the RDNA2 and effective AMD kill policy in translation settings; scope mesh variants by layout and pixel shader, preserve mesh metadata, verify entry key and digest, include all translator source modules in the build identity. Retain pipeline recency and cache trimming. |
| FSR and frame generation | Restore SDK selection for the actual context; reject invalid dimensions/jitter/motion-vector scales and invalidate temporal history on failed/missed dispatches. Preserve submission ordering and epoch checks, restore XeSS capture stages, and reconnect FSR/Ditto frame-generation format and dimensions checks before SDK creation/dispatch. |
| Launcher | Test launcher 0.7.1 identity; prevent official upstream update/rollback from replacing NoMesh. Prefer FSR for known GTX/Tesla legacy devices; cap non-DLSS automatic frame generation at 2x where appropriate; keep localized settings and migration tests. |
| DSP and audio | Update the overlap regression to the 0.7.1 block/condition-variable pool; remove the obsolete second spare pool, retain input-copy and dry fallback behavior. |
| F10 controls | Keep F10 usable during rebind; give back game input after the 350 ms unrelated-input grace and at most 2 s for a held closing source. |
| Streaming budget | Explicit 1/2 GiB category budget is not overridden by automatic sizing. It is not a GPU memory hard cap and does not replace the native aggregate streaming pool. Clarify UI labels and translations. |
| NVIDIA driver profile | Preserve the old DRS bits while setting the existing policy bit, reload from a new session and verify readback. No claim that the raw `0x40000000` value means a 1 or 2 GiB allocation. |
| Upload staging | Restore the pressure path to release the current arena only after every piece completes and the 5-second idle grace passes; retain the hot arena otherwise and clear its index on release. |
| Memory diagnostics | Parse prefixed stderr records by sample/session (PR #126, reviewed and credited). Distinguish retired object counts, unretired submission tags and graphics/compute queue fence backlogs; keep explicit zeroes and omit unavailable completed fence values. |

## Evidence and remaining validation

- The 0.7.0 cumulative baseline passed [CI 49145291719](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49145291719). That result is historical, not 0.7.1 verification.
- The intermediate [CI 49211983695](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49211983695) passed 321 shader tests (7 ignored), 85 launcher frontend tests, launcher Rust check and updater isolation. GPU library and test code type-checked; native check stopped at one obsolete DSP test initializer. Its fix is included in this revision.
- The reviewed 0.7.1 source tree `bef8e95c0e29d4a5319b0075233f68338d824cdb` passed all three jobs in [CI 49213364985](https://github.com/cgz12345/larp-nomesh-patch/actions/runs/49213364985): 321 shader tests (7 ignored), 203 runtime/HLE/application tests (1 ignored), 85 launcher frontend tests, launcher Rust check and updater isolation, plus diagnostics feature compilation. The hardware-only ambient and V100 tests reported no host GPU and skipped inside their tests. One glass-prepass filter matched zero tests because the upstream function name changed. The follow-up changes the filter to `glass_prepass` (default and override tests), and makes every filtered runtime test command fail if it matches no tests. This follow-up is CI-only; the generated runtime source is unchanged.
- Follow the [migration workflow](https://github.com/cgz12345/larp-nomesh-patch/actions/workflows/vodka-071-migration.yml) for exact source reconstruction, shader regression tests, Windows native compile, GPU/API regression tests and launcher checks. GPU-dependent tests can skip if the runner has no suitable adapter; passing CI is not actual RX 580, Vega, Radeon VII or V100 gameplay validation.
- [#105](https://github.com/cgz12345/larp-nomesh-patch/issues/105) still needs a confirmed crash cause. The previous 66-to-1189 data points measure retirement objects, not GPU submissions or proven leaked VRAM. Do not ask the reporter to repeat the async-off system-freeze experiment.
- [Upstream #1486](https://github.com/skuza-oss/vodka/issues/1486) confirms the mismatch between the previous 2 GB launcher label and the DRS readback, not a documented literal heap capacity. A true size selector remains unverified.
- [#125](https://github.com/cgz12345/larp-nomesh-patch/issues/125) is evidence of long-session streaming stalls. Descriptor/resource lifetime changes and telemetry are relevant but are not proof of a fix on the reported GTX 1660 Ti.
- RX 580 / Vega / Radeon VII hardware coverage, remaining lighting issues and large indirect mesh dispatch coverage require real rendering tests. NoMesh removes the native mesh shader requirement, but the current translator still requires D3D12 feature level 12_0 and Shader Model 6.6 (including direct descriptor heap indexing); a driver exposing less than SM 6.6 is not covered by this migration. The indirect group and record safety limits remain bounded; do not remove bounds or enable expensive universal splitting in the absence of measured coverage and performance.
- The historical purple map triangle defect fixed by PR #77 in 0.8.4 is not classified as a new open issue absent a new-version reproduction.
