# Vodka Legacy 0.7.2 —— NoMesh 模拟路径「根参数绑定消除」A/B 实机验证报告

GPU：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78，无功耗限制，1530 MHz 上限）
场景：1280×720 windowed / FSR Quality / 存档 7952987A / 同一机位 / Americas
日期：2026-12-15（Asia/Shanghai）

- A 组（优化前）：`3738e334fe83f985fa449611326ce645463deebd`
- B 组（优化后）：`d774a2d9d666a75c67e9822c51d3ca4330e6570a`（= A + `mesh-recording-opt.patch.gz`）
- 源码均由 `tools/prepare-vodka072.py` 从上游 `skuza-oss/vodka` @ `eeb86ae`（0.7.2）生成，树哈希与二进制 sha256 见 [BUILD-COMMIT.txt](build/BUILD-COMMIT.txt)

---

## 1. 结论

**保留（默认开启），但“继续完善”——本场景测不到端到端收益，不能宣称性能提升。**

1. **无回退**：平均/原生呈现 FPS 30.00 vs 30.00，1% Low 28.90 vs 28.80（−0.37%），P99 34.31 vs 34.40 ms（+0.28%），本地显存 −0.71%，GPU 利用率 97.8% vs 97.9%——全部在 run 间抖动内；画面逐帧一致，无几何缺失、闪烁、崩溃。
2. **机制确实在真实游戏里生效**：B 组每帧省略 **13,845.6 次 prep 根参数写入 + 24,071.5 次 extra 根参数写入**，合计 **约 3.79 万次/帧**（20.9 fps 下约 79 万次/秒）。按每 draw 单位最多 4 个可省略写入点估算，真实场景的冗余绑定消除率约为 **51%**，远低于合成测试的 90.6%（合成用例的 pipeline/参数几乎完全不变，真实逐帧场景每帧都在换 PSO 与参数）。
3. **CPU 录制侧只有小幅、非显著的下降**：`mesh_batch_record` 17.909 → 17.497 ms/帧（−2.30%，但 A 组的 run 内 sd = 0.38、B 组 sd = 0.96，差值小于抖动），`submission` 14.113 → 13.533 ms/帧（−4.11%，其中 b-prof3 为离群值）。调用次数 **没有增加**（182.3 → 182.6，+0.17% 属噪声），因此**不存在“新增相等性比较开销吃掉收益”的现象**。
4. **GPU 侧无退化**：mesh emulation prepare / compute / raster 分别 1.483→1.487、6.024→5.993、3.948→3.951 ms/帧（全部 ±0.5% 内），最长单次 stretch 变化 ≤0.016 ms。

**判定理由**：该优化是 CPU 录制侧的冗余写命令消除，收益与“每帧 root 写入次数”成正比；而本场景 GPU 利用率 ~98%、被 30 fps 上限锁死（P50 = 33.34 ms），CPU 余量充足，因此收益被完全掩盖。要给出“性能提升”结论，必须在 CPU 受限条件下复测（见 §8）。

---

## 2. 测试协议

| 项目 | 设置 |
|---|---|
| 构建 | `cargo build --locked --release -p larp`，`RUSTFLAGS=-C target-cpu=x86-64-v3`，LTO=fat，codegen-units=1，两组并行编译各 5m28s |
| 部署 | `deployA` / `deployB` 完全独立的 0.8.6 目录结构（含各自 shader-replace 95 dxil），互不覆盖 |
| 帧生成 | **关闭**（`-FG off`） |
| 分辨率/画质 | 1280×720 windowed，FSR Quality，未改动任何画质项 |
| 缓存 | 每组先冷跑一次预热把着色器/管线缓存落盘，正式采样全部热缓存（compile=0 wait=0） |
| 门控 | `pipelines ready (compiling=0 waiting=0)` + 进世界（`local_used_bytes > 4 GB`）后才开始计时 |
| 正式采样 | **每组 3 次 × 60 s**，窗口统一为进世界后 120 → 180 s（CSV elapsed 约 193–255 s），关闭性能诊断（`LARP_BENCH_CPU=0`、`LARP_CARD_TIMES=0`） |
| 插桩短测 | 每组 **3 次 × 40 s**，窗口统一为进世界后 120 → 160 s，开启 `LARP_BENCH_CPU=1` + `LARP_CARD_TIMES=1`，使用 `--profile diag --features diagnostics` 构建 |
| GPU 采样 | nvidia-smi 5 s 间隔，与 CSV 末帧时间对齐后取窗口内均值 |

