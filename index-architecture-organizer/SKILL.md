---
name: index-architecture-organizer
description: Designs, restructures, audits and fixes the file architecture of any project (GitHub repo, local folder, docs, knowledge base, Obsidian vault, prompt library, design system docs) as a tree of nested indexes (Maps of Content) with progressive disclosure, so humans and AIs find what they need from one root index without reading everything. Use whenever the user starts a new project and needs its information architecture or folder structure, or wants to organize or reorganize files and folders, structure a repo or its documentation, create README indexes, make a project AI-ready or easier to navigate, fix orphan files or broken links, archive obsolete docs, or check that a repo follows an index architecture, even if they never say "index" or "Map of Content".
---

# Index Architecture Organizer

*Created by Thomas Lebas · version 1.4.3 · 2026-12-08.*

Turn a project into a tree that a reader can walk from general to specific: one root index, category indexes, then documents. Every index says what each entry contains and when to open it, so a person or an AI opens only what the task needs.

The skill has three modes. Pick the one that matches the request, and say which one you picked:

| Mode | Use when | Changes files? |
|---|---|---|
| **Create** | New or nearly empty project | Yes, after the user approves the proposed tree |
| **Restructure** | Existing project with no tree, or a tree that no longer fits | Yes, after the user approves the reorganization plan |
| **Audit and fix** | The user wants to check a project, or a tree exists and may have drifted | Report first; fixes only after the user agrees |

If the request is unclear, run the checker first (step 1): its result usually shows which mode fits.

**Default rules.** A project's own rules come first. Where it has none, apply the defaults in `references/method.md`: they are rules IA-NAV-001 (index architecture) and IA-NAM-001 (naming, identifiers and versions) of CraftOS-2026, Thomas Lebas's design and product rule base. Say in your report which rules you applied and where they came from.

**Leave the next writer a rule they can follow.** Whatever the mode, the project must end with a short "Creating or updating a file" checklist in its root index (and a pointer to it in `AGENTS.md` / `CLAUDE.md`), written so that anyone who follows it passes the checker. If the project's rules require something the checker enforces but the checklist does not say, add it.

## Files in this skill

- [references/method.md](references/method.md): the method itself (levels, index content, navigation protocol, sources of truth, archives, working principles). Read it before your first proposal in any mode.
- [references/templates.md](references/templates.md): root, category and archive index templates, good and bad descriptions, the instructions block for `AGENTS.md` / `CLAUDE.md`, and tree patterns by project type. Read it before writing any index.
- [references/checker.md](references/checker.md): what each check means, its limits, the configuration keys and the CI workflow. Read it when you interpret a report, configure the checker or install it in a project.
- [scripts/check_index.py](scripts/check_index.py): checks a tree. `--tree` prints the navigation as an AI sees it, `--json` gives a report you can parse.
- [scripts/scaffold_indexes.py](scripts/scaffold_indexes.py): creates missing indexes and entries, with `TODO` descriptions. Dry run unless `--write`.
- [scripts/apply_moves.py](scripts/apply_moves.py): moves files and folders from a JSON plan and rewrites every internal link. Dry run unless `--write`; `--git` keeps history.
- [scripts/create_tree.py](scripts/create_tree.py): builds a new project's architecture from the approved tree (JSON): folders, indexes with descriptions, root index with rules and checklist, `CHANGELOG.md`, AI instructions file, and optionally the checker and its CI. Never overwrites a file. Dry run unless `--write`.
- [assets/index-check.example.json](assets/index-check.example.json), [assets/check-index.yml](assets/check-index.yml): configuration and CI workflow to copy into a project when the user wants them.

The scripts need Python 3.8+ and nothing else. Run them from the skill folder against the target, for example `python3 <skill-dir>/scripts/check_index.py <target> --tree`.

## Step 1: Understand the target

1. Locate the project. For a GitHub repository, clone it and work on a new branch; never push to the default branch without the user's approval. For a local folder, work in place only after approval, or on a copy.
2. Run `check_index.py <target> --tree --naming` and `--json`. This shows what an AI can already reach, what is orphaned and broken, and which naming conventions the project already uses.
3. Read the root index and the indexes that exist. In Restructure mode, inventory every file: a migration is one of the cases where reading the whole project is justified. In the other modes, open only what you need.
4. Note the language the project is written in. Indexes are written in that language, even though this skill is in English.

## Step 2: Mode-specific work

### Create

