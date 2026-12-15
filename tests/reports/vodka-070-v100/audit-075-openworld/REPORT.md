# Vodka 0.7.5 同步候选（vodka-075-sync）—— 开放世界存档实机光照与帧率检查

GPU：Tesla V100-SXM2-16GB（16384 MiB，驱动 582.78）
场景：用户自有开放世界存档 `7952987A`（非监狱序章）/ 1280×720 windowed / FSR Quality / 帧生成关闭 / Americas
日期：2026-12-16（Asia/Shanghai）

- 被测版本：Vodka 0.7.5 同步候选，分支 `origin/vodka-075-sync`，同步提交 `d3297a3cbea6b96b1a7be90ae39cbb7a3428a27e`
  （`tools/prepare-vodka075.py --vodka vodka-base --out vodka-candidate --ledger candidate075.json`，源树 verify 通过；上游固定提交 `926b76cb0a931daeb6f8bf04cd99907f4ff2f1cf`）
- 构建：本地 `cargo build --locked --release -p larp`（工具链 1.98.1，`VODKA_BUILD_ID=d3297a3cbea6-20261216000000`，4m12s，`vodka.exe` 31,595,520 B）
- 部署：`build\v070test\deploy075`（界面/运行库取自 0.8.7 发布包布局，替换为新编译 `vodka.exe` 与 `target/shader-replace`；290 个 shader 文件与编译产物 SHA-256 逐一比对 0 差异；`VERSION.txt=0.7.5-vodka`、`BUILD-COMMIT.txt=d3297a3cbea6...`）
- 对照：`audit-087-openworld`（0.8.6 / 0.8.7 同存档）与 0.7.2 历史清单

---

## 1. 结论

1. **光照**：0.7.5 候选在用户开放世界存档上**未见异常**——截图覆盖浴室门口与厨房：窗光、室内环境光、人物受光与阴影、柜体/冰箱/镜面等均正常，无缺失光照/大面积黑块/蓝白噪点/明显过曝；与 0.8.6 / 0.8.7 同存档同机位观感一致。运行日志无渲染/光照报错（仅常规 host 绑定统计与 settings 路径 WARN）。
2. **帧率**：0.7.5 候选无退化。两次运行 35.28 fps（浴室门口，首跑冷缓存）/ 28.74 fps（厨房，热缓存），P99 39.2–42.3 ms，1% low 22.2–23.8 fps；落在 0.8.6（24.12 / 32.99）与 0.8.7（30.36 / 26.21 / 33.89）的同一区间。同样因 run 间房间/视角不同存在场景差异。
3. **VRAM**：峰值 6854 / 6818 MiB，与 0.8.6（6825–6847）和 0.8.7（6578–6838）同量级。

---

## 2. 测试协议

| 项目 | 设置 |
|---|---|
| 存档 | `C:\Users\cgz\.gemini\antigravity\brain\640620b1-8e57-4cf7-9dc4-e614bf192279\scratch\cap_gbv_world\data\7952987A`（用户开放世界存档，SARC0015 v14，12-09），每次 run 前原样恢复到 `deploy075\data\7952987A` |
| 启动/采样 | `build\tmp\runbench.ps1 -Deploy build\v070test\deploy075 -Name <run> -FG off -SampleSec 60 -SettleSec 30 -MaxWaitSec 600`：进世界（VRAM > 4 GB）+ `compiling=0 waiting=0` 后 settle 30 s，采样 60 s |
| 指标 | `tools/perf-compare.py <csv> --start <s> --end <s>`（w075a 首跑冷缓存：299–359 s；w075b 热跑：107–167 s） |
| 截图 | runbench 结束时 `focus.ps1 -WaitSec 1 -Shot <png>`；w075b 运行前最小化桌面其他窗口以获得清晰画面 |

---

## 3. 帧率结果

| 运行 | 场景/视角 | 帧均值 fps | P50 ms | P95 ms | P99 ms | 1% low fps | 采样窗口 (s) | 世界加载 (s) | ready (s) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| w075a（首跑冷缓存） | 浴室门口/走廊 | 35.28 | 26.51 | 40.14 | 42.33 | 22.20 | 299–359 | 134 | 269 |
| w075b（热缓存） | 厨房 | 28.74 | 35.05 | 37.94 | 39.16 | 23.77 | 107–167 | 77 | 77 |

- w075a：世界加载 134 s（冷缓存，首跑需编译管线到 269 s ready，管线缓存文件 9156），采样窗口 2116 帧；截图时窗口标题 `vodka 32 fps 31.2 ms/frame 4346 draws/frame`，HUD 金钱可见，交互正常。
- w075b：热缓存世界加载 77 s、立即可采样，采样窗口 1657 帧；截图时标题 `vodka 32 fps 31.6 ms/frame 5043 draws/frame`。
- 与 0.8.6 / 0.8.7 对照（同存档）：0.8.6 = 24.12（卧室）/ 32.99（浴室），0.8.7 = 30.36（门廊，冷）/ 26.21（厨房）/ 33.89（浴室）；0.7.5 与之一致，无异常掉帧。

## 4. 显存（采样窗口峰值）

| 运行 | 本地显存峰值 MiB | 共享内存峰值 MiB |
|---|---:|---:|
| w075a (0.7.5) | 6854.1 | 1628.7 |
| w075b (0.7.5) | 6817.7 | 1518.9 |

## 5. 光照检查明细

- 截图：`screenshots/w075a.png`（浴室门口，室内较暗区域与走廊光过渡正常；画面左侧部分被桌面窗口遮挡，但可见区域光照正常）、`screenshots/w075b.png`（厨房：左侧窗户日光、台面/橱柜/冰箱/挂钟与人物正面受光正常，阴影柔和，无过曝或漏光）。
- 与 `audit-087-openworld` 的 0.8.6（卧室/浴室）和 0.8.7（门廊/厨房/浴室）截图对比：整体亮度、对比、色彩观感一致，未见黑块、缺失光源、闪烁、蓝白噪声。
- 日志：`logs/larp-20261216-003535.log`（w075a，1.51 MB）、`logs/larp-20261216-004242.log`（w075b，315 KB）；仅常规 `larp_hle::settings` WARN 与 host 绑定统计，无渲染/光照错误。

## 6. 产物

- `bench/`：`w075a/w075b` 的 `.csv`（逐帧）、`.run.txt`（启动/采样记录）、`.launch.log`
- `screenshots/`：`w075a.png`、`w075b.png`
- `logs/`：0.7.5 w075a / w075b 运行日志