**关于诊断构建的插桩（务必注意）**：上游 0.7.2 中 `mesh_emu::report()` 是死代码——没有任何 `on_report` 注册点，因此即使开 `--features diagnostics` 也不会输出 `mesh_emu/frame` 计数。为了让 `prep_root_elided` / `extra_root_elided` 可读，在两组的诊断树里**对称地加了一行**（`crates/larp-gpu/src/host.rs` 的 `#[cfg(feature = "diagnostics")]` 报告块内调用 `crate::mesh_emu::report(frames);`）。该行只把已有计数器接到现有日志通道，不改变采样与计数逻辑，A/B 完全对称，且**不进入参与帧率对比的 release 二进制**（release 为原始未插桩构建，sha256 见 BUILD-COMMIT.txt）。测试结束后两个部署目录的 `vodka.exe` 已还原为 release 版本（`vodka-release.exe` 保留为备份）。

---

## 3. 帧率与稳定性（release 构建，3×60 s 均值）

| 指标 | A 优化前 | B 优化后 | 变化 |
|---|---:|---:|---:|
| 平均 FPS | 30.00 | 30.00 | +0.00% |
| 原生呈现 FPS | 30.00 | 30.00 | +0.00% |
| 1% Low FPS | 28.90 | 28.80 | −0.37% |
| P50 帧时间 ms | 33.34 | 33.33 | −0.02% |
| P95 帧时间 ms | 33.84 | 33.87 | +0.09% |
| P99 帧时间 ms | 34.31 | 34.40 | +0.28% |

单次明细（P99 ms / 1% Low FPS）：a1 34.30 / 28.86，a2 34.24 / 28.95，a3 34.38 / 28.90；b1 34.49 / 28.69，b2 34.30 / 28.95，b3 34.42 / 28.75。B 的三次波动范围与 A 重叠，无系统性差异。

> 30 fps 是帧生成关闭下的场景上限（GPU 利用率 97.8–97.9%、显存 7.3 GiB、SM 1530 MHz 满载），不是 CPU 瓶颈——这正是本场景无法反映该优化收益的原因。

## 4. 显存与 GPU 占用（采样窗口）

| 指标 | A 优化前 | B 优化后 | 变化 |
|---|---:|---:|---:|
| 本地显存峰值 MiB | 7,387.4 | 7,335.0 | −0.71% |
| 共享内存峰值 MiB | 1,375.9 | 1,380.2 | +0.31% |
| GPU 利用率均值 % | 97.8 | 97.9 | +0.06% |
| nvidia-smi 显存均值 MiB | 7,409.9 | 7,348.3 | −0.83% |

显存差异来自场景流送抖动（同组三次本身相差 70–120 MiB），不是优化引入。

## 5. Mesh GPU 分阶段（诊断构建，3×40 s 均值）

| 阶段 | A ms/帧 | B ms/帧 | 变化 | A 最长 ms | B 最长 ms |
|---|---:|---:|---:|---:|---:|
| mesh emulation prepare | 1.483 | 1.487 | +0.30% | 0.055 | 0.059 |
| mesh emulation compute | 6.024 | 5.993 | −0.50% | 0.321 | 0.253 |
| mesh emulation raster | 3.948 | 3.951 | +0.09% | 0.346 | 0.362 |

三阶段合计约 11.46 vs 11.43 ms/帧。B 的改动只在 D3D12 命令录制侧，不改 dispatch/PSO 数量，因此 GPU 分阶段保持一致符合预期——这同时说明**没有把开销挪到 GPU 侧**。

## 6. CPU 录制（LARP_BENCH_CPU，累计值窗口差分 / 窗口帧数）

