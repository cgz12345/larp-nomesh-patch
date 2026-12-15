"""A/B NoMesh 根参数消除 —— 汇总分析。

数据来源：
  bench/<name>.csv             逐帧 CSV（LARP_BENCH_CSV）
  bench/<name>.cpu.csv         CPU 录制分阶段（LARP_BENCH_CPU=1，累计 total_ns/total_calls）
  bench/<name>.phases.csv      GPU 卡内分阶段（LARP_CARD_TIMES=1，含 mesh emulation prepare/compute/raster）
  deploy*/logs/larp-*.log      diagnostics 构建的 mesh_emu/frame 每 5 秒计数
  bench/gpu-util-all.csv       nvidia-smi 5 秒采样

采样窗口不再直接读 run.txt 的绝对秒数（诊断构建的门控会失败、readyAt=0 时那组数字是错的），
改为用逐帧 CSV 自己判定"进入世界"（local_used_bytes > 4 GB）后 + settle .. + settle + sample。

用法：
  python ab_report.py               # 打印 markdown 表格
  python ab_report.py --json out.json
"""
import csv
import datetime as dt
import json
import pathlib
import re
import statistics
import subprocess
import sys

ROOT = pathlib.Path(r"D:\GTA6.CYBERLEEK\build\v070test")
PC = ROOT / "wt-071" / "tools" / "perf-compare.py"
BENCH = ROOT / "bench"
GPUCSV = BENCH / "gpu-util-all.csv"
GROUPS = {"A": ("deployA", ["a1", "a2", "a3"]), "B": ("deployB", ["b1", "b2", "b3"])}
PROF = {"A": ["a-prof", "a-prof2", "a-prof3"], "B": ["b-prof", "b-prof2", "b-prof3"]}
PROF_SETTLE = 120
PROF_SAMPLE = 40
MESH_PHASES = ["mesh emulation prepare", "mesh emulation compute", "mesh emulation raster"]
MESH_FIELDS = ["direct", "indirect", "flushes", "shadow_skip", "prep_skipped",
               "scoped_barriers", "global_barriers", "prep_root_elided", "extra_root_elided"]
CPU_PHASES = ["mesh_batch_record", "submission", "descriptor_sweep", "heap_upload_send",
              "plan_card_order", "copyback_record", "sendprep_plan"]
WORLD_BYTES = 4_000_000_000


def read_text_auto(p):
    raw = p.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16", errors="ignore")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("utf-16", errors="ignore")


TS_RE = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d+Z)")


def unwrap_log(p):
    """把 100 列硬换行拼回逻辑行，并返回 (逻辑行列表, 首行时间戳)。"""
    text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", read_text_auto(p))
    out, cur = [], ""
    for part in re.split(r"\r?\n", text):
        if TS_RE.match(part):
            if cur:
                out.append(cur)
            cur = part
        else:
            cur += part
    if cur:
        out.append(cur)
    t0 = None
    for line in out:
        m = TS_RE.match(line)
        if m:
            t0 = dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S.%fZ")
            break
    return out, t0


