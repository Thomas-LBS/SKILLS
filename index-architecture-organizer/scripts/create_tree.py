#!/usr/bin/env python3
"""create_tree.py - builds the information architecture of a new project from an approved tree.

Creates the folders, one README.md index per folder with real descriptions,
the root index (purpose, rules, map of content, checklist for creating a
file), CHANGELOG.md, an AI instructions file, and optionally the checker,
its configuration and a GitHub workflow. Existing files are never
overwritten. Dry run by default.

Python 3.8+, standard library only.

Usage:
    python3 create_tree.py tree.json --root <project> [--write]

tree.json:
{
  "project": "Project name",
  "lang": "en",                      # or "fr"
  "purpose": "What the project is for and who reads it.",
  "rules": [{"title": "Naming", "text": "...", "link": "optional/path.md"}],
  "folders": [
    {"path": "research", "description": "What it holds", "when": "When to open it",
     "files": [{"name": "interview-guide.md", "description": "...", "when": "..."}]},
    {"path": "research/raw-notes", "description": "...", "when": "..."}
  ],
  "agent_file": "CLAUDE.md",         # or "AGENTS.md", or null
  "install_checker": true,           # copies check_index.py, .index-check.json, CI workflow
  "naming_convention": "kebab-case"
}
"""
import argparse
import json
import os
import shutil
import sys
from urllib.parse import quote

T = {
    "en": {
        "purpose": "## Purpose", "rules": "## Rules and conventions",
        "rules_intro": "Apply these in every task, whatever part of the project you work on.",
        "naming": "**Naming**: folders and files in lowercase letters, digits and hyphens (2 to 5 words), no spaces or accents; "
                  "`README.md` index in every folder; dated files start with `YYYY-MM-DD-`. Identifiers come from their source "
                  "(date and time) or subject, never from a counter. Reference documents keep a stable name: a new version "
                  "changes the document header, the index and `CHANGELOG.md`, never the file name.",
        "map": "## Map of content",
        "map_intro": "Read this index first, then the index of the folder you need, then only the file you need.",
        "table": "| Resource | Description | When to read | Status |\n|---|---|---|---|\n",
        "active": "Active",
        "changelog_row": "| [CHANGELOG.md](CHANGELOG.md) | History of versions and changes, newest first | To know what changed and when | Active |\n",
        "checklist": "## Creating or updating a file",
        "steps": [
            "**Search first**: if the subject or identifier already exists, complete it instead of creating a second one.",
            "**Place** the file in the folder of its subject (see the map), at most 4 links from this index.",
            "**Name** it following the naming rule above, or for a case it does not cover, the convention of the neighboring files in the same folder; never spaces, accents or special characters. A new folder follows the same rule.",
            "**Index** it: one line in its folder's `README.md`, with a link and a description of at least three words "
            "saying what it contains and when to read it. A new folder that will hold subfolders or several documents "
            "gets its own `README.md`, linked from its parent index.",
            "**Link** with relative paths to existing files; a link to `archive/` says on the same line that it is archived.",
            "**Version** a changed reference document: header, index status, dated line in `CHANGELOG.md`.",
            "**Check** before a pull request: `python3 scripts/check_index.py` must report 0 errors and 0 warnings.",
        ],
        "back": "Back to the [root index]({href}).",
        "changelog": "# Changelog\n\nHistory of versions and changes, newest first. Index: [README.md](README.md).\n\n## {date}\n\nInformation architecture created: root index, {n} folder index(es).\n",
        "agent": "# {name}\n\nRead [README.md](README.md) first, then only the folder index you need, then only the file you need. "
                 "Do not load the whole project unless the task is an audit, a migration or explicitly exhaustive.\n\n"
                 "To create or update a file, follow [Creating or updating a file](README.md#creating-or-updating-a-file).\n",
        "no_checker": "**Check** before a pull request that every file is listed in its folder index with a description.",
        "colon": ":", "ai_line": "**AI assistants**: [{f}]({f}), working rules and entry points for an AI.",
    },
    "fr": {
        "purpose": "## Objectif", "rules": "## Règles et conventions",
        "rules_intro": "À appliquer dans chaque tâche, quelle que soit la partie du projet concernée.",
        "naming": "**Nommage** : dossiers et fichiers en minuscules, chiffres et tirets (2 à 5 mots), sans espace ni accent ; "
                  "index `README.md` dans chaque dossier ; fichiers datés préfixés `AAAA-MM-JJ-`. Un identifiant vient de sa source "
                  "(date et heure) ou de son sujet, jamais d'un compteur. Un document de référence garde un nom stable : une "
                  "nouvelle version change l'en-tête, l'index et `CHANGELOG.md`, jamais le nom du fichier.",
        "map": "## Carte du projet",
        "map_intro": "Lire cet index d'abord, puis l'index du dossier utile, puis seulement le fichier utile.",
        "table": "| Ressource | Description | Quand la lire | Statut |\n|---|---|---|---|\n",
        "active": "Actif",
        "changelog_row": "| [CHANGELOG.md](CHANGELOG.md) | Historique des versions et des changements, du plus récent au plus ancien | Pour savoir ce qui a changé et quand | Actif |\n",
        "checklist": "## Créer ou alimenter un fichier",
        "steps": [
            "**Chercher avant de créer** : si le sujet ou l'identifiant existe déjà, compléter l'existant.",
            "**Placer** le fichier dans le dossier de son sujet (voir la carte), à 4 liens au plus de cet index.",
            "**Nommer** selon la règle de nommage ci-dessus ou, pour un cas qu'elle ne couvre pas, selon la convention des fichiers voisins du même dossier ; jamais d'espace, d'accent ni de caractère spécial. Un nouveau dossier suit la même règle.",
            "**Indexer** : une ligne dans le `README.md` du dossier, avec un lien et une description d'au moins trois mots "
            "qui dit ce que contient le fichier et quand le lire. Un nouveau dossier qui aura des sous-dossiers ou plusieurs "
            "documents reçoit son propre `README.md`, lié depuis l'index parent.",
            "**Lier** avec des chemins relatifs vers des fichiers existants ; un lien vers `archive/` dit sur la même ligne qu'il s'agit d'une archive.",
            "**Versionner** un document de référence modifié : en-tête, statut dans l'index, ligne datée dans `CHANGELOG.md`.",
            "**Contrôler** avant une PR : `python3 scripts/check_index.py` doit afficher 0 erreur et 0 avertissement.",
        ],
        "back": "Retour à l'[index racine]({href}).",
        "changelog": "# Changelog\n\nHistorique des versions et des changements, du plus récent au plus ancien. Index : [README.md](README.md).\n\n## {date}\n\nArchitecture de l'information créée : index racine, {n} index de dossier.\n",
        "agent": "# {name}\n\nLire [README.md](README.md) d'abord, puis seulement l'index du dossier utile, puis seulement le fichier utile. "
                 "Ne pas charger tout le projet, sauf pour un audit, une migration ou une mission explicitement exhaustive.\n\n"
                 "Pour créer ou alimenter un fichier, suivre [Créer ou alimenter un fichier](README.md#créer-ou-alimenter-un-fichier).\n",
        "no_checker": "**Contrôler** avant une PR que chaque fichier est listé dans l'index de son dossier avec une description.",
        "colon": " :", "ai_line": "**Assistants IA** : [{f}]({f}), règles de travail et points d'entrée pour une IA.",
    },
}

