import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "18918459d5c196a6a7704b281de2ac7b06334567"
TARGET = "0585b4086b34ce767e0e2e16274ddab240ceba9a"
BASE_TREE = "3ba4ecd246a0b05df22c601ef45caae20a93b5e3"
RESOLUTIONS = HERE / "vodka071_merge" / "resolutions.json"
BLOCK = re.compile(r"(?ms)^<<<<<<< [^\n]*\n(.*?)^\|\|\|\|\|\|\| [^\n]*\n(.*?)^=======\n(.*?)^>>>>>>> [^\n]*\n")

def git(root, *args, capture=False, check=True):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
                           "-C", str(root), *map(str, args)], check=check,
                          stdout=subprocess.PIPE if capture else None, encoding="utf-8", text=True)

def output(root, *args):
    return git(root, *args, capture=True).stdout

def digest(path, values):
    return hashlib.sha256(json.dumps([path, *values], ensure_ascii=False).encode("utf-8")).hexdigest()

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

def snapshot(root, target):
    names = set(output(root, "ls-files").splitlines())
    suffixes = {".rs", ".toml", ".ts", ".mjs", ".json", ".py", ".lock", ".yml", ".ps1", ".hlsl", ".hlsli", ".tsx"}
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for name in sorted(names):
            path = root / name
            if path.is_file() and path.suffix in suffixes and (name.startswith(("crates/", "apps/", "launcher/", "tools/", "scripts/")) or "/" not in name):
                z.write(path, name)

def resolve(root, report):
    choices = json.loads(RESOLUTIONS.read_text(encoding="utf-8")) if RESOLUTIONS.exists() else {}
    paths = output(root, "diff", "--name-only", "--diff-filter=U").splitlines()
    if paths:
        git(root, "checkout", "--conflict=diff3", "--", *paths, check=False)
    unresolved = []
    used = set()
    for name in paths:
        file = root / name
        stages = output(root, "ls-files", "-u", "--", name).splitlines()
        try:
            source = file.read_text(encoding="utf-8")
        except (UnicodeError, OSError):
            source = None
        blocks = list(BLOCK.finditer(source or ""))
        if not blocks:
            key = digest(name, stages)
            pick = choices.get(key)
            if pick in ("ours", "theirs"):
                git(root, "checkout", "--" + pick, "--", name)
                git(root, "add", "--", name)
                used.add(key)
            elif pick == "delete":
                git(root, "rm", "-f", "--", name)
                used.add(key)
            else:
                unresolved.append(dict(file=name, id=key, stages=stages, kind="file"))
            continue
        pieces = []
        last = 0
        missing = False
        for m in blocks:
            ours, base, theirs = m.groups()
            key = digest(name, [ours, base, theirs])
            choice = choices.get(key)
            if choice is None:
                before = source[max(0, m.start() - 450):m.start()]
                after = source[m.end():m.end() + 450]
                unresolved.append(dict(file=name, id=key, kind="hunk", ours=ours, base=base, theirs=theirs,
                                       before=before, after=after))
                missing = True
                pieces.extend([source[last:m.start()], m.group(0)])
                last = m.end()
                continue
            used.add(key)
            replacement = {"ours": ours, "base": base, "theirs": theirs}.get(choice) if isinstance(choice, str) else choice["text"]
            if replacement is None:
                raise RuntimeError(f"invalid resolution {key}")
            pieces.extend([source[last:m.start()], replacement])
            last = m.end()
        pieces.append(source[last:])
        resolved = "".join(pieces)
        file.write_text(resolved, encoding="utf-8", newline="\n")
        if not missing:
            if re.search(r"(?m)^(<<<<<<< |\|\|\|\|\|\|\| |>>>>>>> )", resolved):
                raise RuntimeError(f"remaining conflict marker in {name}")
            git(root, "add", "--", name)
    write_json(report, dict(base=BASE, target=TARGET, conflict_files=paths, unresolved=unresolved,
                            decisions_used=sorted(used)))
    print(f"V071_CONFLICT_SUMMARY files={len(paths)} unresolved={len(unresolved)} applied={len(used)}", flush=True)
    for item in unresolved:
        print("V071_CONFLICT " + json.dumps(item, ensure_ascii=True), flush=True)
    if unresolved:
        snapshot(root, report.parent / "review-source.zip")
        raise SystemExit("Explicit merge resolutions required; no candidate generated")
    if used != set(choices):
        raise RuntimeError(f"unused merge resolutions: {sorted(set(choices) - used)}")
    if output(root, "ls-files", "-u").strip():
        raise RuntimeError("unmerged index entries remain")

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vodka", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--report", type=Path, required=True)
    a = p.parse_args()
    vodka, dest, ledger, report = (v.resolve() for v in (a.vodka, a.out, a.ledger, a.report))
    if dest.exists():
        raise SystemExit("destination already exists")
    if output(vodka, "merge-base", BASE, TARGET).strip() != BASE:
        raise SystemExit("fetch pinned Vodka 0.7.1 history")
    with tempfile.TemporaryDirectory(prefix="vodka071-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        source, merge = work / "source070", work / "merge071"
        subprocess.run([sys.executable, str(HERE / "prepare-vodka070-full.py"), "--vodka", str(vodka),
                        "--out", str(source), "--ledger", str(work / "base.json")], check=True)
        git(work, "clone", "--no-checkout", "--no-hardlinks", "--quiet", str(vodka), str(merge))
        git(merge, "checkout", "--detach", BASE)
        for item in merge.iterdir():
            if item.name != ".git":
                if item.is_dir() and not item.is_symlink():
                    shutil.rmtree(item)
                else:
                    item.unlink()
        shutil.copytree(source, merge, dirs_exist_ok=True)
        git(merge, "add", "-A")
        actual = output(merge, "write-tree").strip()
        if actual != BASE_TREE:
            raise RuntimeError(f"validated NoMesh base tree mismatch: {actual}, expected {BASE_TREE}")
        git(merge, "-c", "user.name=NoMesh migration", "-c", "user.email=dev@localhost", "commit", "-qm",
            "Materialize validated NoMesh post-0.7.0 tree")
        result = git(merge, "-c", "user.name=NoMesh migration", "-c", "user.email=dev@localhost",
                     "merge", "--no-commit", "--no-ff", TARGET, check=False)
        if result.returncode not in (0, 1):
            raise RuntimeError(f"merge failed: {result.returncode}")
        resolve(merge, report)
        followup = HERE / "vodka071_merge" / "integration.patch"
        git(merge, "apply", "--check", str(followup))
        git(merge, "apply", str(followup))
        git(merge, "add", "-A")
        snapshot(merge, report.parent / "review-source.zip")
        tree = output(merge, "write-tree").strip()
        shutil.copytree(merge, dest, ignore=shutil.ignore_patterns(".git"))
        write_json(ledger, dict(vodka_commit=TARGET, previous_vodka_commit=BASE,
                                validated_nomesh_base_tree=BASE_TREE, source_tree=tree, production_ready=False))
        print(f"Vodka 0.7.1 development tree: {tree}")

if __name__ == "__main__":
    main()
