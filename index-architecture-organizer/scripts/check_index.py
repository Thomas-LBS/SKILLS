#!/usr/bin/env python3
"""check_index.py - checks a hierarchical index architecture (progressive disclosure).

Checks that a repository or folder is organised as nested indexes (Maps of
Content) and that an AI starting from the root index can find every active
file by following links, without reading the whole repository.

Python 3.8+, standard library only.

Usage:
    python3 check_index.py [root] [--config file.json] [--strict] [--json] [--tree]

Exit code: 0 when there are no errors, 1 otherwise (with --strict, warnings
count as errors).

Archives: the index of each archive folder must exist and be reachable, but
the archived files themselves are not checked (they are obsolete by design).
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import defaultdict, deque
from urllib.parse import unquote

# ---------------------------------------------------------------------------
# Default configuration. Any key can be overridden by a JSON file
# (--config, or .index-check.json at the root when it exists).
# ---------------------------------------------------------------------------
DEFAULT_CONFIG = {
    # Accepted names for the root index, in order of preference.
    "root_index_names": ["README.md", "INDEX.md", "index.md"],
    # Accepted names for a folder index.
    "folder_index_names": ["README.md", "INDEX.md", "index.md", "_index.md", "SKILL.md"],
    # Extensions of files that must be indexed (reachable from the root index).
    "indexed_extensions": [".md"],
    # Extensions of files whose links are read (indexes and documents).
    "link_extensions": [".md"],
    # Ignored paths (glob patterns relative to the root).
    "ignore": [".git/**", ".github/**", "node_modules/**", ".venv/**", "venv/**",
               "dist/**", "build/**", ".idea/**", ".vscode/**", ".claude/**",
               "__pycache__/**", "**/__pycache__/**", "**/node_modules/**", "**/.DS_Store"],
    # In a Git repository, skip the files that .gitignore excludes.
    "use_gitignore": True,
    # Root files exempt from indexing (e.g. LICENSE.md).
    "exempt_files": ["LICENSE.md", "CHANGELOG.md", "CODE_OF_CONDUCT.md", "CONTRIBUTING.md", "SECURITY.md"],
    # AI instruction files: when they exist, the root index must mention them.
    "ai_instruction_files": ["CLAUDE.md", "AGENTS.md", ".github/copilot-instructions.md", "GEMINI.md"],
    # A folder holding indexable files must have its own index.
    "require_folder_index": True,
    # A leaf folder (no subfolder) may be indexed by its parent's index.
    "allow_parent_index_for_leaf": True,
    # A file must be listed in its folder's index, not just reachable through any link.
    "require_listing_in_own_index": True,
    # Maximum number of links to follow from the root index to reach a file.
    "max_navigation_depth": 4,
    # Maximum folder depth (0 = no limit).
    "max_folder_depth": 0,
    # Minimum number of description words for an index entry.
    "min_description_words": 3,
    # Flag an index that leads to a single resource (level possibly useless).
    "warn_single_entry_index": True,
    # Archive folders: their own index must exist and be linked; their contents are not checked.
    "archive_dirs": ["archive", "archives", "_archive", "old", "deprecated"],
    # Words that, on the same line as a link to an archive, show the link is intended.
    "archive_markers": ["archive", "archiv", "history", "historique", "old", "ancien",
                        "deprecated", "obsolete", "obsolète", "replaced", "remplacé", "previous", "précédent"],
    # The root index must contain a heading matching this pattern
    # (mandatory cross-cutting rules). Empty string to disable.
    "root_rules_heading_pattern": r"(?i)rules|conventions|naming|guidelines|governance|r[èe]gles|nomenclature|gouvernance",
    # Identifiers that must stay unique. Each entry: regex with one group,
    # scope "repo" (unique across the repository) or "file" (unique in each file).
    # Optional "file": path template where the identifier must be defined ("notes/{id}.md"),
    # and "file_regex": regex on paths with one group; a matching file must define that id.
    # Example: {"pattern": "<a id=\"(pb-[0-9-]+)\"", "scope": "repo"}
    "unique_ids": [],
    # Text that must not appear in active documents: list of {"pattern": "regex",
    # "message": "...", "exclude": [globs], "allow_line": "regex for lines where it is fine"}.
    "forbidden_patterns": [],
    # Naming convention. "auto" detects the convention already used (folder names across
    # the project; file names folder by folder) and flags the exceptions; a set of fewer
    # than two names is not judged. Or force one of "kebab-case" (recommended for new
    # projects), "PascalCase", "camelCase", "snake_case", "Title-Kebab", "Title_Snake"; or "none".
    # Date and order prefixes and version suffixes are ignored when classifying a name.
    "naming_convention": "auto",
    # Check folder names too, not only file names.
    "check_folder_names": True,
    # Conventional names kept as they are (compared without extension).
    "conventional_names": ["README", "INDEX", "CHANGELOG", "LICENSE", "CLAUDE", "AGENTS", "GEMINI",
                           "SKILL", "CONTRIBUTING", "CODE_OF_CONDUCT", "SECURITY", "_index", "index"],
    # Version numbers in names (Report-V2.0.md): "auto" allows them only outside Git
    # repositories, where history does not keep versions; or true / false.
    "allow_version_suffix": "auto",
    # Paths (globs) exempt from naming checks, for documented exceptions
    # (e.g. a version number that names a design iteration rather than a document version).
    "naming_exempt": [],
    # Extra rules: list of {"glob": "...", "pattern": "regex on the name", "message": "...",
    # "level": "warning" (default) or "error"}.
    "naming_rules": [],
    # Detect files with identical content.
    "detect_duplicate_content": True,
    # Minimum size (bytes) for content comparison (skips empty or trivial files).
    "duplicate_min_bytes": 200,
    # Check anchors (#section) of internal links.
    "check_anchors": True,
}

LINK_MD = re.compile(r"(?<!!)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
LINK_REF_DEF = re.compile(r"^\s*\[([^\]]+)\]:\s*(\S+)", re.M)
LINK_WIKI = re.compile(r"\[\[([^\]|#]+)(?:#([^\]|]+))?(?:\|([^\]]+))?\]\]")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.M)
HTML_ID = re.compile(r"""<[^>]+\s(?:id|name)=["']([^"']+)["']""")
CODE_BLOCK = re.compile(r"```.*?```|~~~.*?~~~", re.S)
INLINE_CODE = re.compile(r"`[^`\n]*`")
# Words that do not count as a description (placeholders and status values).
PLACEHOLDERS = {"TODO", "TBD", "FIXME", "XXX", "ACTIVE", "ACTIF", "DRAFT", "DEPRECATED", "ARCHIVED", "VALIDATED", "VALIDÉ"}


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, check, path, message):
        self.items.append({"level": level, "check": check, "path": path, "message": message})

    def error(self, check, path, message):
        self.add("error", check, path, message)

    def warn(self, check, path, message):
        self.add("warning", check, path, message)


def load_config(root, config_path):
    cfg = dict(DEFAULT_CONFIG)
    path = config_path or os.path.join(root, ".index-check.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
        unknown = set(user) - set(DEFAULT_CONFIG)
        if unknown:
            print(f"Unknown configuration keys ignored: {sorted(unknown)}", file=sys.stderr)
        cfg.update({k: v for k, v in user.items() if k in DEFAULT_CONFIG})
    return cfg


def glob_match(rel, patterns):
    for p in patterns:
        if fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel + "/", p):
            return True
        if p.endswith("/**") and (rel == p[:-3] or rel.startswith(p[:-2])):
            return True
    return False


def slugify(text):
    """Anchor slug, GitHub style."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[`*_~\[\]()]", "", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.U)
    return text.replace(" ", "-")


