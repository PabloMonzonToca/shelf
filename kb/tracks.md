# Tracks

State as of 2026-11-30: `main` at `57936a9`, open issues checked with `gh issue list`. The order of C1 and C2 comes from [D-0001](decisions/D-0001-storage-change-order.md).

A track is work that one session can do in one worktree without editing files that belong to another track.

- One issue, one pull request. Issues are not split into phases. A track with several issues opens its pull requests one after another, each one from `main` after the previous one has merged.
- Issues that aren't ready to implement are not tracks.

## Merge order

An arrow means "merges before". A solid arrow is required; a dashed arrow is recommended.

```mermaid
flowchart LR
    subgraph Storage
        C1["C1 #10 tags"] --> S5["S5 #8 remove"] --> C2["C2 #11 file version"]
    end
    CI["#17 CI on Python 3.10"]
    S4["S4 #7 export"]
    CI -.-> C1
    CI -.-> S4
```

## Summary

| Track | Issues, in merge order | Priority |
| --- | --- | --- |
| [CI on Python 3.10](#ci-on-python-310) | [#17](https://github.com/PabloMonzonToca/shelf/issues/17) | **10.0** |
| [Storage](#storage) | [#10](https://github.com/PabloMonzonToca/shelf/issues/10) (C1) → [#8](https://github.com/PabloMonzonToca/shelf/issues/8) (S5) → [#11](https://github.com/PabloMonzonToca/shelf/issues/11) (C2) | **5.0** |
| [Export](#export) | [#7](https://github.com/PabloMonzonToca/shelf/issues/7) (S4) | **5.0** |

Priority = (business value + urgency + risk reduction) / effort. Value, urgency and risk reduction go from 1 (low) to 5 (high). Effort is 1 for S, 2 for M and 3 for L. For a track with several issues, each term is the sum over its issues.

Storage and Export tie. Storage goes first: it holds the current objective (C1) and is the longest chain, three pull requests in a row.

## CI on Python 3.10

**Issues:** [#17](https://github.com/PabloMonzonToca/shelf/issues/17).

**Files it owns:** `.github/workflows/` (new).

**Merge constraints:**

- No required order. Merging it first is recommended: from then on, every pull request of the other tracks runs the suite on Python 3.10 and on the latest version. Pull requests that are already open need a rebase to pick up the workflow.
- `python3.10 -m unittest` already passes on 3.10.22 (34 tests, 2026-11-30), so no code change is expected. If one turns out to be needed in a file another track owns, agree it with that track before editing.

**Priority: (1 + 4 + 5) / 1 = 10.0**

| Term | Score | Why |
| --- | --- | --- |
| Business value | 1 | Users see no change. |
| Urgency | 4 | `AGENTS.md` requires Python 3.10, but nothing checks it, and with three tracks in parallel every unchecked merge adds risk. |
| Risk reduction | 5 | Runs the whole suite on 3.10 and the latest Python for every pull request, not only on the author's machine (3.13). |
| Effort | 1 (S) | One workflow file. The suite already passes on 3.10. |

## Storage

**Issues, in merge order:** C1 [#10](https://github.com/PabloMonzonToca/shelf/issues/10) → S5 [#8](https://github.com/PabloMonzonToca/shelf/issues/8) → C2 [#11](https://github.com/PabloMonzonToca/shelf/issues/11).

**Files it owns:**

- `shelf/models.py`, `shelf/store.py`
- `shelf/commands/add.py`, `shelf/commands/list_books.py`, `shelf/commands/remove.py` (new)
- `tests/test_store.py`, `tests/test_cli.py`, `tests/test_remove.py` (new), `tests/support.py`, the C2 version 1 fixtures under `tests/` (new)

S5 is in this track because it adds `Store.remove` to `shelf/store.py`, which C1 and C2 also change.

**Merge constraints:**

- C1 before C2: [D-0001](decisions/D-0001-storage-change-order.md). C2 follows the «Coordinación» section of #11: `tags` in version 2, and a migration from version 1 that accepts lists with and without `tags`.
- C1 first, because `kb/ACTIVE.md` names it as the next step.
- S5 before C2, because its priority is higher (6.0 against 4.5) and D-0001 only orders C1 and C2.
- Each pull request starts from `main` after the previous one has merged.

**Questions the issues leave open (the implementer decides and says so in the pull request):**

- C1: what to do with a tag that is empty after trimming (`--tag " "`), and what `shelf list --tag X` prints when nothing matches, alone or combined with `--status`.
- C2: what happens with a JSON object without `version`, with a `version` that isn't an integer, or with invalid JSON. The issue only covers an unknown version number.

**Priority: (9 + 8 + 8) / 5 = 5.0**

| Issue | Term | Score | Why |
| --- | --- | --- | --- |
| C1 #10 | Business value | 4 | First step of the current objective (book clubs), and it lets users group books by topic. |
| | Urgency | 4 | It is the next step in `kb/ACTIVE.md`, and C2 waits for it. |
| | Risk reduction | 2 | Reduces no risk. It changes the stored format, made safe by a default for `tags`. |
| | Effort | 2 (M) | Model, store, two commands and two test files. |
| S5 #8 | Business value | 3 | Today a book added by mistake stays forever unless you edit the JSON by hand. |
| | Urgency | 2 | There is a manual workaround and nothing waits for it. |
| | Risk reduction | 1 | Adds a destructive operation, guarded by `--yes`, and removes no existing risk. |
| | Effort | 1 (S) | One new command and one store method. |
| C2 #11 | Business value | 2 | Users see no change. |
| | Urgency | 2 | It matters before the next format change after C1, for example whatever S7 becomes. |
| | Risk reduction | 5 | An older `shelf` can no longer misread or overwrite a newer file, and a test pins the stored fields of each version. |
| | Effort | 2 (M) | Load, save, migration, a new error and fixtures. |

C1 scores (4 + 4 + 2) / 2 = 5.0, S5 (3 + 2 + 1) / 1 = 6.0 and C2 (2 + 2 + 5) / 2 = 4.5.

## Export

**Issues:** S4 [#7](https://github.com/PabloMonzonToca/shelf/issues/7).

**Files it owns:** `shelf/commands/export.py` (new), `tests/test_export.py` (new).

**Merge constraints:**

- No required order.
- Write the CSV column list by hand. Don't derive it from `Book.to_dict()` or the dataclass fields: after C1 that would add a `tags` column, which S4 and C1 both rule out.
- Read books with `Store.load()`, never by parsing the file directly: C2 changes the file's top level.

**Priority: (3 + 1 + 1) / 1 = 5.0**

| Term | Score | Why |
| --- | --- | --- |
| Business value | 3 | Moves the list into spreadsheets and documents, for example to share it with a book club. |
| Urgency | 1 | Nothing waits for it, and in the meantime the JSON file can be read. |
| Risk reduction | 1 | A read-only command that removes no existing risk. |
| Effort | 1 (S) | One new command and its tests. |

## Files no track owns

- `scripts/min_tests.txt`: every pull request raises it. Right before merging, rebase on `main`, run `./test` and set the file to the `Ran N tests` count. Resolve a conflict here with that rule, never by picking one side.
- `kb/ACTIVE.md`: each track edits only its own row. If two edits conflict, keep both rows.
- Everything else (`shelf/cli.py`, the other commands, `tests/test_search.py`, `tests/test_stats.py`, `docs/`, `README.md`, `AGENTS.md`, `ISSUES.md`, `kb/decisions/`, this file): no track edits these. A change any of them needs goes in its own pull request.

## Not a track

- S7 [#12](https://github.com/PabloMonzonToca/shelf/issues/12) isn't ready by design: before any code it needs questions, options and a person's decision. Whatever it becomes will probably change the file format, so it would go after C2.
