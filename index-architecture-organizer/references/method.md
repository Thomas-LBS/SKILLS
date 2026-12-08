# The method: hierarchical index architecture with progressive disclosure

## Contents

1. Goal
2. Levels
3. Depth
4. What an index contains
5. Navigation protocol for an AI
6. Cross-cutting rules
7. Sources of truth
8. Archives and lifecycle
9. Naming
10. Working principles
11. Where it applies
12. When reading everything is justified

Sources: rules IA-NAV-001 (sections 1 to 8, 11, 12) and IA-NAM-001 (section 9) of CraftOS-2026 v0.1.5 by Thomas Lebas, plus the working principles of its rules AI-REL-001, AI-SCP-001, DEV-PRN-001, DEV-PRN-002 and PRJ-LIF-001 (section 10). They are the defaults when a project has no rules of its own.

## 1. Goal

Organize a project's knowledge so that people and AIs reach the right information step by step, from general to specific, without reading the whole project each time. The structure is a tree of nested indexes, also called Maps of Content (MoC).

## 2. Levels

1. Root index.
2. Category indexes.
3. Subcategory indexes, only when needed.
4. Specialized documents.
5. Resources and references.

Cross-links between categories are allowed when knowledge is interdependent. The tree is the main route; cross-links are shortcuts, not a second tree.

## 3. Depth

Match the depth to the real complexity of the project. Do not create a level without an identifiable use.

Signs that a level is useless: a folder that only holds one subfolder; an index that leads to a single resource; a category with one or two documents that could sit in its parent's index. Signs that a level is missing: an index listing so many entries that a reader cannot scan it (roughly more than 15 to 20 [Guessing: depends on how distinct the entries are]); entries that obviously belong to two or three themes.

A leaf folder (no subfolder) can be listed in its parent's index instead of having its own, when that keeps things simpler.

## 4. What an index contains

When relevant, each index gives:

- the category name;
- its purpose;
- its scope;
- the documents and subcategories available;
- a short description of each resource;
- when to read each resource;
- the mandatory rules that apply;
- dependencies and cross-references;
- links to the sources of truth;
- the status or version of documents.

An index must let the reader judge whether a document is relevant before opening it. A list of file names is not enough unless the names say everything.

Default thresholds, all checked by `check_index.py` (a project may set others in its configuration):

- every file is listed in its folder's index, or in the parent index for a folder holding a single document;
- every index entry has a description of at least three words saying what the resource contains and when to open it;
- every active resource is reachable in at most four links from the root index;
- a link from an active document to an archive says on the same line that it is an archive or an old version.

The root index holds a "Creating or updating a file" checklist that restates these thresholds and the naming rule (section 9), so that any contributor, human or AI, passes the check.

A good description answers two questions: what is in it, and when should I open it. Example: "Install steps for macOS and Linux, with common errors. Read before the first run or after an install failure." A bad description repeats the name: "Setup guide."

## 5. Navigation protocol for an AI

When a task starts:

1. Identify the request, its context and its scope.
2. Read the root index.
3. Identify the relevant categories.
4. Read the needed category indexes.
5. Load the documents that are directly useful.
6. Resolve mandatory dependencies and cross-references.
7. Apply the relevant rules.
8. Widen the search step by step if the information is not enough.

Never assume the content of a document that was not opened. Never say a rule was applied or checked when its content was not accessible.

## 6. Cross-cutting rules

Fundamental requirements (governance, security, privacy, reliability, accessibility) must not be skipped because reading is selective. The root index names these mandatory cross-cutting rules and links to them, under a heading such as "Rules and conventions". Dependencies apply even when they sit in another category.

## 7. Sources of truth

- Each piece of information has one clearly identifiable source of truth.
- Prefer links and references over independent copies.
- Generate consolidated exports from the modular sources when possible, rather than maintaining both by hand.
- Update the indexes whenever a document is created, moved, replaced or archived.

Do not merge two documents only because they look alike: limited duplication is fine when the two have independent responsibilities. And do not trade clarity for deduplication.