| 阶段 | A ms/帧 | B ms/帧 | 变化 | A 调用/帧 | B 调用/帧 | 变化 |
|---|---:|---:|---:|---:|---:|---:|
| mesh_batch_record | 17.909 | 17.497 | −2.30% | 182.3 | 182.6 | +0.17% |
| submission | 14.113 | 13.533 | −4.11% | 9.7 | 9.8 | +0.42% |
| descriptor_sweep | 0.141 | 0.128 | −9.18% | 9.7 | 9.8 | +0.42% |
| heap_upload_send | 0.929 | 0.914 | −1.62% | 5.8 | 5.9 | +0.39% |
| heap_pick_pass | 5.102 | 4.944 | −3.09% | 1.0 | 1.0 | +0.33% |
| list_recycle | 1.880 | 1.840 | −2.09% | 9.7 | 9.8 | +0.42% |
| copyback_record | 0.155 | 0.147 | −4.72% | 8.8 | 8.8 | +0.41% |
| plan_card_order | 0.042 | 0.040 | −4.38% | 9.7 | 9.8 | +0.42% |
| late_blocked / mip_maintenance | 0.010 | 0.010 | — | 10.7 | 10.8 | +0.42% |

**逐次数据与显著性**（ms/帧）：

- `mesh_batch_record`：A 17.685 / 18.446 / 17.595（均值 17.909，sd 0.382）；B 16.202 / 18.496 / 17.794（均值 17.497，sd 0.960）。
- `submission`：A 14.162 / 14.188 / 13.989（sd **0.088**，非常稳定）；B 13.944 / 13.846 / 12.810（sd 0.513，b-prof3 为离群）。

判读：A 的 `submission` 抖动只有 0.09 ms，B 前两次为 13.94/13.85，即约 **−1.5%**；B 的平均 −4.1% 主要被 b-prof3 拉大。`mesh_batch_record` 的 −2.3% 小于 B 组 run 间 sd。因此**只能确认“录制耗时小幅下降（1.5–4%）且无新增调用”，不能确认幅度**。这也回答了委托中的关键问题：省略写入的收益没有被“新增的参数相等性比较”抵消——因为调用次数没有增长（+0.17% 属噪声），比较成本被 `SetComputeRoot32BitConstant`（以及 dummy SRV VA 写入）的省下部分覆盖。

## 7. 冗余绑定消除量（B 组新增计数器，诊断构建，5 s 窗口均值）

| 指标 | A 优化前 | B 优化后 | 变化 |
|---|---:|---:|---:|
| direct | 1,729.8 | 1,724.7 | −0.29% |
| indirect | 16,833.7 | 16,733.5 | −0.60% |
| flushes | 937.3 | 931.1 | −0.66% |
| global_barriers | 827.5 | 821.8 | −0.69% |
| shadow_skip / prep_skipped / scoped_barriers | 0 | 0 | — |
| **prep_root_elided** | —（A 无此计数器） | **13,845.6 / 帧** | — |
| **extra_root_elided** | —（A 无此计数器） | **24,071.5 / 帧** | — |

逐次：prep 13,618 / 13,865 / 14,054；extra 23,667 / 23,987 / 24,561（随 draw 数同向波动，三次一致）。

B 的实现（`crates/larp-gpu/src/mesh_emu.rs`）：
- `bind_prep()` 在 pipeline 与参数未变时省掉 `SetComputeRoot32BitConstants` 与 SRV 写入，返回省略个数 → `prep_root_elided`（每调用最多 2）。
- `unchanged_extra` 路径省掉 `SetComputeRoot32BitConstant(base_param, direct_base)` 与 dummy SRV VA 写入 → `extra_root_elided`。

**换算（估算，标注清楚）**：窗口内 draw 单位 = direct + indirect ≈ 18,458/帧，省略写入 37,917/帧 ≈ **2.05 次/单位**；按每单位最多 4 个可省略写入点（2 prep + 2 extra）计，真实场景冗余消除率 **≈ 51%**。

> 必须强调：**不能把合成测试的 90.6% 绑定减少当作 90.6% 的性能提升**，也不能与本场景的 ~51% 直接互换——前者是“pipeline/参数完全不变”的构造用例，后者是逐帧混合场景。即便按 51% 计，其收益形态是“少写若干 root 常量”，对应 §6 的 1.5–4% CPU 录制时间，而不是帧率。

