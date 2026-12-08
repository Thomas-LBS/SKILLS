#!/usr/bin/env python3
"""scaffold_indexes.py - creates the missing indexes and entries found by check_index.py.

Creates a root index when there is none, an index for each folder that needs
one, an index for each archive folder, and adds every unlisted file or
unlinked index to the right index. Descriptions are left as "TODO" so that
check_index.py keeps flagging them until a real description is written.
Dry run by default.

Python 3.8+, standard library only. Must sit next to check_index.py.

Usage:
    python3 scaffold_indexes.py [root] [--config file.json] [--lang en|fr] [--write]
"""
import argparse
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_index as ci  # noqa: E402

TEXT = {
    "en": {
        "purpose": "## Purpose\n\nTODO: what this project is for and who it is for.\n",
        "rules": "## Rules and conventions\n\nTODO: cross-cutting rules every reader and AI must apply "
                 "(naming, security, privacy, accessibility...), with links to their source.\n",
        "moc": "## Map of content\n",
        "how": "## How to navigate\n\nRead this index first, then only the category indexes you need, "
               "then the documents you need. Each entry says when to read it.\n",
        "folder_intro": "TODO: what this folder holds and when to open it.\n",
        "table": "| Resource | Description | When to read | Status |\n|---|---|---|---|\n",
        "row": "| [{name}]({href}) | TODO | TODO | Active |\n",
        "unsorted": "\n## To sort\n\nAdded automatically: move each entry to the right place and describe it.\n\n",
        "archive": "Archived content: obsolete, kept for history only. Do not use as a current reference.\n\n"
                   "| Archived item | Reason | Replaced by | Date |\n|---|---|---|---|\n",
        "archive_link": "- [Archive]({href}) — archived, obsolete content kept for history only\n",
    },
    "fr": {
        "purpose": "## Objectif\n\nTODO : à quoi sert ce projet et pour qui.\n",
        "rules": "## Règles et conventions\n\nTODO : règles transversales que chaque lecteur et chaque IA "
                 "doivent appliquer (nommage, sécurité, confidentialité, accessibilité...), avec un lien vers leur source.\n",
        "moc": "## Map of content\n",
        "how": "## Comment naviguer\n\nLire cet index d'abord, puis seulement les index de catégories utiles, "
               "puis les documents nécessaires. Chaque entrée indique quand la lire.\n",
        "folder_intro": "TODO : ce que contient ce dossier et quand l'ouvrir.\n",
        "table": "| Ressource | Description | Quand la lire | Statut |\n|---|---|---|---|\n",
        "row": "| [{name}]({href}) | TODO | TODO | Actif |\n",
        "unsorted": "\n## À classer\n\nAjouté automatiquement : déplacer chaque entrée au bon endroit et la décrire.\n\n",
        "archive": "Contenu archivé : obsolète, conservé pour l'historique. Ne pas utiliser comme référence actuelle.\n\n"
                   "| Élément archivé | Raison | Remplacé par | Date |\n|---|---|---|---|\n",
        "archive_link": "- [Archives]({href}) — contenu archivé, obsolète, conservé pour l'historique\n",
    },
}


def title_of(d):
    name = os.path.basename(d) or "Project"
    return name.replace("-", " ").replace("_", " ").strip().capitalize()


def href(from_index, target):
    rel = os.path.relpath(target, os.path.dirname(from_index) or ".").replace(os.sep, "/")
    return quote(rel, safe="/._-~")


