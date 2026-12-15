import json, re, subprocess, sys, statistics, pathlib

ROOT = pathlib.Path(r"D:\GTA6.CYBERLEEK\build\v070test")
WT = pathlib.Path(r"D:\GTA6.CYBERLEEK\build\v070test\wt-071")
PC = WT / "tools" / "perf-compare.py"
BENCH = ROOT / "bench"
GROUPS = {"A": ("deployA", ["a1", "a2", "a3"]), "B": ("deployB", ["b1", "b2", "b3"])}

def window(name):
    txt = (BENCH / f"{name}.run.txt").read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"sample=(\d+)\.\.(\d+)s", txt)
    if not m:
        raise SystemExit(f"no sample window in {name}.run.txt")
    return int(m.group(1)), int(m.group(2)), txt

def perf(name, a, b):
    out = subprocess.run([sys.executable, str(PC), str(BENCH / f"{name}.csv"), "--start", str(a), "--end", str(b)],
                         capture_output=True, text=True)
    if out.returncode != 0:
        out = subprocess.run([sys.executable, str(PC), str(BENCH / f"{name}.csv"), "--tail", str(b - a)],
                             capture_output=True, text=True)
    return json.loads(out.stdout)[0] if out.stdout.strip().startswith("[") else json.loads(out.stdout)

def mesh(name, deploy):
    txt = (BENCH / f"{name}.run.txt").read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"log=(larp-[\d-]+\.log)", txt)
    if not m:
        return None
    log = ROOT / deploy / "logs" / m.group(1)
    if not log.exists():
        return None
    raw = log.read_text(encoding="utf-8", errors="ignore")
    raw = re.sub(r"\x1b\[[0-9;]*m", "", raw).replace("\r", " ")
    fields = ["direct", "indirect", "flushes", "shadow_skip", "prep_skipped", "scoped_barriers",
              "global_barriers", "prep_root_elided", "extra_root_elided"]
    acc = {f: [] for f in fields}
    for line in raw.split("\n"):
        if "mesh_emu/frame:" not in line:
            continue
        for f in fields:
            mm = re.search(rf"{f}=(\d+)", line)
            if mm:
                acc[f].append(float(mm.group(1)))
    return {f: (statistics.mean(v) if v else 0.0, len(v)) for f, v in acc.items()}

res = {}
for g, (dep, names) in GROUPS.items():
    for n in names:
        a, b, _ = window(n)
        p = perf(n, a, b)
        m = mesh(n, dep)
        res[n] = {"perf": p, "mesh": m, "window": [a, b]}
if "--dump" in sys.argv:
    print(json.dumps(res, indent=2)[:6000])
    raise SystemExit

KEYS = [("avg_fps", "平均 FPS"), ("true_1pct_low_fps", "真实 1% Low"), ("p99_ms", "P99 ms"),
        ("p95_ms", "P95 ms"), ("p50_ms", "P50 ms")]

def get(p, k):
    for kk in (k, k.replace("_fps", ""), k + "_frames"):
        if kk in p and isinstance(p[kk], (int, float)):
            return float(p[kk])
    return None

print("== 帧率（三次均值） ==")
print("| 指标 | A 优化前 | B 优化后 | 变化 |")
print("|---|---:|---:|---:|")
perf_keys = sorted({k for n in res for k, v in res[n]["perf"].items() if isinstance(v, (int, float))})
for k in perf_keys:
    av = [res[n]["perf"].get(k) for n in ("a1", "a2", "a3")]
    bv = [res[n]["perf"].get(k) for n in ("b1", "b2", "b3")]
    if any(x is None for x in av + bv):
        continue
    am, bm = statistics.mean(av), statistics.mean(bv)
    pct = (bm - am) / am * 100 if am else 0
    print(f"| {k} | {am:.2f} | {bm:.2f} | {pct:+.2f}% |")

print("\n== Mesh 日志计数（每次运行内 mesh_emu/frame 行均值） ==")
print("| 指标 | A 优化前 | B 优化后 | 变化 |")
print("|---|---:|---:|---:|")
for f in ["direct", "indirect", "flushes", "shadow_skip", "prep_skipped", "scoped_barriers",
          "global_barriers", "prep_root_elided", "extra_root_elided"]:
    av = [res[n]["mesh"][f][0] for n in ("a1", "a2", "a3") if res[n]["mesh"]]
    bv = [res[n]["mesh"][f][0] for n in ("b1", "b2", "b3") if res[n]["mesh"]]
    if not av or not bv:
        continue
    am, bm = statistics.mean(av), statistics.mean(bv)
    pct = (bm - am) / am * 100 if am else float("nan")
    print(f"| {f} | {am:,.1f} | {bm:,.1f} | {pct:+.1f}% |")

print("\n== 单次明细 ==")
for n, v in res.items():
    p = v["perf"]
    print(n, v["window"], {k: p.get(k) for k in ("avg_fps", "true_1pct_low_fps", "p50_ms", "p95_ms", "p99_ms", "local_used_bytes_max")})
