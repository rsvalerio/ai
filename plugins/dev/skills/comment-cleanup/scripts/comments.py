#!/usr/bin/env python3
"""Count comment lines in a git repository, group source files into cleanup tasks,
and check that a diff touched comments only.

Usage:
    comments.py measure [--json] [--top N] [--depth N] [PATH ...]
    comments.py group [--min N] [--target N] [--max N] [PATH ...]
    comments.py check-diff BASE

A comment line is a line holding nothing but a comment. A code line with a trailing
comment counts as code. Lines inside heredocs, multi-line strings and non-run YAML
block scalars are content, never comments: editing them changes behaviour.

measure    reads tracked files (git ls-files) and prints the overall ratio, the worst
           files and per-directory totals; --json prints every file row instead.
group      packs source files (category "source") into groups of about --target
           comment lines along the directory tree, splitting anything over --max.
           One group is one backlog task. A single file over --max stays one group,
           flagged "oversize".
check-diff compares BASE with the working tree and exits 1 if any changed line is
           not a comment or blank. A code line whose only change is its trailing
           comment passes. Added, deleted, renamed and untracked files fail.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import PurePosixPath

BT = "\x60"
SLASH_EXT = {".rs", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
HASH_NAMES = {"Makefile", "Dockerfile", "Justfile", "justfile", "Containerfile"}
MANIFESTS = {"Cargo.toml", "pyproject.toml", "Chart.yaml", "pubspec.yaml"}
RUN_KEYS = {"run", "script", "before_script", "after_script", "command"}


def lang_of(path: str) -> str | None:
    p = PurePosixPath(path)
    s = p.suffix
    if s == ".rs":
        return "rust"
    if s in SLASH_EXT:
        return "js"
    if s in {".hcl", ".tf", ".tfvars"}:
        return "hcl"
    if s in {".yaml", ".yml"}:
        return "yaml"
    if s in {".sh", ".bash", ".zsh"}:
        return "shell"
    if s == ".py":
        return "python"
    if s == ".toml":
        return "toml"
    if s == ".mk" or p.name in HASH_NAMES or p.name.startswith("Dockerfile."):
        return "hash"
    return None


def category_of(path: str, lang: str) -> str:
    p = PurePosixPath(path)
    if lang in ("rust", "js"):
        return "source"
    if p.name in MANIFESTS:
        return "manifest"
    if path.startswith((".github/workflows/", ".gitlab-ci", ".circleci/")):
        return "workflow"
    if lang in ("shell", "python", "hash"):
        return "script"
    return "config"


HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
YAML_BLOCK = re.compile(r"^(\s*)(?:-\s+)?([\w.-]+):\s*[|>][-+0-9]*\s*(?:#.*)?$")


def classify(lines: list[str], lang: str) -> list[str]:
    """One kind per line: blank, code, content, or comment[:doc_inner|doc_outer]."""
    if lang in ("rust", "js", "hcl"):
        return _classify_slash(lines, lang)
    return _classify_hash(lines, lang)


def _classify_hash(lines: list[str], lang: str) -> list[str]:
    out: list[str] = []
    heredoc: str | None = None
    triple: str | None = None
    block_indent: int | None = None
    block_is_shell = False
    for i, raw in enumerate(lines):
        s = raw.strip()
        if heredoc is not None:
            out.append("content")
            if s == heredoc:
                heredoc = None
            continue
        if triple is not None:
            out.append("content")
            if raw.count(triple) % 2 == 1:
                triple = None
            continue
        if block_indent is not None:
            indent = len(raw) - len(raw.lstrip())
            if not s or indent > block_indent:
                if not s:
                    out.append("blank")
                elif block_is_shell and s.startswith("#"):
                    out.append("comment")
                else:
                    out.append("content")
                continue
            block_indent = None
        if not s:
            out.append("blank")
            continue
        if i == 0 and s.startswith("#!"):
            out.append("code")
            continue
        if s.startswith("#"):
            out.append("comment")
            continue
        out.append("code")
        code = split_trailing(raw, lang)
        if lang in ("shell", "hash", "yaml"):
            m = HEREDOC.search(code)
            if m:
                heredoc = m.group(2)
        if lang in ("python", "toml"):
            for q in ('"""', "'''"):
                if code.count(q) % 2 == 1:
                    triple = q
                    break
        if lang == "yaml":
            m = YAML_BLOCK.match(raw)
            if m:
                block_indent = len(m.group(1))
                block_is_shell = m.group(2) in RUN_KEYS
    return out


