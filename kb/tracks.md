# Tracks

State as of 2026-11-30: `main` at `57936a9`, open issues checked with `gh issue list`. The order of C1 and C2 comes from [D-0001](decisions/D-0001-storage-change-order.md).

A track is work that one session does in its own worktree and branch.

- One issue, one pull request. Issues are not split into phases. A track with several issues opens its pull requests one after another, each from `main`.
- Issues that aren't ready to implement are not tracks.
- Tracks avoid editing each other's files. Where they can't, they split the file by function, as listed in [Shared files](#shared-files).

## Current round (2026-11-30)

**Finished on 2026-11-30.** All the round's pull requests are merged: #22, #23, #24, #25 and #26. The current state is in [`kb/ACTIVE.md`](ACTIVE.md).

Tracks A, B and C ran at the same time, each one with a kickoff prompt in [`kb/kickoffs/`](kickoffs/). The CI track is ready, but it wasn't part of this round.

C2 starts at the same time as C1 instead of waiting for it. This changes **when C2 starts**, not the merge order: C2 first does everything that doesn't depend on `tags`, then rebases on `main` once C1 has merged, adds the `tags` part, and only then opens its pull request.

## Merge order

An arrow means "merges before". A solid arrow is required; a dashed arrow is recommended.

```mermaid
flowchart LR
    C1["B: C1 #10 tags"] --> C2["C: C2 #11 file version"]
    S4["A: S4 #7 export"]
    S5["A: S5 #8 remove"]
    CI["#17 CI on Python 3.10"]
    CI -.-> C1
    CI -.-> S4
```

## Summary

| Track | Issues | Worktree and branches | Kickoff | Priority |
| --- | --- | --- | --- | --- |
| [CI on Python 3.10](#ci-on-python-310) | [#17](https://github.com/PabloMonzonToca/shelf/issues/17) | not in this round | none yet | **10.0** |
| [A: export and remove](#a-export-and-remove) | [#7](https://github.com/PabloMonzonToca/shelf/issues/7) (S4), then [#8](https://github.com/PabloMonzonToca/shelf/issues/8) (S5) | `../shelf-a`: `s4-export`, `s5-remove` | [a.md](kickoffs/a.md) | **5.5** |
| [B: tags](#b-tags) | [#10](https://github.com/PabloMonzonToca/shelf/issues/10) (C1) | `../shelf-c1`: `c1-tags` | [c1.md](kickoffs/c1.md) | **5.0** |
| [C: file format version](#c-file-format-version) | [#11](https://github.com/PabloMonzonToca/shelf/issues/11) (C2) | `../shelf-c2`: `c2-file-version` | [c2.md](kickoffs/c2.md) | **4.5** |

Priority = (business value + urgency + risk reduction) / effort. Value, urgency and risk reduction go from 1 (low) to 5 (high). Effort is 1 for S, 2 for M and 3 for L. For a track with several issues, each term is the sum over its issues.

## CI on Python 3.10

**Issues:** [#17](https://github.com/PabloMonzonToca/shelf/issues/17).

**Files it owns:** `.github/workflows/` (new).

**Merge constraints:**

- No required order. Merging it first is recommended: from then on, every pull request runs the suite on Python 3.10 and on the latest version. Pull requests that are already open need a rebase to pick up the workflow.
- `python3.10 -m unittest` already passes on 3.10.22 (34 tests, 2026-11-30), so no code change is expected.

**Priority: (1 + 4 + 5) / 1 = 10.0**

| Term | Score | Why |
| --- | --- | --- |
| Business value | 1 | Users see no change. |
| Urgency | 4 | `AGENTS.md` requires Python 3.10, but nothing checks it, and with three tracks in parallel every unchecked merge adds risk. |
| Risk reduction | 5 | Runs the whole suite on 3.10 and the latest Python for every pull request, not only on the author's machine (3.13). |
| Effort | 1 (S) | One workflow file. The suite already passes on 3.10. |

## A: export and remove

**Issues, one after the other:** S4 [#7](https://github.com/PabloMonzonToca/shelf/issues/7) on `s4-export`, then S5 [#8](https://github.com/PabloMonzonToca/shelf/issues/8) on `s5-remove`. Both branches start from `origin/main`: S5 doesn't depend on S4.

**Files it owns:**

- `shelf/commands/export.py` (new) and `tests/test_export.py` (new)
- `shelf/commands/remove.py` (new) and `tests/test_remove.py` (new), which also holds the tests of `Store.remove`
- In `shelf/store.py`, only the new `Store.remove`, between `move` and `find`

**Merge constraints:**

- No required order, either between S4 and S5 or with B and C.
- S4 writes the CSV column list by hand. It doesn't derive it from `Book.to_dict()` or the dataclass fields: after C1 that would add a `tags` column, which S4 and C1 both rule out.
- Both commands read and write only through `Store`, never by parsing the file, because C2 changes the file's top level.

**Priority: (6 + 3 + 2) / 2 = 5.5**

| Issue | Term | Score | Why |
| --- | --- | --- | --- |
| S4 #7 | Business value | 3 | Moves the list into spreadsheets and documents, for example to share it with a book club. |
| | Urgency | 1 | Nothing waits for it, and in the meantime the JSON file can be read. |
| | Risk reduction | 1 | A read-only command that removes no existing risk. |
| | Effort | 1 (S) | One new command and its tests. |
| S5 #8 | Business value | 3 | Today a book added by mistake stays forever unless you edit the JSON by hand. |
| | Urgency | 2 | There is a manual workaround and nothing waits for it. |
| | Risk reduction | 1 | Adds a destructive operation, guarded by `--yes`, and removes no existing risk. |
| | Effort | 1 (S) | One new command and one store method. |

## B: tags

**Issues:** C1 [#10](https://github.com/PabloMonzonToca/shelf/issues/10) on `c1-tags`.

**Files it owns:**

- `shelf/commands/add.py`, `shelf/commands/list_books.py`, `tests/test_cli.py`
- In `shelf/models.py`, the `tags` field and `Book.__str__`
- In `shelf/store.py`, only `Store.add`
- In `tests/test_store.py`, the field set on line 36 and new tests

**Merge constraints:**

- It merges before C (D-0001).
- C builds on the name, type and default of `tags`: a list of strings, empty by default. Changing any of them means stopping and reporting.

**Open questions (the session stops and reports instead of deciding):** what to do with a tag that is empty after trimming (`--tag " "`), and what `shelf list --tag X` prints when nothing matches, alone or combined with `--status`.

**Priority: (4 + 4 + 2) / 2 = 5.0**

| Term | Score | Why |
| --- | --- | --- |
| Business value | 4 | First step of the current objective (book clubs), and it lets users group books by topic. |
| Urgency | 4 | It is the first step in `kb/ACTIVE.md`, and C2 can't merge without it. |
| Risk reduction | 2 | Reduces no risk. It changes the stored format, made safe by a default for `tags`. |
| Effort | 2 (M) | Model, store, two commands and two test files. |

## C: file format version

**Issues:** C2 [#11](https://github.com/PabloMonzonToca/shelf/issues/11) on `c2-file-version`.

**Files it owns:**

- The new version 1 fixtures under `tests/`
- In `shelf/store.py`, `load`, `save`, the migration from version 1 and the new unsupported-version error
- In `shelf/models.py`, only `SCHEMA_VERSION`
- In `tests/test_store.py`, `test_the_file_is_a_json_list_of_books` (rewritten for the versioned object) and new tests

**Merge constraints:**

1. Before C1 merges, it does only what doesn't depend on `tags`, with the suite green. The Stop hook blocks a session with failing or skipped tests, so a test that waits for C1 can't be left in place.
2. After C1 merges, it rebases on `main` and resolves the `tests/test_store.py` conflict. Then it adds `tags` to the version 2 fields, a version 1 fixture with `tags`, and the per-version field test.
3. Its pull request opens and merges only from a `main` that contains C1. If its first part is finished before C1 merges, the session stops and reports.

**Open questions (the session stops and reports instead of deciding):** what happens with a JSON object without `version`; with a `version` that isn't an integer; with `{"version": 1, "books": [...]}`, given that the issue defines version 1 as an unwrapped list; and with invalid JSON or an empty file.

**Priority: (2 + 2 + 5) / 2 = 4.5**

| Term | Score | Why |
| --- | --- | --- |
| Business value | 2 | Users see no change. |
| Urgency | 2 | It matters before the next format change after C1, for example whatever S7 becomes. |
| Risk reduction | 5 | An older `shelf` can no longer misread or overwrite a newer file, and a test pins the stored fields of each version. |
| Effort | 2 (M) | Load, save, migration, a new error and fixtures. |

## Shared files

| File | Who edits what | Expected conflict and who resolves it |
| --- | --- | --- |
| `shelf/store.py` | B: `add`. C: `load`, `save` and the new error. A: the new `remove`, between `move` and `find`. | Different parts of the file. Git should merge them; if it doesn't, the pull request that merges later rebases and resolves. |
| `shelf/models.py` | B: the `tags` field and `__str__`. C: `SCHEMA_VERSION`, next to `STATUSES`. | Different parts of the file. Git should merge them. |
| `tests/test_store.py` | B: line 36 and new tests. C: rewrites `test_the_file_is_a_json_list_of_books`. | Certain textual conflict. C resolves it when it rebases after C1: it keeps its version and adds `tags` to the version 2 fields. |
| `scripts/min_tests.txt` | Every pull request raises it. | Certain conflict. Right before merging, rebase on `main`, run `./test` and set the file to the `Ran N tests` count. Never pick one side. |
| `kb/ACTIVE.md`, `kb/tracks.md` | No session edits them during the round. Each session says in its final report what should change. | None. |

No track edits anything else: `shelf/cli.py`, the other commands, `tests/support.py`, `tests/test_search.py`, `tests/test_stats.py`, `docs/`, `README.md`, `AGENTS.md`, `ISSUES.md` and `kb/decisions/`. A change any of them needs goes in its own pull request.

## Not a track

- S7 [#12](https://github.com/PabloMonzonToca/shelf/issues/12) isn't ready by design: before any code it needs questions, options and a person's decision. Whatever it becomes will probably change the file format, so it would go after C2.
