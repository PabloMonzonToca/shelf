# Active work

State as of 2026-11-30, checked with `gh issue list` and `gh pr list`.

## Current objective

Get shelf ready for book clubs ([S7, #12](https://github.com/PabloMonzonToca/shelf/issues/12)), starting with tags. C1 goes before C2 ([D-0001](decisions/D-0001-storage-change-order.md)).

## Next step

Start tracks A, B and C at the same time, one session each, with the kickoff prompts in [kb/kickoffs/](kickoffs/). B (C1, [#10](https://github.com/PabloMonzonToca/shelf/issues/10)) is the first link of the storage chain: C (C2) can't merge until C1 is in `main`.

## Active tracks

| Track | Issue | PR | State | Next gate |
| --- | --- | --- | --- | --- |
| [A: export and remove](tracks.md#a-export-and-remove), priority 5.5 | [#7](https://github.com/PabloMonzonToca/shelf/issues/7) (S4), then [#8](https://github.com/PabloMonzonToca/shelf/issues/8) (S5) | none yet | Not started. Kickoff: [a.md](kickoffs/a.md) | S4 PR open, tests and Stop hook pass |
| [B: tags](tracks.md#b-tags), priority 5.0 | [#10](https://github.com/PabloMonzonToca/shelf/issues/10) (C1) | none yet | Not started. Kickoff: [c1.md](kickoffs/c1.md) | PR open, tests and Stop hook pass |
| [C: file format version](tracks.md#c-file-format-version), priority 4.5 | [#11](https://github.com/PabloMonzonToca/shelf/issues/11) (C2) | none yet | Not started. Kickoff: [c2.md](kickoffs/c2.md). Starts with B; merges after C1 ([D-0001](decisions/D-0001-storage-change-order.md)) | Part without `tags` done with the suite green; then C1 merged |
| [CI on Python 3.10](tracks.md#ci-on-python-310), priority 10.0 | [#17](https://github.com/PabloMonzonToca/shelf/issues/17) | none yet | Ready, not in the current round. The suite already passes on 3.10.22 | Workflow PR open, green on 3.10 and the latest Python |
| Alignment: PRs, merges and issues agree | none | none | Ongoing | Review before each track's PR merges |

## Blockers

- C2 can't merge until C1 is merged. Since 2026-11-30 it starts in parallel: first everything that doesn't depend on `tags`, then, after C1 merges, a rebase and the `tags` part (`tags` in version 2, and a migration from version 1 that accepts files with and without `tags`). The «Coordinación» sections of [#10](https://github.com/PabloMonzonToca/shelf/issues/10) and [#11](https://github.com/PabloMonzonToca/shelf/issues/11) say the same.

## Links

- Practice IDs → GitHub numbers: [ISSUES.md](../ISSUES.md)
- Rules and definition of done: [AGENTS.md](../AGENTS.md)
- Decisions: [kb/decisions/](decisions/)
- Tracks, the files each one owns, merge order and priorities: [kb/tracks.md](tracks.md)
- Kickoff prompts for the current round: [kb/kickoffs/](kickoffs/)
- Track done: `python3 -m unittest` passes, the Stop hook passes, tag tests fail if the implementation is reverted, C1 merged so C2 can include `tags` in version 2.