def strip_code(text):
    return INLINE_CODE.sub("", CODE_BLOCK.sub("", text))


class Repo:
    def __init__(self, root, cfg):
        self.root = os.path.abspath(root)
        self.cfg = cfg
        self.files = []      # every file (relative)
        self.dirs = set()    # every folder (relative, "" = root)
        for d, subdirs, names in os.walk(self.root):
            rel_d = os.path.relpath(d, self.root)
            rel_d = "" if rel_d == "." else rel_d.replace(os.sep, "/")
            if rel_d and glob_match(rel_d, cfg["ignore"]):
                subdirs[:] = []
                continue
            self.dirs.add(rel_d)
            for n in names:
                rel = f"{rel_d}/{n}" if rel_d else n
                if not glob_match(rel, cfg["ignore"]):
                    self.files.append(rel)
        if cfg["use_gitignore"] and os.path.isdir(os.path.join(self.root, ".git")):
            try:
                out = subprocess.run(["git", "-C", self.root, "ls-files", "-co", "--exclude-standard", "-z"],
                                     capture_output=True, check=True).stdout.decode("utf-8", "replace")
                kept = {f for f in out.split("\0") if f}
                self.files = [f for f in self.files if f in kept]
                used = {""}
                for f in self.files:
                    d = os.path.dirname(f)
                    while d not in used:
                        used.add(d)
                        d = os.path.dirname(d)
                self.dirs = {d for d in self.dirs if d in used}
            except (OSError, subprocess.CalledProcessError):
                pass  # git not available: keep the plain file list
        self.files.sort()
        self.fileset = set(self.files)
        self._text = {}
        self._anchors = {}
        names = [a.lower() for a in cfg["archive_dirs"]]
        # Top-level archive folders (an archive nested in another archive is part of it).
        cands = sorted(d for d in self.dirs if d and os.path.basename(d).lower() in names)
        self.archives = [d for d in cands if not any(d.startswith(a + "/") for a in cands if a != d)]

    def in_archive(self, rel):
        return any(rel.startswith(a + "/") for a in self.archives)

    def is_archive_index(self, rel):
        return any(rel == self.folder_index(a) for a in self.archives)

    def archived(self, rel):
        """Archived content: inside an archive folder, except the archive's own index."""
        return self.in_archive(rel) and not self.is_archive_index(rel)

    def text(self, rel):
        if rel not in self._text:
            try:
                with open(os.path.join(self.root, rel), encoding="utf-8") as fh:
                    self._text[rel] = fh.read()
            except (UnicodeDecodeError, OSError):
                self._text[rel] = ""
        return self._text[rel]

    def ext(self, rel):
        return os.path.splitext(rel)[1].lower()

    def is_indexed_type(self, rel):
        return self.ext(rel) in self.cfg["indexed_extensions"]

    def is_link_source(self, rel):
        return self.ext(rel) in self.cfg["link_extensions"]

    def folder_index(self, d):
        for n in self.cfg["folder_index_names"]:
            cand = f"{d}/{n}" if d else n
            if cand in self.fileset:
                return cand
        return None

    def root_index(self):
        for n in self.cfg["root_index_names"]:
            if n in self.fileset:
                return n
        return None

    def is_index(self, rel):
        return os.path.basename(rel) in self.cfg["folder_index_names"] or rel == self.root_index()

    def anchors(self, rel):
        if rel not in self._anchors:
            t = strip_code(self.text(rel))
            ids = set(HTML_ID.findall(t))
            seen = defaultdict(int)
            for _, title in HEADING.findall(t):
                s = slugify(title)
                ids.add(s if seen[s] == 0 else f"{s}-{seen[s]}")
                seen[s] += 1
            self._anchors[rel] = ids
        return self._anchors[rel]

    def links(self, rel):
        """Internal links of a file: list of (kind, target, anchor, label, full_line, exists)."""
        out = []
        t = strip_code(self.text(rel))
        lines = t.splitlines()

        def line_of(pos):
            return lines[t.count("\n", 0, pos)] if lines else ""

        for m in LINK_MD.finditer(t):
            out.append(self._resolve(rel, m.group(2), m.group(1), line_of(m.start())))
        for m in LINK_REF_DEF.finditer(t):
            out.append(self._resolve(rel, m.group(2), m.group(1), line_of(m.start())))
        for m in LINK_WIKI.finditer(t):
            target = m.group(1).strip()
            if not os.path.splitext(target)[1]:
                target += ".md"
            hit = self._find_wiki(target)
            anchor = slugify(m.group(2)) if m.group(2) else ""
            out.append(("wiki", hit or target, anchor, m.group(3) or m.group(1), line_of(m.start()), bool(hit)))
        return [o for o in out if o is not None]

    def _find_wiki(self, target):
        base = os.path.basename(target).lower()
        for f in self.files:
            if f.lower() == target.lower() or os.path.basename(f).lower() == base:
                return f
        return None

    def _resolve(self, src, href, label, line):
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//"):
            return None  # external link (http:, mailto:...)
        path, _, anchor = href.partition("#")
        path = unquote(path.split("?")[0])
        if not path:
            target = src
        elif path.startswith("/"):
            target = os.path.normpath(path.lstrip("/"))
        else:
            target = os.path.normpath(os.path.join(os.path.dirname(src), path))
        target = target.replace(os.sep, "/")
        if target == ".":
            target = ""
        exists = target in self.fileset or target in self.dirs
        return ("md", target, unquote(anchor), label, line, exists)


