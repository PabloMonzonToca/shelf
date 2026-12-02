# Active work

State as of 2026-11-30, after the first parallel round. `main` is at `c246f12`; checked with `gh issue list` and `gh pr list`.

## Current objective

Get shelf ready for book clubs ([S7, #12](https://github.com/PabloMonzonToca/shelf/issues/12)). Tags (C1) and the versioned file format (C2) are now in `main`, in that order ([D-0001](decisions/D-0001-storage-change-order.md)).

## Next step

No track is running. Two pieces of work are open; which one goes first is a person's call:

- **S7, [#12](https://github.com/PabloMonzonToca/shelf/issues/12).** Its acceptance criteria ask, before any code, for the open questions and two or three options in a comment on the issue, and for a person to choose one.
- **CI on Python 3.10, [#17](https://github.com/PabloMonzonToca/shelf/issues/17).** Ready, priority 10.0 in [kb/tracks.md](tracks.md#ci-on-python-310). The suite passes on 3.10 (77 tests, 2026-11-30).

## Tracks

| Track | Issue | PR | State | Next gate |
| --- | --- | --- | --- | --- |
| [A: export and remove](tracks.md#a-export-and-remove) | [#7](https://github.com/PabloMonzonToca/shelf/issues/7) (S4), [#8](https://github.com/PabloMonzonToca/shelf/issues/8) (S5) | [#22](https://github.com/PabloMonzonToca/shelf/pull/22), [#23](https://github.com/PabloMonzonToca/shelf/pull/23) | Done: merged 2026-11-30, issues closed | none |
| [B: tags](tracks.md#b-tags) | [#10](https://github.com/PabloMonzonToca/shelf/issues/10) (C1) | [#24](https://github.com/PabloMonzonToca/shelf/pull/24) | Done: merged 2026-11-30, issue closed | none |
| [C: file format version](tracks.md#c-file-format-version) | [#11](https://github.com/PabloMonzonToca/shelf/issues/11) (C2) | [#25](https://github.com/PabloMonzonToca/shelf/pull/25), kickoff update [#26](https://github.com/PabloMonzonToca/shelf/pull/26) | Done: merged 2026-11-30 after C1, issue closed | none |
| [CI on Python 3.10](tracks.md#ci-on-python-310), priority 10.0 | [#17](https://github.com/PabloMonzonToca/shelf/issues/17) | none yet | Ready, not started | Workflow PR open, green on 3.10 and the latest Python |
| Alignment: PRs, merges and issues agree | none | none | Ongoing | Review before each track's PR merges |

## Blockers

None.

## Left open by the round

These were found during the round and are neither decided nor fixed. None has an issue yet.

- **C2, file shapes the 2026-11-30 rules don't cover.**
  - A version 2 file whose `books` isn't a list: `{}` loads as an empty shelf, and `"x"` ends in a traceback.
  - An invalid book record, which ends in a `TypeError` traceback.

  Both are listed under "Not verified" in #25. Now [#28](https://github.com/PabloMonzonToca/shelf/issues/28), with a pull request open for review (2026-12-02).
- **`shelf/cli.py:32-36` only catches `ShelfError`,** so any other unexpected error ends in a traceback. This predates C2.
- **`docs/architecture.md:31-32` is out of date.** It lists which commands modify the shelf and which don't, but leaves out `export`, `remove` and `stats`.
- **The Markdown export only escapes `|`.** A newline in a title or author breaks the table row. #7's criteria don't cover this case.

## Links

- Practice IDs → GitHub numbers: [ISSUES.md](../ISSUES.md)
- Rules and definition of done: [AGENTS.md](../AGENTS.md)
- Decisions: [kb/decisions/](decisions/)
- Tracks, the files each one owns, merge order and priorities: [kb/tracks.md](tracks.md)
- Kickoff prompts of the 2026-11-30 round: [kb/kickoffs/](kickoffs/)
