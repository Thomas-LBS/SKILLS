# Templates and patterns

Write indexes in the project's language. The templates below are in English; translate the headings.

## Root index (README.md)

```markdown
# <Project name>

<One or two sentences: what this project is and who it is for.>

## Rules and conventions

Apply these in every task, whatever part of the project you work on:

- [Naming conventions](conventions/naming.md) — how files, folders and identifiers are named. Read before creating or renaming anything.
- [Security and privacy](conventions/security.md) — what must never be committed or shared. Read before handling data or credentials.

AI agents: see [AGENTS.md](AGENTS.md).

## Map of content

| Resource | Description | When to read | Status |
|---|---|---|---|
| [Guides](guides/README.md) | Step-by-step instructions for installing, running and releasing the project | When you need to do something | Active |
| [Reference](reference/README.md) | API, configuration options and data formats | When you need an exact value or signature | Active |
| [Decisions](decisions/README.md) | Why the main choices were made, one record per decision | Before changing an architectural choice | Active |

- [Archive](archive/README.md) — archived, obsolete content kept for history only

## How to navigate

Read this index first, then only the category indexes you need, then the documents you need.

## Creating or updating a file

1. **Search first**: if the subject or identifier already exists, complete it instead of creating a second one.
2. **Place** the file in the folder of its subject, at most 4 links from this index.
3. **Name** it following the naming rule, or for a case it does not cover, the convention of the neighboring files in the same folder; never spaces, accents or special characters. A new folder follows the same rule.
4. **Index** it: one line in its folder's `README.md`, with a description of at least three words saying what it contains and when to read it. A new folder with subfolders or several documents gets its own `README.md`, linked from its parent.
5. **Link** with relative paths; a link to `archive/` says on the same line that it is archived.
6. **Version** a changed reference document: header, index status, dated line in `CHANGELOG.md`.
7. **Check** before a pull request: `python3 scripts/check_index.py` must report 0 errors and 0 warnings.
```

Keep this checklist in every project you create or fix: it is what lets the next person or AI add a file without breaking the audit. Adapt step 3 to the project's own naming rules and step 7 if the checker is not installed.

A bullet list works as well as a table: `- [Name](path) — what it contains. When to read it.` Use a table when status or version matters.

## Category index (folder/README.md)

```markdown
# <Category>

<Purpose and scope of this category in one or two sentences.>

Rules that apply here: [Naming conventions](../conventions/naming.md).

| Resource | Description | When to read | Status |
|---|---|---|---|
| [Install](install.md) | Install steps for macOS and Linux, with common errors | Before the first run, or after an install failure | Active, v2 |
| [Release](release.md) | How to tag, build and publish a version | When preparing a release | Draft |

Related: [Reference](../reference/README.md) for configuration values.
```

## Archive index (archive/README.md)

```markdown
# Archive

Archived content: obsolete, kept for history only. Do not use as a current reference.

| Archived item | Reason | Replaced by | Date |
|---|---|---|---|
| [old-setup.md](old-setup.md) | Install process changed in v2 | [Install](../guides/install.md) | 2026-12-08 |
```

Listing archived items here is optional. The checker does not require it.

## Descriptions

| Bad | Why | Good |
|---|---|---|
| Setup guide | Repeats the name | Install steps for macOS and Linux, with common errors. Read before the first run. |
| Notes | Says nothing | Raw notes from the five user interviews of March, not yet synthesized |
| Important stuff | Vague | Brand rules every deliverable must follow: logo use, colors, tone |
| See this file | Not a description | Decision record: why we chose PostgreSQL over MongoDB |

## Instructions block for AGENTS.md or CLAUDE.md

```markdown
This project uses a hierarchical index architecture with progressive disclosure.
Read the root index (README.md) first, then only the category indexes you need, then the documents you need.
Do not load the whole project unless the task is an audit, a migration or explicitly exhaustive.
To create or update a file, follow the checklist "Creating or updating a file" in README.md.
Before a pull request, run `python3 scripts/check_index.py` and fix the errors.
```

Drop the last line if the checker is not installed in the project.

## Tree patterns by project type

These are starting points, not rules. Adapt them to the real content and drop any folder that would stay empty.

| Project type | Typical top-level categories |
|---|---|
| Software repository | `docs/` with guides, reference, decisions (ADR); code folders excluded from indexing via `ignore` |
| Documentation site | The four Diátaxis types: tutorials, how-to guides, reference, explanation |
| Design system | Foundations (tokens, color, type, spacing), then atomic design levels: atoms, molecules, organisms, templates, pages; plus guidelines, contribution and changelog |
| UX or research project | Brief, research (plan, raw data, synthesis), personas and journeys, design, testing, handoff |
| Knowledge base or Obsidian vault | One MoC per domain; notes linked from the MoC rather than nested deeply in folders |
| Prompt or skill library | One folder per item, each with its own README; root index grouped by use case |
| Rules or standards repository | Governance first, then one file or folder per category; a consolidated export generated from the modules |