def check(root, cfg):
    repo = Repo(root, cfg)
    rep = Report()
    indexed = [f for f in repo.files if repo.is_indexed_type(f)]
    active = [f for f in indexed if not repo.archived(f)]

    # 1. Root index ---------------------------------------------------------
    root_idx = repo.root_index()
    if not root_idx:
        rep.error("root-index", "", f"no root index ({', '.join(cfg['root_index_names'])})")
        return rep, repo, {}
    pat = cfg["root_rules_heading_pattern"]
    if pat and not any(re.search(pat, h) for _, h in HEADING.findall(strip_code(repo.text(root_idx)))):
        rep.warn("cross-cutting-rules", root_idx,
                 "no section heading for mandatory cross-cutting rules (rules, conventions, naming...)")
    for ai in cfg["ai_instruction_files"]:
        if ai in repo.fileset:
            targets = {l[1] for l in repo.links(root_idx)}
            if ai not in targets and ai not in repo.text(root_idx):
                rep.warn("ai-instructions", root_idx, f"the root index does not mention {ai}")

    # 2. Links and anchors (archived files are not checked) -----------------
    resolved_links = {}
    for f in repo.files:
        if not repo.is_link_source(f):
            continue
        ls = repo.links(f)
        resolved_links[f] = ls
        if repo.archived(f):
            continue
        for kind, target, anchor, label, line, exists in ls:
            if not exists:
                rep.error("broken-link", f, f"link to {target or '/'} not found")
                continue
            if target in repo.dirs and target not in repo.fileset:
                if not repo.folder_index(target):
                    rep.error("folder-link", f, f"link to folder {target}/ which has no index")
                continue
            if cfg["check_anchors"] and anchor and repo.is_link_source(target):
                if anchor not in repo.anchors(target) and anchor.lower() not in repo.anchors(target):
                    rep.error("broken-anchor", f, f"anchor #{anchor} not found in {target}")

    def link_target_file(target):
        """A link to a folder counts as a link to its index."""
        if target in repo.dirs and target not in repo.fileset:
            return repo.folder_index(target)
        return target

    # 3. Reachability from the root index (breadth-first) -------------------
    depth = {root_idx: 0}
    parent = {root_idx: None}
    queue = deque([root_idx])
    while queue:
        cur = queue.popleft()
        if not repo.is_link_source(cur) or repo.archived(cur):
            continue  # navigation does not continue inside archived content
        for kind, target, anchor, label, line, exists in resolved_links.get(cur, []):
            t = link_target_file(target) if exists else None
            if t and t in repo.fileset and t not in depth:
                depth[t] = depth[cur] + 1
                parent[t] = cur
                queue.append(t)
    for ai in cfg["ai_instruction_files"]:  # AI instruction files are entry points
        if ai in repo.fileset and ai not in depth:
            depth[ai] = 1
            parent[ai] = root_idx

    # Paths written as `code` instead of links: a frequent cause of orphans.
    code_mentions = defaultdict(set)
    for src in depth:
        if not repo.is_link_source(src) or repo.archived(src):
            continue
        for m in re.finditer(r"`([^`\n]+)`", repo.text(src)):
            ref = m.group(1).strip()
            for cand in {os.path.normpath(os.path.join(os.path.dirname(src), ref)).replace(os.sep, "/"),
                         os.path.normpath(ref.lstrip("./")).replace(os.sep, "/")}:
                cand = cand.rstrip("/")
                if cand in repo.fileset or cand in repo.dirs:
                    code_mentions[cand].add(src)

    def hint(f):
        srcs = set(code_mentions.get(f, set()))
        if repo.is_index(f):  # a folder named as code points to its index
            srcs |= code_mentions.get(os.path.dirname(f), set())
        if not srcs:
            return ""
        best = min(srcs, key=lambda x: (not repo.is_index(x), depth.get(x, 99), x))
        return f" (named as `code` in {best}: turn it into a link)"

    for f in active:
        if os.path.basename(f) in cfg["exempt_files"] and "/" not in f:
            continue
        if f not in depth:
            rep.error("orphan", f, "not reachable from the root index by following indexes" + hint(f))
        elif cfg["max_navigation_depth"] and depth[f] > cfg["max_navigation_depth"]:
            chain, c = [], f
            while c:
                chain.append(c)
                c = parent[c]
            rep.warn("depth", f, f"{depth[f]} links from the root index "
                     f"(max {cfg['max_navigation_depth']}): {' > '.join(reversed(chain))}")

    # 4. One index per folder, every file listed in its own index -----------
    def has_subdirs(d):
        return any(x != d and os.path.dirname(x) == d for x in repo.dirs if x)

    def covering_index(d):
        own = repo.folder_index(d)
        if own:
            return own
        if cfg["allow_parent_index_for_leaf"] and d and not has_subdirs(d):
            return repo.folder_index(os.path.dirname(d))
        return None

    for a in repo.archives:
        if any(f.startswith(a + "/") for f in repo.files) and not repo.folder_index(a):
            rep.error("archive-index", a + "/", "archive folder without its own index")

    for d in sorted(repo.dirs):
        if d in repo.archives or repo.in_archive(d + "/x"):
            continue
        files_here = [f for f in active if os.path.dirname(f) == d]
        if not files_here or (d == "" and root_idx):
            continue
        if cfg["require_folder_index"] and not covering_index(d):
            rep.error("folder-index", d + "/", "folder without an index (neither its own nor its parent's for a leaf)")

    def index_targets(idx):
        return {link_target_file(l[1]) for l in resolved_links.get(idx, []) if l[5]}

    if cfg["require_listing_in_own_index"]:
        for f in active:
            d = os.path.dirname(f)
            if f == root_idx or (os.path.basename(f) in cfg["exempt_files"] and "/" not in f):
                continue
            if f in cfg["ai_instruction_files"]:
                continue
            if repo.is_index(f) and d:
                parent_idx = covering_index(os.path.dirname(d)) or root_idx
                if f not in index_targets(parent_idx) and d not in {l[1] for l in resolved_links.get(parent_idx, [])}:
                    rep.error("unlinked-index", f, f"index missing from its parent index {parent_idx}" + hint(f))
                continue
            idx = covering_index(d) or (root_idx if d == "" else None)
            if idx and idx != f and f not in index_targets(idx):
                rep.error("not-listed", f, f"missing from its index {idx}")

    # 5. Descriptions in indexes (archive indexes excluded) ------------------
    minw = cfg["min_description_words"]
    for idx in [f for f in active if repo.is_index(f) and repo.is_link_source(f) and not repo.is_archive_index(f)]:
        entries = [l for l in resolved_links.get(idx, []) if l[5] and l[1] != idx]
        described, seen_targets = set(), []
        for kind, target, anchor, label, line, exists in entries:
            if target not in seen_targets:
                seen_targets.append(target)
            rest = line
            for m in list(LINK_MD.finditer(line)) + list(LINK_WIKI.finditer(line)):
                rest = rest.replace(m.group(0), " ")
            words = [w for w in re.findall(r"[\wÀ-ÿ'’-]{2,}", rest) if w.upper() not in PLACEHOLDERS]
            lbl = label.strip()
            label_is_name = (not lbl or slugify(lbl) in slugify(os.path.basename(target))
                             or slugify(os.path.splitext(os.path.basename(target))[0]) in slugify(lbl))
            if len(words) >= minw or (not label_is_name and len(re.findall(r"\w+", lbl)) >= minw):
                described.add(target)
        base = os.path.dirname(idx)
        for target in seen_targets:
            in_scope = not base or target == base or target.startswith(base + "/")
            if in_scope and target not in described:
                rep.warn("description", idx, f"entry for {target} lacks a description good enough to choose without opening it")
        if cfg["warn_single_entry_index"] and idx != root_idx:
            # Useful resources: everything the index offers, except links back to parent indexes.
            ancestors, d = set(), os.path.dirname(os.path.dirname(idx))
            while True:
                ancestors.add(repo.folder_index(d) or "")
                if not d:
                    break
                d = os.path.dirname(d)
            ancestors.add(root_idx)
            useful = {link_target_file(e[1]) for e in entries} - ancestors - {idx, None}
            if len(useful) == 1:
                rep.warn("useless-level", idx, "index that leads to a single resource: level possibly useless")

    # 6. Useless levels: pass-through folders and folder depth --------------
    for d in sorted(repo.dirs):
        if not d or repo.in_archive(d + "/x") and d not in repo.archives:
            continue
        own_files = [f for f in repo.files if os.path.dirname(f) == d]
        subs = [x for x in repo.dirs if x and os.path.dirname(x) == d]
        if not own_files and len(subs) == 1:
            rep.warn("useless-level", d + "/", f"contains only one subfolder ({subs[0]}/): level possibly useless")
        if cfg["max_folder_depth"] and d.count("/") + 1 > cfg["max_folder_depth"]:
            rep.warn("folder-depth", d + "/", f"depth {d.count('/') + 1} > {cfg['max_folder_depth']}")

    # 7. Links from active documents to archived content ---------------------
    for src, ls in resolved_links.items():
        if repo.in_archive(src):
            continue
        for kind, target, anchor, label, line, exists in ls:
            if exists and repo.archived(target) and target not in repo.dirs:
                if not any(m in line.lower() for m in cfg["archive_markers"]):
                    rep.warn("archive-as-current", src, f"link to archived content ({target}) presented as current")

    # 8. Duplicates ---------------------------------------------------------
    if cfg["detect_duplicate_content"]:
        by_hash = defaultdict(list)
        for f in indexed:
            data = repo.text(f).strip()
            if len(data.encode("utf-8")) >= cfg["duplicate_min_bytes"]:
                by_hash[hashlib.sha256(re.sub(r"\s+", " ", data).encode()).hexdigest()].append(f)
        for fs in by_hash.values():
            if len(fs) > 1 and any(not repo.archived(f) for f in fs):
                rep.warn("duplicate", fs[0], f"identical content: {', '.join(fs)}")
    names = defaultdict(list)
    for f in active:
        if not repo.is_index(f) and f not in cfg["ai_instruction_files"]:
            key = unicodedata.normalize("NFKD", os.path.basename(f)).encode("ascii", "ignore").decode().lower()
            names[key].append(f)
    for k, fs in names.items():
        if len(fs) > 1:
            rep.warn("duplicate-name", fs[0], f"same file name in several places: {', '.join(fs)}")

    for rule in cfg["unique_ids"]:
        rx = re.compile(rule["pattern"])
        where = defaultdict(list)
        for f in repo.files:
            if not repo.is_link_source(f) or repo.archived(f):
                continue
            for m in rx.finditer(repo.text(f)):
                where[m.group(1)].append(f)
        if rule.get("file"):
            for ident, fs in where.items():
                expected = rule["file"].format(id=ident)
                if expected not in fs:
                    rep.error("id-location", fs[0], f"{ident} must be defined in {expected}")
        if rule.get("file_regex"):
            frx = re.compile(rule["file_regex"])
            for f in repo.files:
                m = frx.match(f)
                if m and not repo.archived(f) and f not in where.get(m.group(1), []):
                    rep.error("id-location", f, f"{m.group(1)} is not defined in its own file")
        for ident, fs in where.items():
            if rule.get("scope", "repo") == "repo" and len(fs) > 1:
                rep.error("duplicate-id", fs[0], f"{ident} defined {len(fs)} times: {', '.join(sorted(set(fs)))}")
            elif rule.get("scope") == "file" and len(fs) != len(set(fs)):
                for f in set(fs):
                    if fs.count(f) > 1:
                        rep.error("duplicate-id", f, f"{ident} defined {fs.count(f)} times in the file")

    for rule in cfg["forbidden_patterns"]:
        rx, allow = re.compile(rule["pattern"]), re.compile(rule["allow_line"]) if rule.get("allow_line") else None
        for f in repo.files:
            if not repo.is_link_source(f) or repo.archived(f) or glob_match(f, rule.get("exclude", [])):
                continue
            t = repo.text(f)
            for m in rx.finditer(t):
                line_no = t.count("\n", 0, m.start()) + 1
                if allow and allow.search(t.splitlines()[line_no - 1]):
                    continue
                rep.error("forbidden", f"{f}:{line_no}", rule.get("message", f"forbidden text {m.group(0)}") + f": {m.group(0)}")

    # 9. Names --------------------------------------------------------------
    check_names(repo, cfg, rep, active)

    return rep, repo, depth