def _classify_slash(lines: list[str], lang: str) -> list[str]:
    out: list[str] = []
    depth = 0
    block_kind = "comment"
    in_str: str | None = None
    for raw in lines:
        s = raw.strip()
        if in_str is not None:
            out.append("content")
            end = raw.find(in_str)
            while end != -1 and in_str in ('"', BT) and _escaped(raw, end):
                end = raw.find(in_str, end + 1)
            if end != -1:
                in_str, depth = _scan_code(raw[end + len(in_str):], lang)
            continue
        if depth > 0:
            out.append(block_kind if s else "blank")
            depth = _block_depth(raw, depth, lang)
            continue
        if not s:
            out.append("blank")
            continue
        if lang == "hcl" and s.startswith("#"):
            out.append("comment")
            continue
        if s.startswith("//"):
            if lang == "rust" and s.startswith("//!"):
                out.append("comment:doc_inner")
            elif lang == "rust" and s.startswith("///") and not s.startswith("////"):
                out.append("comment:doc_outer")
            else:
                out.append("comment")
            continue
        if s.startswith("/*"):
            block_kind = "comment"
            if lang == "rust" and s.startswith("/*!"):
                block_kind = "comment:doc_inner"
            elif lang == "rust" and s.startswith("/**") and not s.startswith("/**/"):
                block_kind = "comment:doc_outer"
            out.append(block_kind)
            depth = _block_depth(raw, 0, lang)
            continue
        out.append("code")
        in_str, depth = _scan_code(raw, lang)
        block_kind = "comment"
    return out


def _escaped(line: str, idx: int) -> bool:
    n = 0
    while idx - 1 - n >= 0 and line[idx - 1 - n] == "\\":
        n += 1
    return n % 2 == 1


def _block_depth(line: str, depth: int, lang: str) -> int:
    i = 0
    while i < len(line) - 1:
        two = line[i:i + 2]
        if two == "/*" and (lang == "rust" or depth == 0):
            depth += 1
            i += 2
        elif two == "*/" and depth > 0:
            depth -= 1
            i += 2
        else:
            i += 1
    return depth


RAW_STR = re.compile(r'b?r(#*)"')
CHAR_LIT = re.compile(r"'(\\.[^']*|[^'\\])'")


def _scan_code(line: str, lang: str) -> tuple[str | None, int]:
    """Scan code; return the closer of a string left open and the block-comment depth."""
    i = 0
    while i < len(line):
        c = line[i]
        if line.startswith("//", i):
            return None, 0
        if lang == "hcl" and c == "#":
            return None, 0
        if line.startswith("/*", i):
            end = line.find("*/", i + 2)
            if end == -1 or lang == "rust":
                d = _block_depth(line[i:], 0, lang)
                if d > 0:
                    return None, d
            i = end + 2 if end != -1 else len(line)
            continue
        if lang == "rust":
            m = RAW_STR.match(line, i)
            if m and (i == 0 or not (line[i - 1].isalnum() or line[i - 1] == "_")):
                closer = '"' + m.group(1)
                end = line.find(closer, m.end())
                if end == -1:
                    return closer, 0
                i = end + len(closer)
                continue
            if c == "'":
                m2 = CHAR_LIT.match(line, i)
                i += len(m2.group(0)) if m2 else 1
                continue
        if c == '"' or (lang == "js" and c in ("'", BT)):
            j = i + 1
            while j < len(line) and not (line[j] == c and not _escaped(line, j)):
                j += 1
            if j >= len(line):
                return (c, 0) if lang == "rust" or c == BT else (None, 0)
            i = j + 1
            continue
        i += 1
    return None, 0


def split_trailing(line: str, lang: str) -> str:
    """The code part of a line, trailing comment removed (quote-aware, best effort)."""
    slash = lang in ("rust", "js", "hcl")
    q: str | None = None
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            if c == "\\" and lang != "toml":
                i += 2
                continue
            if c == q:
                q = None
        elif c == '"' or (c == "'" and lang != "rust"):
            q = c
        elif slash and line.startswith("//", i):
            return line[:i].rstrip()
        elif (not slash or lang == "hcl") and c == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
        i += 1
    return line.rstrip()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, errors="replace").stdout