HERE = os.path.dirname(os.path.abspath(__file__))


def href(from_file, target):
    rel = os.path.relpath(target, os.path.dirname(from_file) or ".").replace(os.sep, "/")
    return quote(rel, safe="/._-~")


def title_of(path):
    return os.path.basename(path).replace("-", " ").replace("_", " ").strip().capitalize()


def row(name, link, f, L):
    desc = f.get("description", "").strip()
    when = f.get("when", "").strip()
    return f"| [{name}]({link}) | {desc} | {when} | {f.get('status', L['active'])} |\n"


def main():
    ap = argparse.ArgumentParser(description="Create an information architecture from an approved tree")
    ap.add_argument("tree", help="JSON tree specification")
    ap.add_argument("--root", default=".", help="project folder (created if missing)")
    ap.add_argument("--write", action="store_true", help="apply (default: dry run)")
    ap.add_argument("--date", help="date for the changelog (default: today)")
    args = ap.parse_args()

    with open(args.tree, encoding="utf-8") as fh:
        spec = json.load(fh)
    L = T.get(spec.get("lang", "en"), T["en"])
    root = os.path.abspath(args.root)
    folders = {f["path"].strip("/"): f for f in spec.get("folders", [])}
    problems = []
    for p, f in folders.items():
        for key in ("description", "when"):
            if len(f.get(key, "").split()) < 3 and key == "description":
                problems.append(f"folder {p}: description needs at least three words")
        for fl in f.get("files", []):
            if len(fl.get("description", "").split()) < 3:
                problems.append(f"file {p}/{fl.get('name')}: description needs at least three words")
        parent = os.path.dirname(p)
        if parent and parent not in folders:
            problems.append(f"folder {p}: parent folder {parent} is not in the tree")
    if problems:
        for p in problems:
            print(f"PROBLEM  {p}")
        sys.exit(1)

    out = {}  # rel path -> content

    def children(p):
        return sorted(c for c in folders if os.path.dirname(c) == p)

    # Folder indexes.
    for p, f in folders.items():
        idx = f"{p}/README.md"
        body = f"# {f.get('title') or title_of(p)}\n\n{f['description']}\n\n"
        body += L["back"].format(href=href(idx, "README.md")) + "\n\n" + L["table"]
        for fl in f.get("files", []):
            if not fl["name"].endswith(".md"):  # a link to a file that does not exist yet would be broken
                out.setdefault(f"{p}/{fl['name']}", None)
                continue
            body += row(fl["name"], href(idx, f"{p}/{fl['name']}"), fl, L)
            out[f"{p}/{fl['name']}"] = f"# {fl.get('title') or title_of(os.path.splitext(fl['name'])[0])}\n\n{fl['description']}\n"
        for c in children(p):
            body += row(os.path.basename(c), href(idx, f"{c}/README.md"), folders[c], L)
        out[idx] = body

    # Root index.
    name = spec.get("project", title_of(root))
    rules = f"{L['rules']}\n\n{L['rules_intro']}\n\n- {L['naming']}\n"
    for r in spec.get("rules", []):
        rules += f"- **{r['title']}**{L['colon']} {r['text']}" + (f" ([{r['link']}]({r['link']}))" if r.get("link") else "") + "\n"
    agent = spec.get("agent_file")
    if agent:
        rules += "- " + L["ai_line"].format(f=agent) + "\n"
    table = L["table"]
    for c in children(""):
        table += row(c, f"{c}/README.md", folders[c], L)
    table += L["changelog_row"]
    steps = list(L["steps"])
    if not spec.get("install_checker", True):
        steps[-1] = L["no_checker"]
    checklist = f"{L['checklist']}\n\n" + "".join(f"{i}. {s}\n" for i, s in enumerate(steps, 1))
    out["README.md"] = (f"# {name}\n\n{L['purpose']}\n\n{spec.get('purpose', '').strip()}\n\n{rules}\n"
                        f"{L['map']}\n\n{L['map_intro']}\n\n{table}\n{checklist}")
    import datetime
    date = args.date or datetime.date.today().isoformat()
    out["CHANGELOG.md"] = L["changelog"].format(date=date, n=len(folders))
    if agent:
        out[agent] = L["agent"].format(name=agent)

    if spec.get("install_checker", True):
        out["scripts/check_index.py"] = ("copy", os.path.join(HERE, "check_index.py"))
        cfg = {"naming_convention": spec.get("naming_convention", "kebab-case"),
               "root_index_names": ["README.md"], "folder_index_names": ["README.md"]}
        out[".index-check.json"] = json.dumps(cfg, indent=2) + "\n"
        out[".github/workflows/check-index.yml"] = ("copy", os.path.join(os.path.dirname(HERE), "assets", "check-index.yml"))

    skipped = []
    for rel, content in sorted(out.items()):
        exists = os.path.exists(os.path.join(root, rel))
        if content is None:
            print(f"LATER    {rel} (not Markdown: add the file, then its line in the folder index)")
        elif exists:
            skipped.append(rel)
            print(f"KEEP     {rel} (already exists, not overwritten)")
        else:
            print(f"CREATE   {rel}")
    for p in sorted(folders):
        if not os.path.isdir(os.path.join(root, p)):
            print(f"MKDIR    {p}/")
    if not args.write:
        print("\nDry run: nothing changed. Add --write to apply.")
        return
    for p in sorted(folders):
        os.makedirs(os.path.join(root, p), exist_ok=True)
    for rel, content in out.items():
        path = os.path.join(root, rel)
        if content is None or rel in skipped:
            continue
        os.makedirs(os.path.dirname(path) or root, exist_ok=True)
        if isinstance(content, tuple):
            shutil.copyfile(content[1], path)
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
    print("Created. Run check_index.py on the project to confirm.")


if __name__ == "__main__":
    main()