# ---------------------------------------------------------------------------
# Naming conventions
# ---------------------------------------------------------------------------
CONVENTIONS = {  # what a name may look like under each convention (tie-break order)
    "kebab-case": re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$"),
    "PascalCase": re.compile(r"^[A-Z][a-zA-Z0-9]*$"),
    "Title-Kebab": re.compile(r"^[A-Z0-9][a-zA-Z0-9]*(-[a-zA-Z0-9]+)*$"),  # small words may stay lowercase
    "camelCase": re.compile(r"^[a-z][a-zA-Z0-9]*$"),
    "snake_case": re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$"),
    "Title_Snake": re.compile(r"^[A-Z0-9][a-zA-Z0-9]*(_[a-zA-Z0-9]+)*$"),
}
EVIDENCE = {  # names that point to one convention only (used for detection)
    "kebab-case": re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$"),
    "PascalCase": re.compile(r"^[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)*[a-z0-9]*$|^[A-Z][a-zA-Z0-9]*[a-z][a-zA-Z0-9]*$"),
    "Title-Kebab": re.compile(r"^[A-Z0-9][a-zA-Z0-9]*(-[A-Z0-9][a-zA-Z0-9]*)+$"),
    "camelCase": re.compile(r"^[a-z][a-z0-9]*[A-Z][a-zA-Z0-9]*$"),
    "snake_case": re.compile(r"^[a-z0-9]+(_[a-z0-9]+)+$"),
    "Title_Snake": re.compile(r"^[A-Z0-9][a-zA-Z0-9]*(_[A-Z0-9][a-zA-Z0-9]*)+$"),
}
DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2}(?:[-_]\d{2,6})?(?:[-_]|$)")
ORDER_PREFIX = re.compile(r"^\d{1,3}[-_]")
VERSION_SUFFIX = re.compile(r"[-_ ]?[vV]\d+(?:[._]\d+)*$")
VERSION_INNER = re.compile(r"[-_][vV]\d+(?:\.\d+)*(?=[-_])")
DATE_SUFFIX = re.compile(r"[-_]\d{4}-\d{2}-\d{2}(?:[-_]\d{2,6})?$")