def tracked(paths: list[str]) -> list[str]:
    out = git("ls-files", "-z", "--", *paths)
    return [p for p in out.split("\0") if p and lang_of(p)]


def read_lines(path: str) -> list[str] | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().splitlines()
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        return None


def file_row(path: str) -> dict | None:
    lang = lang_of(path)
    lines = read_lines(path)
    if lang is None or lines is None:
        return None
    kinds = classify(lines, lang)
    row = {"path": path, "lang": lang, "category": category_of(path, lang), "total": len(lines),
           "comment": sum(k.startswith("comment") for k in kinds)}
    if lang == "rust":
        row["doc_outer"] = kinds.count("comment:doc_outer")
        row["doc_inner"] = kinds.count("comment:doc_inner")
        row["plain"] = row["comment"] - row["doc_outer"] - row["doc_inner"]
    return row


def pct(c: int, t: int) -> str:
    return f"{100 * c / t:.1f}%" if t else "-"


def cmd_measure(a: argparse.Namespace) -> int:
    rows = [r for p in tracked(a.paths) if (r := file_row(p))]
    if a.json:
        json.dump({"files": rows}, sys.stdout, indent=1)
        print()
        return 0
    tot = sum(r["total"] for r in rows)
    com = sum(r["comment"] for r in rows)
    print(f"overall: {com} comment / {tot} lines = {pct(com, tot)} over {len(rows)} files\n")
    for title, key in (("by language", "lang"), ("by category", "category")):
        acc: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for r in rows:
            acc[r[key]][0] += r["comment"]
            acc[r[key]][1] += r["total"]
        print(f"{title}:")
        for k, (c, t) in sorted(acc.items(), key=lambda kv: -kv[1][0]):
            print(f"  {c:>8} / {t:>8}  {pct(c, t):>6}  {k}")
    rs = [r for r in rows if r["lang"] == "rust"]
    if rs:
        print(f"  rust split: // {sum(r['plain'] for r in rs)}   /// {sum(r['doc_outer'] for r in rs)}"
              f"   //! {sum(r['doc_inner'] for r in rs)}")
    print(f"\nworst {a.top} files (by comment lines):")
    for r in sorted(rows, key=lambda r: (-r["comment"], r["path"]))[: a.top]:
        print(f"  {r['comment']:>8} / {r['total']:>8}  {pct(r['comment'], r['total']):>6}  {r['path']}")
    dirs: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        d = "/".join(PurePosixPath(r["path"]).parent.parts[: a.depth]) or "."
        dirs[d][0] += r["comment"]
        dirs[d][1] += r["total"]
    print(f"\nby directory (depth {a.depth}):")
    for d, (c, t) in sorted(dirs.items(), key=lambda kv: -kv[1][0]):
        print(f"  {c:>8} / {t:>8}  {pct(c, t):>6}  {d}")
    return 0


