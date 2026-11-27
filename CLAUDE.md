# a5e-party-sheets

A learning project: the maintainer is a Salesforce developer learning web development. Explain the *why* and name the concept being learned; the maintainer writes the code unless they ask you to. Planning (tickets, the decision map) lives outside this repo; `docs/adr/` is the in-repo decision record.

## Player data: `exports/` is local-only

`exports/` holds real players' Foundry exports. This repo is **public**, so that data reaches git, docs, issues or PRs only as mechanics:

- Refer to a sample by class and level ("the Herald 9 sample"), never by character name, and quote no player-written text.
- Stage files by explicit path. `git add -f` and `git clean -x` are off-limits here: the first gets past the ignore rule, and the second deletes the exports, which have no copy in git.
- Keep the `/exports/` line in `.gitignore` as it is.
- Committed test data is anonymized and lives in `fixtures/`.

Layout: `exports/<YYYY-MM-DD>-a5e-<system version>/<Character>/`, each with one raw (`*fvtt-Actor-*.json`) and one enriched (`enriched-<Character>.json`, shaped `{ source, derived, meta }`) export. Use the newest dated folder; older ones are history.

## A5E system

The live world runs **A5E 1.5.3** on Foundry v14. Questions about A5E data shapes, derived values, formulas or `getRollData()`: read `docs/reference/a5e-system-1.5.3/README.md` first, then go to the source clone (`~/Developer/FoundryVTT-Level-Up-Official`, tag 1.5.3, read-only) only for what the reference doesn't cover. When an export's `meta.systemVersion` differs from 1.5.3, treat the reference as possibly stale and say so.

Foundry's numbers are the source of truth: the export macro evaluates formulas with the system's own functions, and the site reads results rather than re-deriving A5E math.

## Prototypes

The `prototype/enriched-export` branch holds `prototypes/foundry-macro.js` (the enriched export macro) and `prototypes/diff-enriched.mjs` (raw vs enriched diff). That branch is never merged into `main`.