def name_stem(name, is_dir=False):
    """Name without extension, date or order prefix and version suffix; and whether it had a version."""
    stem = name if is_dir else (name.rsplit(".", 1)[0] if "." in name[1:] else name)
    stem = DATE_SUFFIX.sub("", stem)
    has_version = (bool(VERSION_SUFFIX.search(stem)) and not re.fullmatch(r"[vV]\d+(?:[._]\d+)*", stem)) \
        or bool(VERSION_INNER.search(stem))
    stem = VERSION_INNER.sub("", stem)
    if VERSION_SUFFIX.search(stem) and not re.fullmatch(r"[vV]\d+(?:[._]\d+)*", stem):
        stem = VERSION_SUFFIX.sub("", stem)
    stem = DATE_PREFIX.sub("", stem)
    stem = ORDER_PREFIX.sub("", stem)
    return stem, has_version


def majority(stems):
    """Convention used by most of these names, or None when there are fewer than two clues."""
    counts = defaultdict(int)
    for stem in stems:
        for c, rx in EVIDENCE.items():
            if rx.match(stem):
                counts[c] += 1
                break
    if sum(counts.values()) < 2:
        return None
    top = max(counts.values())
    return next(c for c in CONVENTIONS if counts.get(c) == top)


def check_names(repo, cfg, rep, active):
    conventional = {n.lower() for n in cfg["conventional_names"]}
    conventional |= {os.path.splitext(os.path.basename(n))[0].lower() for n in cfg["exempt_files"] + cfg["ai_instruction_files"]}
    allow_version = cfg["allow_version_suffix"]
    if allow_version == "auto":
        allow_version = not os.path.isdir(os.path.join(repo.root, ".git"))

    items = [(f, os.path.basename(f), os.path.dirname(f), False) for f in active]
    if cfg["check_folder_names"]:
        items += [(d + "/", os.path.basename(d), os.path.dirname(d), True) for d in sorted(repo.dirs)
                  if d and not repo.in_archive(d + "/x") and d not in repo.archives
                  and not any(p.startswith(".") for p in d.split("/"))]

    files_by_dir, folders, parsed = defaultdict(list), [], []
    for path, name, parent, is_dir in items:
        if name.startswith(".") or glob_match(path.rstrip("/"), cfg["naming_exempt"]):
            continue
        if re.search(r"\s", name) or any(ord(ch) > 127 for ch in name):
            rep.warn("naming", path, "spaces or non-ASCII characters (accents...) in the name")
            continue
        stem, has_version = name_stem(name, is_dir)
        if has_version and not allow_version:
            rep.warn("version-in-name", path, "version number in the name: in a Git repository, keep versions "
                     "in history, tags and the index status column")
        if not stem or stem.lower() in conventional:
            continue
        (folders if is_dir else files_by_dir[parent]).append(stem)
        parsed.append((path, stem, parent, is_dir))

    conv = cfg["naming_convention"]
    repo.naming = {}
    if conv != "none":
        if conv == "auto":
            folder_conv = majority(folders)
            file_conv = {d: majority(stems) for d, stems in files_by_dir.items()}
        else:
            if conv not in CONVENTIONS:
                print(f"Unknown naming_convention {conv!r}; using kebab-case", file=sys.stderr)
                conv = "kebab-case"
            folder_conv, file_conv = conv, defaultdict(lambda: conv)
        repo.naming = {"folders": folder_conv,
                       "files": {(d or ".") + "/": c for d, c in sorted(file_conv.items()) if c}}
        for path, stem, parent, is_dir in parsed:
            expected = folder_conv if is_dir else file_conv[parent]
            if expected and not CONVENTIONS[expected].match(stem):
                scope = ("the project's other folders" if is_dir else "the other files in this folder") \
                    if conv == "auto" else "the project"
                rep.warn("naming", path, f"name does not follow the convention of {scope} ({expected})")

    for path, name, parent, is_dir in items:
        for rule in cfg["naming_rules"]:
            if fnmatch.fnmatch(path.rstrip("/"), rule["glob"]) and not re.search(rule["pattern"], name):
                rep.add(rule.get("level", "warning"), "naming", path, rule.get("message", f"name breaks rule {rule['pattern']}"))