## 8. 画面与稳定性

- 截图逐帧比对（`screenshots/a1.png`、`b1.png`、`a-prof.png`、`b-prof.png`）：同一机位画面一致，无几何缺失、无闪烁、无颜色异常；标题栏读数 a1 4413 draws/frame、b1 4513 draws/frame（流送抖动）。
- 6 次 release 采样 + 6 次诊断采样全部正常退出（`PostMessage WM_CLOSE` 优雅关闭，管线缓存落盘 17.2k 文件）。
- **1 次异常（仅诊断构建）**：首轮未插桩的诊断运行因日志被诊断输出淹没导致门控未确认（`readyAt=0`），脚本连续运行到 443 s 时出现 `DXGI_ERROR_DEVICE_REMOVED (0x887A0005)`。修正门控（把 100 列硬换行拼回逻辑行）后，6 次诊断运行全部在 241 s 内正常结束，无复现。日志留档：`logs/deployA-larp-20261215-033831-device-removed.log`。

## 9. 建议

- **保留**该优化（默认开启）：无任何回退迹象，每帧确实省掉约 3.8 万次根参数写入，CPU 录制侧 1.5–4% 的小幅下降。
- **继续完善**（下一步验证项，按优先级）：
  1. **CPU 受限场景复测**：放开帧率上限或降低 GPU 负载（更低分辨率/更高 CPU 压力场景），让 CPU 成为瓶颈，才能量出端到端收益；当前 98% GPU 利用率 + 30 fps 上限使收益不可见。
  2. **更大 draw 量的场景**：收益与 root 写入次数成正比，城市密集区/4K 下 `prep_root_elided` 应按比例放大，可验证线性度。
  3. **可观测性补强**：`mesh_emu::report()` 目前是死代码，建议上游正式注册 `on_report`，否则任何诊断构建都读不到这些计数器（本次验证不得不加一行插桩）。
  4. 把 `prep_root_elided` / `extra_root_elided` 与“总绑定次数”一起计数，才能直接给出冗余比例，免去本报告的估算。

---

## 10. 交付物

| 文件 | 说明 |
|---|---|
| [bench-tables.md](bench-tables.md) | 本报告全部表格的原始生成结果（`analyzers/ab_report.py` 输出） |
| `analyzers/ab_report.py` | 汇总分析脚本（自动判定进世界时刻、窗口；解 100 列硬换行；CSV 累计值差分） |
| `analyzers/report.json` | 全部指标的结构化结果 |
| `bench/a1..a3`, `bench/b1..b3` | 6 次正式采样的逐帧 CSV / run.txt / launch.log |
| `bench/*-prof.*.gz` | 6 次插桩短测的逐帧 CSV、`cpu.csv`、`phases.csv`（gzip）与 run.txt / launch.log |
| `logs/*-prof.log` | 6 次诊断运行的完整日志（含 `mesh_emu/frame` 计数） |
| `logs/gpu-util-all.csv` | nvidia-smi 5 s 间隔原始采样 |
| `screenshots/` | A/B 画面证据（release 与诊断各一组） |
| [build/BUILD-COMMIT.txt](build/BUILD-COMMIT.txt) | 提交、树哈希、编译参数、二进制大小与 sha256、统一条件、插桩说明 |

复现：

```powershell
# 采样（release）
D:\GTA6.CYBERLEEK\build\tmp\runbench.ps1 -Deploy D:\GTA6.CYBERLEEK\build\v070test\deployA -Name a1 -FG off -SampleSec 60 -SettleSec 120
# 插桩短测（诊断构建）
D:\GTA6.CYBERLEEK\build\tmp\runbench.ps1 -Deploy D:\GTA6.CYBERLEEK\build\v070test\deployA -Name a-prof -FG off -SampleSec 40 -SettleSec 120 -Cpu -CardTimes
# 汇总
python analyzers\ab_report.py
```

本次验证**未修改 core 业务代码**（仅诊断构建加一行计数器接线）、**未改画质**、**未发布**、**未合并 main**。
