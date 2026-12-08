#!/usr/bin/env python3
"""apply_moves.py - moves files and folders and rewrites every internal link.

Reads an approved move plan, checks it, then moves the files and updates the
relative Markdown links ([text](path), [id]: path, [[Wiki]]) in every
Markdown file so that nothing breaks. Dry run by default.

Python 3.8+, standard library only.

Plan file (JSON):
    [
      {"from": "notes/old name.md", "to": "docs/guides/setup.md"},
      {"from": "drafts", "to": "archive/drafts"}
    ]
A folder entry moves everything inside it.

Usage:
    python3 apply_moves.py plan.json [--root .] [--write] [--git]

--write applies the plan (otherwise only prints what would change).
--git uses `git mv` so that history follows the files.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import quote, unquote

LINK_MD = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
LINK_IMG = re.compile(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
LINK_REF_DEF = re.compile(r"^\s*\[([^\]]+)\]:\s*(\S+)", re.M)
LINK_WIKI = re.compile(r"\[\[([^\]|#]+)((?:#[^\]|]+)?(?:\|[^\]]+)?)\]\]")
CODE = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]*`", re.S)
SKIP = (".git/", "node_modules/", ".venv/", "venv/")


def all_files(root):
    out = []
    for d, subdirs, names in os.walk(root):
        rel_d = os.path.relpath(d, root).replace(os.sep, "/")
        rel_d = "" if rel_d == "." else rel_d
        if any((rel_d + "/").startswith(s) for s in SKIP):
            subdirs[:] = []
            continue
        for n in names:
            out.append(f"{rel_d}/{n}" if rel_d else n)
    return sorted(out)


def expand(plan, files, root):
    """Turns folder moves into file moves. Returns {old: new}."""
    mapping, problems = {}, []
    for step in sorted(plan, key=lambda st: len(st["from"].strip("/"))):  # parents first, nested entries override
        src, dst = step["from"].strip("/"), step["to"].strip("/")
        full = os.path.join(root, src)
        if os.path.isdir(full):
            inside = [f for f in files if f.startswith(src + "/")]
            if not inside:
                problems.append(f"folder {src}/ is empty")
            for f in inside:
                mapping[f] = dst + f[len(src):]
        elif os.path.isfile(full):
            mapping[src] = dst
        else:
            problems.append(f"source not found: {src}")
    targets = {}
    for old, new in mapping.items():
        if new in targets:
            problems.append(f"two files would land on {new}: {targets[new]} and {old}")
        targets[new] = old
        if new in files and new not in mapping:
            problems.append(f"destination already exists: {new}")
    return mapping, problems


def resolve(src, href):
    path, sep, anchor = href.partition("#")
    path = unquote(path.split("?")[0])
    if not path:
        return None, sep + anchor
    if path.startswith("/"):
        target = os.path.normpath(path.lstrip("/"))
    else:
        target = os.path.normpath(os.path.join(os.path.dirname(src), path))
    return target.replace(os.sep, "/"), sep + anchor


def relative(from_file, to_path):
    rel = os.path.relpath(to_path, os.path.dirname(from_file) or ".").replace(os.sep, "/")
    return quote(rel, safe="/._-~")


def rewrite(text, old_src, new_src, mapping, dir_map, basenames):
    code_spans = [m.span() for m in CODE.finditer(text)]

    def in_code(pos):
        return any(a <= pos < b for a, b in code_spans)

    changes = []

    def fix_href(href):
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//") or href.startswith("#"):
            return href
        target, anchor = resolve(old_src, href)
        if target is None:
            return href
        new_target = mapping.get(target)
        if new_target is None:
            for od, nd in sorted(dir_map.items(), key=lambda x: -len(x[0])):
                if target == od or target.startswith(od + "/"):
                    new_target = nd + target[len(od):]
                    break
        if new_target is None:
            new_target = target
        if new_target == target and old_src == new_src:
            return href
        new_href = relative(new_src, new_target)
        if href.endswith("/") and not new_href.endswith("/"):
            new_href += "/"
        return new_href + anchor

    def sub_group(rx, group):
        nonlocal text
        out, last = [], 0
        for m in rx.finditer(text):
            if in_code(m.start()):
                continue
            a, b = m.span(group)
            new = fix_href(m.group(group))
            if new != m.group(group):
                changes.append((m.group(group), new))
                out.append(text[last:a] + new)
                last = b
        out.append(text[last:])
        text = "".join(out)

    for rx in (LINK_MD, LINK_IMG):
        sub_group(rx, 2)
        code_spans = [m.span() for m in CODE.finditer(text)]
    sub_group(LINK_REF_DEF, 2)

    def wiki(m):
        if in_code(m.start()):
            return m.group(0)
        name = m.group(1).strip()
        key = os.path.splitext(name)[0].lower()
        if key in basenames:
            new = basenames[key]
            if new != key:
                changes.append((name, new))
                return f"[[{new}{m.group(2)}]]"
        return m.group(0)

    code_spans = [m.span() for m in CODE.finditer(text)]
    text = LINK_WIKI.sub(wiki, text)
    return text, changes


def main():
    ap = argparse.ArgumentParser(description="Move files and rewrite internal links")
    ap.add_argument("plan", help="JSON move plan")
    ap.add_argument("--root", default=".", help="repository root (default: .)")
    ap.add_argument("--write", action="store_true", help="apply the plan (default: dry run)")
    ap.add_argument("--git", action="store_true", help="move with git mv")
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    with open(args.plan, encoding="utf-8") as fh:
        plan = json.load(fh)
    files = all_files(root)
    mapping, problems = expand(plan, files, root)
    if problems:
        for p in problems:
            print(f"PROBLEM  {p}")
        print("\nPlan not applied. Fix the plan and run again.")
        sys.exit(1)

    # Folder moves, resolved so that a nested entry applies on top of its parent's.
    dir_map = {}
    for s_ in plan:
        src = s_["from"].strip("/")
        if os.path.isdir(os.path.join(root, src)):
            dst = s_["to"].strip("/")
            dir_map[src] = dst

    basenames = {}
    for old, new in mapping.items():
        ob, nb = os.path.splitext(os.path.basename(old))[0], os.path.splitext(os.path.basename(new))[0]
        if ob != nb:
            basenames[ob.lower()] = nb

    edits = {}
    for f in files:
        if not f.lower().endswith(".md"):
            continue
        new_f = mapping.get(f, f)
        with open(os.path.join(root, f), encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        new_text, changes = rewrite(text, f, new_f, mapping, dir_map, basenames)
        if changes:
            edits[f] = (new_f, new_text, changes)

    for old, new in sorted(mapping.items()):
        print(f"MOVE     {old} -> {new}")
    for f, (new_f, _, changes) in sorted(edits.items()):
        for a, b in changes:
            print(f"LINK     {new_f}: {a} -> {b}")
    print(f"\n{len(mapping)} file(s) to move, {sum(len(c) for _, _, c in edits.values())} link(s) to rewrite "
          f"in {len(edits)} file(s).")

    if not args.write:
        print("Dry run: nothing changed. Add --write to apply.")
        return

    for old, new in mapping.items():
        dst = os.path.join(root, new)
        os.makedirs(os.path.dirname(dst) or root, exist_ok=True)
        if args.git:
            subprocess.run(["git", "-C", root, "mv", old, new], check=True)
        else:
            shutil.move(os.path.join(root, old), dst)
    for f, (new_f, new_text, _) in edits.items():
        with open(os.path.join(root, new_f), "w", encoding="utf-8") as fh:
            fh.write(new_text)
    # Remove folders left empty by the moves.
    for old in sorted({os.path.dirname(o) for o in mapping}, key=len, reverse=True):
        d = os.path.join(root, old)
        while old and os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
            old = os.path.dirname(old)
            d = os.path.join(root, old)
    print("Applied.")


if __name__ == "__main__":
    main()