def csv_world(name):
    p = BENCH / f"{name}.csv"
    hdr = (p.open(encoding="utf-8", errors="ignore").readline()).strip().split(",")
    i = hdr.index("local_used_bytes")
    with p.open(newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.DictReader(f):
            try:
                if int(row["local_used_bytes"]) > WORLD_BYTES:
                    return float(row["elapsed_us"]) / 1e6
            except (KeyError, ValueError):
                continue
    return None


def csv_last_elapsed(name):
    p = BENCH / f"{name}.csv"
    last = None
    with p.open(encoding="utf-8", errors="ignore") as f:
        for line in f:
            last = line
    try:
        return float(last.split(",")[0]) / 1e6
    except (AttributeError, ValueError):
        return None


def window(name):
    """返回 (窗口起, 窗口止) 秒，以逐帧 CSV 的 elapsed 为基准。"""
    world = csv_world(name)
    if world is None:
        raise SystemExit(f"no world entry in {name}.csv")
    settle, sample = PROF_SETTLE, PROF_SAMPLE
    run_txt = BENCH / f"{name}.run.txt"
    if run_txt.exists():
        txt = read_text_auto(run_txt)
        m = re.search(r"sample=(\d+)\.\.(\d+)s", txt)
        r = re.search(r"readyAt=(\d+)s", txt)
        if m and r and int(r.group(1)) > 0:
            lo, hi = int(m.group(1)), int(m.group(2))
            settle, sample = lo - int(r.group(1)), hi - lo
    return world + settle, world + settle + sample


def perf(name):
    a, b = window(name)
    out = subprocess.run([sys.executable, str(PC), str(BENCH / f"{name}.csv"),
                          "--start", str(int(a)), "--end", str(int(b))],
                         capture_output=True, text=True)
    data = json.loads(out.stdout)
    return data[0] if isinstance(data, list) else data


def log_path(name, deploy):
    txt = ""
    run_txt = BENCH / f"{name}.run.txt"
    if run_txt.exists():
        txt = read_text_auto(run_txt)
    m = re.search(r"log=(larp-[\d-]+\.log)", txt)
    logs = ROOT / deploy / "logs"
    if m and (logs / m.group(1)).exists():
        return logs / m.group(1)
    csvp = BENCH / f"{name}.csv"
    if not csvp.exists():
        return None
    target = csvp.stat().st_mtime
    cand = sorted(logs.glob("larp-*.log"), key=lambda p: abs(p.stat().st_mtime - target))
    return cand[0] if cand else None


def mesh_counts(name, deploy):
    a, b = window(name)
    p = log_path(name, deploy)
    if not p:
        return None
    lines, t0 = unwrap_log(p)
    if t0 is None:
        return None
    acc = {f: [] for f in MESH_FIELDS}
    used = 0
    for line in lines:
        if "mesh_emu/frame:" not in line:
            continue
        m = TS_RE.match(line)
        if not m:
            continue
        ts = dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S.%fZ")
        t = (ts - t0).total_seconds()
        if not (a <= t <= b):
            continue
        used += 1
        for f in MESH_FIELDS:
            mm = re.search(rf"(?<![\w]){f}=([\d.]+)", line)
            if mm:
                acc[f].append(float(mm.group(1)))
    if not used:
        return None
    return {f: (statistics.mean(v) if v else None, len(v)) for f, v in acc.items()}, used, p.name


def prof_cpu(name):
    """CPU 录制：cpu.csv 是累计值，用窗口两端差分除以窗口内帧数。"""
    p = BENCH / f"{name}.cpu.csv"
    if not p.exists():
        return None
    a, b = window(name)
    lo, hi = a * 1e6, b * 1e6
    first, last = {}, {}
    with p.open(newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.DictReader(f):
            try:
                t = float(row["elapsed_us"])
            except (KeyError, ValueError):
                continue
            if not (lo <= t <= hi):
                continue
            ph = row.get("phase", "")
            vals = (float(row.get("total_ns") or 0), float(row.get("total_calls") or 0))
            first.setdefault(ph, vals)
            last[ph] = vals
    out = {}
    for ph in last:
        ns = last[ph][0] - first[ph][0]
        calls = last[ph][1] - first[ph][1]
        out[ph] = (ns, calls)
    return out or None


def prof_card(name):
    p = BENCH / f"{name}.phases.csv"
    if not p.exists():
        return None
    a, b = window(name)
    lo, hi = a * 1e6, b * 1e6
    acc = {}
    with p.open(newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.DictReader(f):
            try:
                t = float(row["elapsed_us"])
            except (KeyError, ValueError):
                continue
            if not (lo <= t <= hi):
                continue
            ph = row.get("phase", "")
            acc.setdefault(ph, []).append((float(row.get("ms_per_frame") or 0),
                                           float(row.get("longest_ms") or 0),
                                           float(row.get("stretches_per_frame") or 0)))
    out = {}
    for ph in MESH_PHASES:
        v = acc.get(ph)
        if v:
            out[ph] = {"ms_per_frame": statistics.mean(x[0] for x in v),
                       "longest_ms": max(x[1] for x in v),
                       "stretches_per_frame": statistics.mean(x[2] for x in v),
                       "samples": len(v)}
    return out or None


def gpu_window(name, a, b):
    if not GPUCSV.exists():
        return None
    csvp = BENCH / f"{name}.csv"
    if not csvp.exists():
        return None
    last = csv_last_elapsed(name)
    if last is None:
        return None
    mtime = dt.datetime.fromtimestamp(csvp.stat().st_mtime)
    hi = mtime - dt.timedelta(seconds=max(0.0, last - b))
    lo = mtime - dt.timedelta(seconds=max(0.0, last - a))
    utils, mems = [], []
    for line in GPUCSV.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 6:
            continue
        try:
            ts = dt.datetime.strptime(re.sub(r"\s+", " ", parts[0]), "%Y/%m/%d %H:%M:%S.%f")
        except ValueError:
            continue
        if not (lo <= ts <= hi):
            continue

        def num(x):
            mm = re.search(r"-?\d+(?:\.\d+)?", x)
            return float(mm.group(0)) if mm else None

        u, m = num(parts[1]), num(parts[3])
        if u is None or m is None:
            continue
        utils.append(u)
        mems.append(m)
    if not utils:
        return None
    return {"util_mean": statistics.mean(utils), "util_max": max(utils),
            "mem_mib_mean": statistics.mean(mems), "samples": len(utils)}


def collect():
    res = {"runs": {}, "prof": {}}
    def safe_window(n):
        try:
            return window(n)
        except BaseException:
            return None

    for g, (dep, names) in GROUPS.items():
        for n in names:
            if not (BENCH / f"{n}.run.txt").exists():
                continue
            w = safe_window(n)
            if not w:
                continue
            a, b = w
            mc = mesh_counts(n, dep)
            res["runs"][n] = {"group": g, "window": [a, b], "perf": perf(n),
                              "mesh": mc[0] if mc else None, "mesh_samples": mc[1] if mc else 0,
                              "gpu": gpu_window(n, a, b)}
    for g, names in PROF.items():
        for n in names:
            if not (BENCH / f"{n}.run.txt").exists():
                continue
            w = safe_window(n)
            if not w:
                continue
            a, b = w
            mc = mesh_counts(n, "deploy" + g)
            res["prof"][n] = {"group": g, "window": [a, b], "perf": perf(n),
                              "mesh": mc[0] if mc else None, "mesh_samples": mc[1] if mc else 0,
                              "log": mc[2] if mc else None,
                              "cpu": prof_cpu(n), "card": prof_card(n),
                              "gpu": gpu_window(n, a, b)}
    return res


def prof_group(res, g):
    return [v for v in res["prof"].values() if v["group"] == g]


def prof_mean(res, g, getter):
    vals = [getter(v) for v in prof_group(res, g)]
    vals = [x for x in vals if isinstance(x, (int, float))]
    return statistics.mean(vals) if vals else None


def prof_card_mean(res, g, phase):
    vals = [(v["card"][phase]["ms_per_frame"], v["card"][phase]["samples"])
            for v in prof_group(res, g) if v["card"] and phase in v["card"]]
    if not vals:
        return None
    wsum = sum(s for _, s in vals)
    return {"ms_per_frame": sum(m * s for m, s in vals) / wsum,
            "longest_ms": max(v["card"][phase]["longest_ms"]
                             for v in prof_group(res, g) if v["card"] and phase in v["card"]),
            "samples": wsum}


def prof_cpu_mean(res, g, phase):
    ns, calls = [], []
    for v in prof_group(res, g):
        cpu = v["cpu"] or {}
        frames = v["perf"].get("title_frames") or 0
        if phase in cpu and frames:
            ns.append(cpu[phase][0] / 1e6 / frames)
            calls.append(cpu[phase][1] / frames)
    if not ns:
        return None, None
    return statistics.mean(ns), statistics.mean(calls)


def prof_cpu_keys(res, g):
    keys = []
    for v in prof_group(res, g):
        for k in (v["cpu"] or {}):
            if k not in keys:
                keys.append(k)
    return keys


def prof_mesh_mean(res, g, field):
    vals = [v["mesh"][field][0] for v in prof_group(res, g) if v["mesh"] and v["mesh"][field][0] is not None]
    return statistics.mean(vals) if vals else None


def mean_of(keys, getter):
    vals = [getter(n) for n in keys]
    vals = [v for v in vals if isinstance(v, (int, float))]
    return statistics.mean(vals) if vals else None


def fmt(v, nd=2):
    return "—" if v is None else f"{v:,.{nd}f}"


def pct(am, bm):
    return "—" if not am or bm is None else f"{(bm - am) / am * 100:+.2f}%"


def main():
    res = collect()
    if "--json" in sys.argv:
        out = pathlib.Path(sys.argv[sys.argv.index("--json") + 1])
        out.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"written {out}")
        return

    runs = res["runs"]
    have_a = [n for n in ("a1", "a2", "a3") if n in runs]
    have_b = [n for n in ("b1", "b2", "b3") if n in runs]

    print("== 帧率：三次均值 ==")
    print("| 指标 | A 优化前 | B 优化后 | 变化 |")
    print("|---|---:|---:|---:|")
    rows = [("title_fps", "平均 FPS"), ("native_present_fps", "原生呈现 FPS"),
            ("true_1pct_low_fps", "1% Low FPS"), ("p50_ms", "P50 ms"), ("p95_ms", "P95 ms"),
            ("p99_ms", "P99 ms")]
    for key, label in rows:
        am = mean_of(have_a, lambda n: runs[n]["perf"].get(key))
        bm = mean_of(have_b, lambda n: runs[n]["perf"].get(key))
        print(f"| {label} | {fmt(am)} | {fmt(bm)} | {pct(am, bm)} |")

    print("\n== 显存 / GPU 占用（采样窗口） ==")
    print("| 指标 | A 优化前 | B 优化后 | 变化 |")
    print("|---|---:|---:|---:|")

    def vram(n):
        v = runs[n]["perf"].get("local_used_bytes") or {}
        return v.get("max_mib")

    def shared(n):
        v = runs[n]["perf"].get("shared_used_bytes") or {}
        return v.get("max_mib")

    for label, g in [("本地显存峰值 MiB", vram), ("共享内存峰值 MiB", shared),
                     ("GPU 利用率均值 %", lambda n: (runs[n]["gpu"] or {}).get("util_mean")),
                     ("GPU 显存 nvidia-smi 均值 MiB", lambda n: (runs[n]["gpu"] or {}).get("mem_mib_mean"))]:
        am, bm = mean_of(have_a, g), mean_of(have_b, g)
        print(f"| {label} | {fmt(am, 1)} | {fmt(bm, 1)} | {pct(am, bm)} |")

    prof = res["prof"]
    if prof:
        print("\n== 插桩短测：帧率（diagnostics 构建，三次均值） ==")
        print("| 指标 | A 优化前 | B 优化后 | 变化 |")
        print("|---|---:|---:|---:|")
        for key, label in [("title_fps", "平均 FPS"), ("p99_ms", "P99 ms"),
                            ("true_1pct_low_fps", "1% Low FPS")]:
            am = prof_mean(res, "A", lambda v, k=key: v["perf"].get(k))
            bm = prof_mean(res, "B", lambda v, k=key: v["perf"].get(k))
            print(f"| {label} | {fmt(am)} | {fmt(bm)} | {pct(am, bm)} |")
        for label, g in [("本地显存峰值 MiB",
                          lambda v: (v["perf"].get("local_used_bytes") or {}).get("max_mib")),
                         ("GPU 利用率均值 %", lambda v: (v["gpu"] or {}).get("util_mean"))]:
            am = prof_mean(res, "A", g)
            bm = prof_mean(res, "B", g)
            print(f"| {label} | {fmt(am, 1)} | {fmt(bm, 1)} | {pct(am, bm)} |")

        print("\n== 插桩短测：Mesh GPU 分阶段（LARP_CARD_TIMES） ==")
        print("| 阶段 | A ms/帧 | B ms/帧 | 变化 | A 最长 ms | B 最长 ms | A 样本 | B 样本 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|")
        for ph in MESH_PHASES:
            a = prof_card_mean(res, "A", ph)
            b = prof_card_mean(res, "B", ph)
            am = a["ms_per_frame"] if a else None
            bm = b["ms_per_frame"] if b else None
            print(f"| {ph} | {fmt(am, 3)} | {fmt(bm, 3)} | {pct(am, bm)} | "
                  f"{fmt(a['longest_ms'] if a else None, 3)} | {fmt(b['longest_ms'] if b else None, 3)} | "
                  f"{a['samples'] if a else '—'} | {b['samples'] if b else '—'} |")

        print("\n== 插桩短测：CPU 录制（LARP_BENCH_CPU，窗口差分 / 窗口帧数） ==")
        print("| 阶段 | A ms/帧 | B ms/帧 | 变化 | A 调用/帧 | B 调用/帧 | 变化 |")
        print("|---|---:|---:|---:|---:|---:|---:|")
        keys = [k for k in CPU_PHASES if k in prof_cpu_keys(res, "A") or k in prof_cpu_keys(res, "B")]
        keys += [k for k in prof_cpu_keys(res, "A") + prof_cpu_keys(res, "B") if k not in keys]
        seen = set()
        keys = [k for k in keys if not (k in seen or seen.add(k))]
        for k in keys:
            am, ac = prof_cpu_mean(res, "A", k)
            bm, bc = prof_cpu_mean(res, "B", k)
            print(f"| {k} | {fmt(am, 3)} | {fmt(bm, 3)} | {pct(am, bm)} | "
                  f"{fmt(ac, 1)} | {fmt(bc, 1)} | {pct(ac, bc)} |")

        print("\n== 插桩短测：Mesh 计数（诊断构建日志，窗口内 5 秒样本均值） ==")
        print("| 指标 | A 优化前 | B 优化后 | 变化 |")
        print("|---|---:|---:|---:|")
        for f in MESH_FIELDS:
            am = prof_mesh_mean(res, "A", f)
            bm = prof_mesh_mean(res, "B", f)
            print(f"| {f} | {fmt(am, 1)} | {fmt(bm, 1)} | {pct(am, bm)} |")

    print("\n== 单次明细 ==")
    for n, v in runs.items():
        p = v["perf"]
        print(f"- {n} [{v['window'][0]:.1f}..{v['window'][1]:.1f}s] fps={fmt(p.get('title_fps'))} "
              f"p99={fmt(p.get('p99_ms'))} 1%low={fmt(p.get('true_1pct_low_fps'))} "
              f"vram={fmt(vram(n), 1)}MiB gpu={fmt((v['gpu'] or {}).get('util_mean'), 1)}% "
              f"mesh_samples={v['mesh_samples']}")
    for n, v in prof.items():
        p = v["perf"]
        print(f"- {n} [{v['window'][0]:.1f}..{v['window'][1]:.1f}s] log={v['log']} "
              f"fps={fmt(p.get('title_fps'))} frames={p.get('title_frames')} "
              f"mesh_samples={v['mesh_samples']}")


if __name__ == "__main__":
    main()
