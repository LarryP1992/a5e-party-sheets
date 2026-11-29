# a5e-party-sheets

A learning project: the maintainer is a Salesforce developer learning web development. Explain the *why* and name the concept being learned; the maintainer writes the code unless they ask you to. Planning (tickets, the decision map) lives outside this repo; `docs/adr/` is the in-repo decision record.

## Direction

The site owns the A5E math: players add features and items and level up on the site, and every derived number (modifiers, AC, HP max, slots, resource maximums, attack and DC values) is computed here. Foundry VTT is not a data source for the running site; importing from Foundry may come later as an add-on.

That direction replaced a read-only viewer fed by Foundry uploads (retired 2026-11-28). ADR 0002 was written for the upload design and is superseded by ADR 0003 (`docs/adr/0003-character-write-model-store-choices-derive-numbers.md`): the database stores the player's choices and never a derived value.

## A5E rules math

- **Specification:** `docs/reference/a5e-system-1.5.3/`. Read its README first, then the note for the value in question; go to the source clone (`~/Developer/FoundryVTT-Level-Up-Official`, tag 1.5.3, read-only) only for what the reference doesn't cover. Cite `file:line` when explaining how a value is calculated.
- **Expected answers:** the enriched exports in `exports/2026-11-27-a5e-1.5.3/` (`derived` holds Foundry's calculated numbers for five level-9 characters). When the site's result differs from Foundry's, find out which is right before changing code: Foundry has known defects, such as `getRollData().resource[slug]` evaluating a uses resource's max formula against empty roll data (`docs/reference/a5e-system-1.5.3/04-resources.md`).
- **Licensing:** `docs/reference/a5e-system-1.5.3/15-licensing.md` covers the system's code license and the A5E rules content licenses. Check it before copying system code or rules text into the site.

## Player data: `exports/` is local-only

`exports/` holds real players' Foundry exports. This repo is **public**, so that data reaches git, docs, issues or PRs only as mechanics:

- Refer to a sample by class and level ("the Herald 9 sample"), never by character name, and quote no player-written text.
- Stage files by explicit path. `git add -f` and `git clean -x` are off-limits here: the first gets past the ignore rule, and the second deletes the exports, which have no copy in git.
- Keep the `/exports/` line in `.gitignore` as it is.
- Committed test data is anonymized and lives in `fixtures/`.

Layout: `exports/<YYYY-MM-DD>-a5e-<system version>/<Character>/`, each with a raw export (`*fvtt-Actor-*.json`); the 2026-11-27 set also has an enriched export (`enriched-<Character>.json`, shaped `{ source, derived, meta }`). Read `derived`, not `source`, for calculated values: `source` holds rule inputs, such as an ability's base score before bonuses.

## Retired prototypes

The `prototype/enriched-export` branch (the Foundry export macro and its diff script) is history: it is never merged into `main`, and new work does not build on it.