def main():
    ap = argparse.ArgumentParser(description="Hierarchical index architecture check")
    ap.add_argument("root", nargs="?", default=".", help="repository root (default: .)")
    ap.add_argument("--config", help="JSON configuration file (default: .index-check.json)")
    ap.add_argument("--strict", action="store_true", help="warnings also make the check fail")
    ap.add_argument("--json", action="store_true", help="JSON report")
    ap.add_argument("--tree", action="store_true", help="print the navigation tree as an AI sees it")
    ap.add_argument("--naming", action="store_true", help="print the naming convention detected in each folder")
    args = ap.parse_args()

    cfg = load_config(args.root, args.config)
    rep, repo, depth = check(args.root, cfg)
    errors = [i for i in rep.items if i["level"] == "error"]
    warnings = [i for i in rep.items if i["level"] == "warning"]
    active = [f for f in repo.files if repo.is_indexed_type(f) and not repo.archived(f)]
    reached = sum(1 for f in active if f in depth)

    if args.json:
        print(json.dumps({"files": len(active), "reachable": reached, "archives": repo.archives,
                          "naming": getattr(repo, "naming", {}),
                          "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        if args.tree:
            for f in sorted(depth, key=lambda x: (depth[x], x)):
                if not repo.archived(f):
                    print(f"{'  ' * depth[f]}{f}")
            print()
        if args.naming:
            nm = getattr(repo, "naming", {})
            print(f"{'Folder names':50} {nm.get('folders') or 'not enough names to tell'}")
            for d, c in nm.get("files", {}).items():
                print(f"{'Files in ' + d:50} {c}")
            print()
        for level, group in (("ERROR", errors), ("WARNING", warnings)):
            for i in sorted(group, key=lambda x: (x["check"], x["path"])):
                print(f"{level:8} [{i['check']}] {i['path']}: {i['message']}")
        print(f"\n{len(active)} active files to index, {reached} reachable from the root index, "
              f"{len(errors)} error(s), {len(warnings)} warning(s).")
    failed = errors or (args.strict and warnings)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