1. Ask only what you cannot infer: the project's purpose, who reads it (people, AIs, both), the kinds of content it will hold, how much it is expected to grow, and any rules every reader must apply (naming, security, privacy, accessibility). Skip questions the user already answered.
2. Propose a tree: an indented outline with one line per folder saying what goes there, named with the default convention in `references/method.md` (section "Naming") unless the user has one. Keep it as shallow as the content allows (see "Depth" in `references/method.md`), and use a pattern from `references/templates.md` when one fits.
3. Wait for approval. Then write the approved tree as JSON (format at the top of `scripts/create_tree.py`: purpose, project rules, folders with description and when to read, starting files, AI instructions file, whether to install the checker) and run `create_tree.py tree.json --root <project>` (dry run, then `--write`). Use `"lang": "fr"` for a French project.
4. Installing the checker, its `.index-check.json` and the CI workflow adds files, so ask before setting `install_checker` (it defaults to true).
5. Run the checker. A folder created for future content with a single entry gets a `useless-level` warning: either list its file in the parent index instead, or keep the folder and tell the user the warning disappears once a second document arrives.

### Restructure

1. Show the naming conventions the checker detected and ask whether to keep them. Keep a consistent convention; propose renames only where names are inconsistent, and list them in the plan.
2. Classify every active file by what it is for, not by where it sits today. Spot duplicates (same content, or same knowledge written twice), obsolete material and files whose purpose is unclear.
3. Unused does not mean obsolete. Ask about anything you would archive unless the project marks it as obsolete (status, "deprecated", replaced by a newer version).
4. Write the reorganization plan using the template below, and present it.
5. Wait for explicit approval. Approval covers the plan as written: a change outside it needs its own approval.
6. Apply it:
   - Save the moves as JSON and run `apply_moves.py plan.json --root <target>` (dry run). Check the output, then run with `--write` (add `--git` in a Git repository).
   - Run `scaffold_indexes.py <target>` (dry run, then `--write`, with `--lang fr` for a French project) to create the missing indexes and entries.
   - Replace every `TODO` with a real description. Open each file before describing it; never describe a file from its name alone.
   - Fill in the archive index (reason, replacement, date) for each archived item.
7. Run the checker until there are no errors, then report.

### Audit and fix

1. Run the checker, then do the review the script cannot do (listed in `references/checker.md`): whether descriptions really help choose, whether cross-cutting rules are linked where they apply, statuses and versions, and duplicates written in different words.
2. Report the findings grouped by severity, each with the fix you propose. Present it before changing anything.
3. Apply only the fixes the user accepts. If the user said up front to fix everything, that counts as approval for fixes within the tree, but not for archiving, deleting or moving content they did not mention.
4. Run the checker again and report.

## Reorganization plan template

```markdown
# Reorganization plan: <project>

## Target tree
<indented outline, one line per folder: what it holds>

## Naming
<convention kept or proposed; renames, if any, are listed in Moves>

## Moves
| From | To | Why |
|---|---|---|

## Archive
| Item | Reason it is obsolete | Replaced by |
|---|---|---|

## Merges and duplicates
<what is merged, which file becomes the source of truth>

## New indexes
<index files to create>

## Kept as is
<what stays where it is, and why>

## Risks and open questions
<external links that may break, decisions the user must make>
```

## Rules that hold in every mode

- **Respect the project's naming.** A consistent convention stays. Never rename a file only to satisfy a convention without approval: a rename breaks links from outside the project. Identifiers come from their source or subject, never from a counter.
- **Approval before change.** The proposed tree, the plan and the fixes are proposals until the user says yes. One approval does not extend to other changes.
- **Do not claim what you have not checked.** Describe only files you opened. If a file or a rule cannot be read, say so instead of assuming its content. Mark uncertain statements as such.
- **One source of truth.** Link instead of copying. When two files carry the same knowledge, propose which one stays.
- **No useless levels.** Every folder and index must help someone choose. Do not add hierarchy for its own sake.
- **Archives.** The archive folder has its own index, linked from its parent. What it contains is obsolete and is not indexed entry by entry or checked. In a Git repository, removed code belongs in history rather than in an archive folder.
- **Stay in scope.** Do not rename, rewrite or restyle content the task did not cover. Note improvements you spot and leave them for the user to decide.
- **Non-file projects** (Figma, Notion, design tools): apply the method by hand or through the matching connector. The scripts only read files, so say which checks were manual.

## Final report

End every mode with this report, in the user's language:

```markdown
## Done
<actions performed, with paths>

## Adjusted along the way
<small changes the main actions required, such as links rewritten after a move>

## Left as is
<content deliberately preserved>

## Not fixed
<remaining errors or warnings, and why>

## Recommendations
<improvements outside the approved scope>

## Limits
<what was not checked, for example description quality checked by sampling>
```

## Author

Method and skill created by Thomas Lebas.
