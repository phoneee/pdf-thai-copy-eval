#!/usr/bin/env python3
"""Build the krilla and Typst versions in builds.json from source, at their pinned commits.

  python lib/builds.py [name ...]     build (or reuse) the named builds, default all
  python lib/builds.py --list         show each build and whether it is built

Each build is a git worktree at the pinned commit (plus an optional patch) under $EVAL_CACHE,
compiled with cargo. krilla builds compile tools/krilla/copy_eval.rs as an example; Typst builds
compile the typst CLI. A Typst build with a "krilla" entry ({repo, commit, patch}) gets that krilla
checked out next to it and linked in with a [patch] section, so both fixes go into one binary.
The binary lands in $EVAL_CACHE/bin/<name>, next to <name>.json, which
records what it was built from. A build is reused only if that record still matches.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

from paths import CACHE, ROOT, TOOLS

BUILDS = json.loads((ROOT / "builds.json").read_text(encoding="utf-8"))
BIN = CACHE / "bin"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def source_record(name):
    """What a build is made from: repo, commit, and the hashes of the patch and example it adds."""
    b = BUILDS[name]
    rec = {"repo": b["repo"], "commit": b["commit"]}
    if b.get("patch"):
        rec["patch"] = b["patch"]
        rec["patch_sha256"] = sha256(ROOT / b["patch"])
    if b.get("krilla"):
        k = b["krilla"]
        rec["krilla"] = {"repo": k["repo"], "commit": k["commit"], "patch": k["patch"],
                         "patch_sha256": sha256(ROOT / k["patch"])}
    if b["kind"] == "krilla":
        rec["example_sha256"] = sha256(TOOLS / "krilla/copy_eval.rs")
    return rec


def record(name):
    """The stored record of a finished build, or None."""
    f = BIN / f"{name}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def binary(name):
    """Path to the binary of a build, building it first if it is missing or out of date."""
    rec = record(name)
    if not rec or {k: rec.get(k) for k in source_record(name)} != source_record(name) \
            or not (BIN / name).exists() or sha256(BIN / name) != rec.get("binary_sha256"):
        build(name)
    return BIN / name


def checkout(b, wt):
    """A worktree at b["commit"] of b["repo"] in wt, with b["patch"] applied if given."""
    repo = CACHE / "src" / b["repo"].rstrip("/").split("/")[-1]
    if not repo.exists():
        _git("clone", "--filter=blob:none", "--no-checkout", b["repo"], str(repo))
    remote = "pin-" + b["repo"].rstrip("/").split("/")[-2]
    if subprocess.run(["git", "remote", "get-url", remote], cwd=repo, capture_output=True).returncode:
        _git("remote", "add", remote, b["repo"], cwd=repo)
    if subprocess.run(["git", "cat-file", "-e", b["commit"] + "^{commit}"], cwd=repo,
                      capture_output=True).returncode:
        _git("fetch", "--filter=blob:none", remote, b["commit"], cwd=repo)
    if wt.exists():
        _git("worktree", "remove", "--force", str(wt), cwd=repo)
    _git("worktree", "add", "--detach", "--force", str(wt), b["commit"], cwd=repo)
    if b.get("patch"):
        _git("apply", str(ROOT / b["patch"]), cwd=wt)


def build(name):
    b = BUILDS[name]
    wt = CACHE / "worktrees" / name
    checkout(b, wt)
    if b.get("krilla"):
        kwt = CACHE / "worktrees" / f"{name}-krilla"
        checkout(b["krilla"], kwt)
        with open(wt / "Cargo.toml", "a", encoding="utf-8") as f:
            f.write(f'\n[patch."{b["krilla"]["repo"]}"]\n'
                    f'krilla = {{ path = "{kwt}/crates/krilla" }}\n'
                    f'krilla-svg = {{ path = "{kwt}/crates/krilla-svg" }}\n')
    target = CACHE / "target" / b["kind"]
    env = {**os.environ, "CARGO_TARGET_DIR": str(target)}
    if b["kind"] == "krilla":
        shutil.copy(TOOLS / "krilla/copy_eval.rs", wt / "crates/krilla/examples/copy_eval.rs")
        subprocess.run(["cargo", "build", "--release", "-p", "krilla", "--example", "copy_eval"],
                       cwd=wt, env=env, check=True)
        out = target / "release/examples/copy_eval"
    else:
        subprocess.run(["cargo", "build", "--release", "-p", "typst-cli"], cwd=wt, env=env, check=True)
        out = target / "release/typst"
    BIN.mkdir(parents=True, exist_ok=True)
    shutil.copy(out, BIN / name)
    rec = {**source_record(name), "binary_sha256": sha256(BIN / name)}
    (BIN / f"{name}.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(f"built {name} -> {BIN / name}")


def main(args):
    if args == ["--list"]:
        for name, b in BUILDS.items():
            rec = record(name)
            ok = rec and {k: rec.get(k) for k in source_record(name)} == source_record(name)
            print(f"{name:18} {b['commit'][:9]} {'built' if ok else '-':6} {b.get('note', '')}")
        return 0
    for name in args or BUILDS:
        binary(name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