## 8. Archives and lifecycle

- Remove from the active scope anything that is definitively obsolete, and archive it with the tool's native mechanism when one exists.
- Unused does not mean obsolete. Before archiving, check usage, dependencies, planned uses, historical value and impacts, and get approval.
- The archive folder has its own index, linked from its parent with a word that marks it as archived. Its contents are not indexed one by one: they are out of the active tree.
- When useful, record for each archived item: date, reason, version, what replaces it and how to restore it.
- Git and GitHub: remove dead code and rely on history, tags and releases; do not keep folders of old code. Close obsolete issues and pull requests. Archive repositories that are no longer maintained.
- Figma and FigJam: use the native archive, keep explorations apart from ready-for-dev versions, deprecate then migrate instances before removing a component.
- Possible statuses: Draft, Active, Deprecated, Archived, Deleted. Deprecation is optional when nothing depends on the item.
- Archives are not forever: respect deletion, privacy, retention and security requirements.

## 9. Naming

Source: rule IA-NAM-001 of CraftOS-2026 (default when a project has no rule of its own).

An existing project keeps its own convention when it is consistent. Detect it, show it to the user, record it in the checker configuration, and flag only the exceptions.

For a new project, or one with no consistent convention, propose this default:

| Element | Convention | Example |
|---|---|---|
| Files and folders | lowercase letters, digits and hyphens; no spaces, accents or underscores | `user-research/interview-guide.md` |
| Length | 2 to 5 words that name the subject | `brand-tone.md` |
| Index | `README.md` in every folder | |
| Conventional files | kept in capitals: `README`, `CHANGELOG`, `LICENSE`, `CLAUDE`, `AGENTS`, `SKILL`, `CONTRIBUTING` | |
| Dated files | ISO date first | `2026-12-08-kickoff-notes.md` |
| Reading order | `00-`, `01-`... only when the order matters | `01-discover.md` |
| Versions | stable file name; version and status in the document header, the index and `CHANGELOG.md`; in Git, history plus one tag per validated version (`strategy-book-v2.0`); a suffix such as `-v2.0` only outside Git | |
| Archives | only for items replaced by another item, not for successive versions of the same document | |

Why lowercase: macOS and Windows treat `Guide.md` and `guide.md` as the same file, so a case-only rename can break links for some collaborators; lowercase names also give clean URLs on GitHub and in Obsidian. Code and design-tool identifiers (components, variables, tokens) follow their own conventions, not this one.

Rename only with the user's approval, update every internal link, and point out external links that may break.

**Identifiers never come from a counter.** When several people or AIs work in parallel, two of them can take the same "next free number" for two different things. Derive an identifier from its source (date and time of the message or event, `2026-12-04-1012`) or from its subject (`fleming-penicillin`). Before creating one, search whether it already exists: if it does, it is the same item, so complete it instead of creating a second one.

## 10. Working principles

- **Reliability.** Separate facts, recommendations and preferences. Mark likely but unconfirmed statements and fragile guesses close to the statement. Never invent sources, access or tests. State limits.
- **Scope.** Read the current state before acting, identify dependencies and impacts, preserve human decisions. Make only the requested changes and the indirect adjustments they require. Report improvements outside the scope without applying them. A fully delegated mission allows changes within that mission without approving each detail.
- **Don't repeat yourself.** One source of truth per piece of knowledge; check what exists before creating.
- **Keep it simple.** The simplest structure that meets the needs. Avoid hypothetical categories, extra tools and disproportionate architectures; complexity needs a demonstrated reason.

## 11. Where it applies

Markdown repositories, GitHub repositories, Figma files and projects, design systems, knowledge bases, documentation spaces, prompt libraries, AI agents and assistants, user research resources, development and handoff guides.

## 12. When reading everything is justified

A global audit, a search for contradictions, a full dependency check, a migration, an architecture overhaul, a documentation consolidation, a security review, or any mission explicitly defined as exhaustive. If the environment cannot navigate between documents, use a consolidated export.