def main():
    ap = argparse.ArgumentParser(description="Create missing indexes and entries")
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--config")
    ap.add_argument("--lang", choices=sorted(TEXT), default="en")
    ap.add_argument("--write", action="store_true", help="apply (default: dry run)")
    args = ap.parse_args()
    T = TEXT[args.lang]
    root = os.path.abspath(args.root)
    cfg = ci.load_config(root, args.config)
    index_name = cfg["folder_index_names"][0]

    new_files = {}            # rel -> content
    appends = {}              # existing index -> list of lines

    rep, repo, _ = ci.check(root, cfg)
    had_root = repo.root_index()
    root_idx = had_root or cfg["root_index_names"][0]
    active = [f for f in repo.files if repo.is_indexed_type(f) and not repo.archived(f)]
    if not had_root:
        body = (f"# {title_of(os.path.basename(root))}\n\n{T['purpose']}\n{T['rules']}\n"
                f"{T['how']}\n{T['moc']}\n{T['table']}")
        for f in sorted(x for x in active if "/" not in x and x not in cfg["exempt_files"]):
            body += T["row"].format(name=os.path.splitext(f)[0], href=quote(f, safe="/._-~"))
        new_files[root_idx] = body

    def own_index(d):
        return repo.folder_index(d) or (f"{d}/{index_name}" if d else root_idx)

    # Folders that need their own index: every non-archived folder with active files
    # or subfolders, except leaves that the parent may cover when configured so.
    def has_subdirs(d):
        return any(x != d and os.path.dirname(x) == d for x in repo.dirs if x)

    needs = []
    for d in sorted(repo.dirs):
        if not d or repo.in_archive(d + "/x") and d not in repo.archives:
            continue
        if d in repo.archives:
            if not repo.folder_index(d) and any(f.startswith(d + "/") for f in repo.files):
                needs.append(d)
            continue
        has_docs = any(f.startswith(d + "/") for f in active)
        if not has_docs or repo.folder_index(d):
            continue
        parent = os.path.dirname(d)
        parent_indexed = repo.folder_index(parent) or parent in needs or (parent == "" and not had_root)
        leaf_ok = cfg["allow_parent_index_for_leaf"] and not has_subdirs(d) and parent_indexed
        if not leaf_ok:
            needs.append(d)

    if not had_root:  # top-level leaf folders covered by the new root index
        for s in sorted(x for x in repo.dirs if x and "/" not in x):
            if s not in needs and s not in repo.archives and not repo.folder_index(s):
                for f in sorted(x for x in active if os.path.dirname(x) == s):
                    appends.setdefault(root_idx, []).append(
                        T["row"].format(name=os.path.splitext(os.path.basename(f))[0], href=href(root_idx, f)))

    for d in needs:
        idx = f"{d}/{index_name}"
        if d in repo.archives:
            new_files[idx] = f"# {title_of(d)}\n\n{T['archive']}"
        else:
            body = f"# {title_of(d)}\n\n{T['folder_intro']}\n{T['table']}"
            for f in sorted(x for x in active if os.path.dirname(x) == d and x != idx):
                body += T["row"].format(name=os.path.splitext(os.path.basename(f))[0], href=href(idx, f))
            for s in sorted(x for x in repo.dirs if x and os.path.dirname(x) == d):
                if s in repo.archives:
                    body += "\n" + T["archive_link"].format(href=href(idx, own_index(s)))
                elif s in needs or repo.folder_index(s):
                    body += T["row"].format(name=os.path.basename(s), href=href(idx, own_index(s)))
                else:  # leaf folder covered by this index: list its files here
                    for f in sorted(x for x in active if os.path.dirname(x) == s):
                        body += T["row"].format(name=os.path.splitext(os.path.basename(f))[0], href=href(idx, f))
            new_files[idx] = body
        # Link the new index from its parent.
        parent = os.path.dirname(d)
        pidx = own_index(parent) if parent not in needs else None
        if pidx:
            line = (T["archive_link"].format(href=href(pidx, idx)) if d in repo.archives
                    else T["row"].format(name=os.path.basename(d), href=href(pidx, idx)))
            appends.setdefault(pidx, []).append(line)

    # Existing indexes: add unlisted files and unlinked indexes reported by the checker.
    if had_root:
        for item in rep.items:
            if item["check"] == "not-listed":
                f = item["path"]
                idx = item["message"].rsplit(" ", 1)[-1]
                appends.setdefault(idx, []).append(
                    T["row"].format(name=os.path.splitext(os.path.basename(f))[0], href=href(idx, f)))
            elif item["check"] == "unlinked-index":
                f = item["path"]
                idx = item["message"].rsplit(" ", 1)[-1]
                appends.setdefault(idx, []).append(
                    T["row"].format(name=os.path.basename(os.path.dirname(f)), href=href(idx, f)))

    for rel, content in sorted(new_files.items()):
        print(f"CREATE   {rel}")
    for idx, lines in sorted(appends.items()):
        for line in lines:
            print(f"ADD      {idx}: {line.strip()}")
    if not new_files and not appends:
        print("Nothing to scaffold.")
        return
    if not args.write:
        print("\nDry run: nothing changed. Add --write to apply.")
        return

    for rel, content in new_files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path) or root, exist_ok=True)
        if rel in appends:  # a new index gets its entries inside its own table
            content += "".join(l for l in appends[rel] if l.startswith("|"))
            bullets = [l for l in appends.pop(rel) if not l.startswith("|")]
            content += ("\n" + "".join(bullets)) if bullets else ""
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
    for idx, lines in appends.items():
        path = os.path.join(root, idx)
        with open(path, encoding="utf-8") as fh:
            existing = fh.read()
        rows = [l for l in lines if l.startswith("|")]
        bullets = [l for l in lines if not l.startswith("|")]
        add = ""
        if rows:
            add += T["unsorted"] + T["table"] + "".join(rows)
        if bullets:
            add += "\n" + "".join(bullets)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(existing.rstrip("\n") + "\n" + add)
    print("Applied. Now write real descriptions in place of every TODO, then run check_index.py.")


if __name__ == "__main__":
    main()
