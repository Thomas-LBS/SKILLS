# The checker: check_index.py

## Contents

1. How it works
2. Checks
3. What it cannot check
4. Usage
5. Configuration
6. Installing it in a project
7. Companion scripts

## 1. How it works

The script does what a disciplined AI would do. It starts from the root index, follows links from index to index (breadth-first), and records which files it reaches and in how many links. A file it does not reach is a file an AI would not find without reading everything.

Links recognized: Markdown `[text](path)`, references `[id]: path`, wiki links `[[Name]]` (Obsidian), and links to a folder (they count as links to the folder's index). Code blocks are ignored. AI instruction files (`CLAUDE.md`, `AGENTS.md`...) count as entry points.

Archives: each archive folder (`archive`, `archives`, `old`, `deprecated`... by default) must have its own index, reachable from the tree. The files inside are not checked, and navigation does not continue inside them.

## 2. Checks

| Check | Meaning | Level |
|---|---|---|
| `root-index` | No `README.md` / `INDEX.md` / `index.md` at the root | Error |
| `cross-cutting-rules` | The root index has no heading for mandatory rules (rules, conventions, naming...) | Warning |
| `ai-instructions` | `CLAUDE.md`, `AGENTS.md`... exist but the root index does not mention them | Warning |
| `folder-index` | A folder with documents has no index (a leaf folder may be covered by its parent's index) | Error |
| `archive-index` | An archive folder has no index | Error |
| `unlinked-index` | An index is not linked from its parent index | Error |
| `not-listed` | A file is missing from its folder's index | Error |
| `orphan` | A file cannot be reached from the root index. When a reachable file names it as `code` instead of linking it, the message says so | Error |
| `depth` | More links from the root than `max_navigation_depth` (path shown) | Warning |
| `broken-link`, `folder-link`, `broken-anchor` | Link to a missing file, to a folder without an index, or to a missing `#section` | Error |
| `description` | An index entry has fewer than `min_description_words` words besides its name (`TODO` and status words do not count) | Warning |
| `useless-level` | A folder holding only one subfolder, or an index leading to a single resource | Warning |
| `folder-depth` | Folder nesting deeper than `max_folder_depth` | Warning |
| `archive-as-current` | An active document links to archived content without a word such as "archive", "old", "replaced" on the line | Warning |
| `duplicate`, `duplicate-name` | Identical content, or the same file name in several active places | Warning |
| `duplicate-id` | A configured identifier defined twice | Error |
| `id-location` | An identifier not defined in the file its rule requires (`unique_ids` with `file` or `file_regex`) | Error |
| `forbidden` | Text matching a `forbidden_patterns` rule in an active document (e.g. old sequential identifiers) | Error |
| `naming` | Spaces or non-ASCII characters in a name; a file or folder that breaks the naming convention; a custom `naming_rules` entry | Warning |
| `version-in-name` | Version number in a name (`Report-V2.0.md`) inside a Git repository | Warning |

## 3. What it cannot check

A script reads structure, not meaning. Review these by reading, and say in the report how you did it (fully or by sampling):

- **Description quality**: it counts words; it cannot tell whether a description helps someone choose.
- **Dependencies**: it checks that links exist, not that a cross-cutting rule is linked everywhere it applies.
- **Duplicates in substance**: it finds identical files, not two documents saying the same thing in different words.
- **Status and version**: the method asks for them in indexes; the script does not check them.
- **Whether archived content is really obsolete.**

No errors means everything is reachable and listed. It is not a full audit.

### Naming conventions

With `naming_convention: "auto"`, the checker respects the project instead of imposing a style. It detects the convention of folder names across the project, and the convention of file names folder by folder (a project can legitimately use `Title-Kebab` for reference documents and `kebab-case` for sources). It then flags the names that break the convention around them. A set of fewer than two names is not judged. Date prefixes (`2026-12-08-`), order prefixes (`01-`) and version suffixes (`-V2.0`) are ignored when a name is classified. `--naming` prints what was detected.

Set an explicit convention once the user has chosen one: in Create mode, `kebab-case` is the recommended default. Renaming breaks links from outside the project, so never rename only to satisfy the convention without the user's approval.

## 4. Usage

```bash
python3 check_index.py <root>            # check a folder (default: current folder)
python3 check_index.py <root> --tree     # print the navigation tree as an AI sees it
python3 check_index.py <root> --json     # JSON report
python3 check_index.py <root> --naming   # naming conventions detected
python3 check_index.py <root> --strict   # warnings also fail
python3 check_index.py <root> --config other.json
```

Exit code 0 without errors, 1 otherwise.

## 5. Configuration

All keys are optional. The script reads `.index-check.json` at the root, or the file given with `--config`. See `assets/index-check.example.json`.

| Key | Role | Default |
|---|---|---|
| `root_index_names` | Accepted names for the root index | `README.md`, `INDEX.md`, `index.md` |
| `folder_index_names` | Accepted names for a folder index | same + `_index.md`, `SKILL.md` |
| `indexed_extensions` | Files that must be indexed (add `.pdf`, `.png`... to require them) | `.md` |
| `link_extensions` | Files whose links are read | `.md` |
| `ignore` | Excluded paths (glob) | `.git`, `.github`, `node_modules`, virtual envs, `build`, `dist`... |
| `exempt_files` | Root files exempt from indexing | `LICENSE.md`, `CHANGELOG.md`, `CONTRIBUTING.md`... |
| `ai_instruction_files` | AI instruction files the root index must mention | `CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.github/copilot-instructions.md` |
| `require_folder_index` | One index per folder of documents | `true` |
| `allow_parent_index_for_leaf` | A folder without subfolders may be indexed by its parent | `true` |
| `require_listing_in_own_index` | A file must be listed in its folder's index, not just reachable | `true` |
| `max_navigation_depth` | Maximum links from the root index | `4` |
| `max_folder_depth` | Maximum folder depth (`0` = no limit) | `0` |
| `min_description_words` | Minimum description words per index entry | `3` |
| `warn_single_entry_index` | Flag an index that leads to one resource | `true` |
| `archive_dirs`, `archive_markers` | Archive folder names; words that mark a link as historical | `archive`, `old`, `deprecated`... |
| `root_rules_heading_pattern` | Pattern for the rules heading in the root index (`""` disables) | rules, conventions, naming... |
| `unique_ids` | Identifiers to keep unique (`scope`: `repo` or `file`); optional `file` (path template such as `notes/{id}.md`) and `file_regex` (a matching file must define its id) | none |
| `forbidden_patterns` | Text that must not appear in active documents: `pattern`, `message`, `exclude` globs, `allow_line` regex | none |
| `use_gitignore` | In a Git repository, skip files excluded by `.gitignore` | `true` |
| `naming_convention` | `auto` (detect and enforce the convention in use), `kebab-case`, `PascalCase`, `camelCase`, `snake_case`, `Title-Kebab`, `Title_Snake` or `none` | `auto` |
| `check_folder_names` | Check folder names as well as file names | `true` |
| `conventional_names` | Names kept as they are (`README`, `CHANGELOG`, `LICENSE`, `CLAUDE`, `AGENTS`, `SKILL`...) | see script |
| `allow_version_suffix` | Allow version numbers in names: `auto` (only outside Git), `true`, `false` | `auto` |
| `naming_exempt` | Globs exempt from naming checks, for documented exceptions (say why in the project's rules) | none |
| `naming_rules` | Extra name rules by glob, with optional `"level": "error"` | none |
| `detect_duplicate_content`, `duplicate_min_bytes` | Identical content detection | `true`, 200 bytes |
| `check_anchors` | Check `#section` anchors | `true` |

For a code repository, add the code folders to `ignore` (for example `src/**`) so that only documentation is checked.

## 6. Installing it in a project

Only when the user wants it:

1. Copy `scripts/check_index.py` to `scripts/check_index.py` in the project.
2. Optionally copy `assets/index-check.example.json` to `.index-check.json` at the project root and adapt it.
3. For GitHub, copy `assets/check-index.yml` to `.github/workflows/check-index.yml`. Add `--strict` once warnings are fixed.
4. Add the instructions block from `references/templates.md` to `AGENTS.md` or `CLAUDE.md`, and list the checker in the root index.

## 7. Companion scripts

- `scaffold_indexes.py <root> [--lang en|fr] [--write]`: creates a root index if missing, an index for each folder that needs one (including archives), and adds unlisted files and unlinked indexes to the right index under a "To sort" section. Descriptions are `TODO`, which the checker keeps flagging until they are written.
- `create_tree.py tree.json --root <project> [--write]`: builds a new project from an approved tree (format in the script's header). Descriptions under three words are refused before anything is created; non-Markdown starting files are reported but not linked until they exist.
- `apply_moves.py plan.json --root <root> [--write] [--git]`: plan format `[{"from": "old/path.md", "to": "new/path.md"}, {"from": "folder", "to": "new/folder"}]`. It refuses a plan with missing sources, existing destinations or collisions, rewrites relative links (including anchors and links from moved files), updates wiki links whose name changed, and removes folders left empty. After moving, run the scaffold and fix the indexes: moved files are not yet listed in their new folder's index.