def cmd_group(a: argparse.Namespace) -> int:
    rows = [r for p in tracked(a.paths) if (r := file_row(p)) and r["category"] == "source" and r["comment"]]
    tree: dict = {}
    for r in rows:
        node = tree
        for part in PurePosixPath(r["path"]).parent.parts:
            node = node.setdefault(part + "/", {})
        node[PurePosixPath(r["path"]).name] = r

    def weight(node: dict) -> int:
        return node["comment"] if "path" in node else sum(weight(v) for v in node.values())

    def files(node: dict) -> list[dict]:
        return [node] if "path" in node else [f for v in node.values() for f in files(v)]

    groups: list[dict] = []

    def emit(name: str, fs: list[dict]) -> None:
        c = sum(f["comment"] for f in fs)
        groups.append({"group": name, "comment": c, "files": sorted(f["path"] for f in fs),
                       "oversize": c > a.max})

    def walk(prefix: str, node: dict) -> None:
        if weight(node) <= a.max:
            emit(prefix or ".", files(node))
            return
        pending: list[tuple[str, dict]] = []
        acc = 0

        def flush() -> None:
            nonlocal pending, acc
            if pending:
                names = [n.rstrip("/") for n, _ in pending]
                label = prefix + pending[0][0] if len(names) == 1 else prefix + "{" + ",".join(names) + "}"
                emit(label, [f for _, v in pending for f in files(v)])
            pending, acc = [], 0

        for name, child in sorted(node.items()):
            w = weight(child)
            if w > a.max:
                flush()
                if "path" in child:
                    emit(prefix + name, [child])
                else:
                    walk(prefix + name, child)
                continue
            if acc and acc + w > a.target:
                flush()
            pending.append((name, child))
            acc += w
        flush()

    walk("", tree)
    merged: list[dict] = []
    for g in groups:
        if merged and g["comment"] < a.min and merged[-1]["comment"] + g["comment"] <= a.max:
            m = merged[-1]
            m["group"] += " + " + g["group"]
            m["comment"] += g["comment"]
            m["files"] = sorted(m["files"] + g["files"])
        else:
            merged.append(g)
    if len(merged) > 1 and merged[0]["comment"] < a.min and merged[0]["comment"] + merged[1]["comment"] <= a.max:
        first = merged.pop(0)
        merged[0]["group"] = first["group"] + " + " + merged[0]["group"]
        merged[0]["comment"] += first["comment"]
        merged[0]["files"] = sorted(first["files"] + merged[0]["files"])
    json.dump({"groups": merged}, sys.stdout, indent=1)
    print()
    return 0


HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _benign(kind: str) -> bool:
    return kind == "blank" or kind.startswith("comment")


def cmd_check_diff(a: argparse.Namespace) -> int:
    bad: list[str] = []
    for p in git("ls-files", "--others", "--exclude-standard").splitlines():
        bad.append(f"{p}: untracked file added")
    for line in git("diff", "--name-status", "-M", a.base).splitlines():
        parts = line.split("\t")
        st, path = parts[0], parts[-1]
        if st != "M":
            bad.append(f"{path}: status {st} (only in-place edits are allowed)")
            continue
        lang = lang_of(path)
        if lang is None:
            bad.append(f"{path}: not a language this check reads; review it by hand")
            continue
        old = git("show", f"{a.base}:{path}").splitlines()
        new = read_lines(path) or []
        ok, nk = classify(old, lang), classify(new, lang)
        removed: list[int] = []
        added: list[int] = []

        def settle() -> None:
            code_old = [i for i in removed if not _benign(ok[i])]
            code_new = [i for i in added if not _benign(nk[i])]
            if [split_trailing(old[i], lang) for i in code_old] != [split_trailing(new[i], lang) for i in code_new]:
                bad.extend(f"{path}:{i + 1} (base): {old[i].strip()[:80]}" for i in code_old)
                bad.extend(f"{path}:{i + 1}: {new[i].strip()[:80]}" for i in code_new)

        o = n = 0
        for d in git("diff", "-U0", a.base, "--", path).splitlines():
            m = HUNK.match(d)
            if m:
                settle()
                removed, added = [], []
                o = int(m.group(1)) - (0 if m.group(2) == "0" else 1)
                n = int(m.group(3)) - (0 if m.group(4) == "0" else 1)
            elif d.startswith("-") and not d.startswith("---"):
                removed.append(o)
                o += 1
            elif d.startswith("+") and not d.startswith("+++"):
                added.append(n)
                n += 1
        settle()
    if bad:
        print("\n".join(bad))
        print(f"\n{len(bad)} non-comment change(s) since {a.base}", file=sys.stderr)
        return 1
    print(f"ok: every change since {a.base} is a comment or blank line")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    m.add_argument("--json", action="store_true")
    m.add_argument("--top", type=int, default=20)
    m.add_argument("--depth", type=int, default=2)
    m.add_argument("paths", nargs="*")
    g = sub.add_parser("group")
    g.add_argument("--min", type=int, default=1000)
    g.add_argument("--target", type=int, default=3000)
    g.add_argument("--max", type=int, default=4000)
    g.add_argument("paths", nargs="*")
    c = sub.add_parser("check-diff")
    c.add_argument("base")
    a = ap.parse_args()
    return {"measure": cmd_measure, "group": cmd_group, "check-diff": cmd_check_diff}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
