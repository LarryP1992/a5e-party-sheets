# 0006 — Testing the rules math: the Adventurer's Guide is the only answer key

**Status:** accepted · **Date:** 2026-12-01 · **Amends:** [0004](0004-rules-enforcement-caps-block-penalties-warn.md) (golden tests), [0005](0005-rules-engine-pure-module-one-cell-per-number.md) (the Foundry defect list)

## Context

ADRs 0004 and 0005 treated the five 2026-11-27 enriched Foundry exports as the golden-test answer key: a mismatch had to name an entry in `src/lib/rules/foundry-defects.ts` or fail. That makes Foundry's calculations the baseline the site is measured against, and every Foundry error has to be found and argued away one by one. The book is already the final authority (ADR 0004), and the site exists to compute A5E from the core rules, not to reproduce another program's code. The exports also show only level 9, so they could never check levels 1–8 or anything above 9, and they hold real player data that cannot be committed to this public repo.

## Decision

- **The Adventurer's Guide (v2a) is the only answer key. Foundry's numbers appear in no test.** Every expected value is worked out by hand from the book while writing the test, checked separately against the book, and cited at the rule-group level (section and page).
- **No Foundry defect list.** `foundry-defects.ts` is not created. The behaviors ADR 0005 listed under it (`@resource` maximums, archetype resources at class level, `permanent` effects as passive, initiative and death-save roll modes, trait grants, damage attack-type filters, third-caster slots, container weight, `requiresProficiency`) remain engine behavior, each covered by an ordinary unit test citing the book.
- **Corrections stay.** ADR 0004's site-owned correction rows still fix *pack content* against the book; the engine reads that content.
- **Golden builds.** Five representative characters, one per party class (Berserker, Druid, Herald, Ranger, Sorcerer), each built from level 1 to 9 with choices picked to exercise the most rules. They are not the players' characters. Each is committed as `build.json` (content ids and choices) plus expected values for every level, keyed by output key. A Zod schema admits only numbers, ids, enums and labels, never free text, and CI runs it.
- **Levels 1–20 for the party's classes.** At launch:
  - **Progression tables:** table-driven tests, levels 1–20, the five classes and their archetypes (proficiency bonus, slots, `progression_step` breakpoints, resource maximums), citing the book.
  - **Content sweep:** every spell, maneuver, tradition, feat and item in the enabled library, plus the party's own heritage, culture, background and destiny picks, must evaluate to a value with a breakdown or report Not automated; never a crash, `NaN` or a silent 0. Feats with unmet prerequisites are swept as if excused by the GM.
  - **Property tests** (`fast-check`): random legal single-class builds of the five classes, levels 1–20, generated through `optionsFor`, checked against invariants (no engine errors, no Picks owed when complete, proficiency and slots match the tables, max HP ≥ level, roll back then redo gives an identical Sheet).
- **Test levels.** Unit tests at `evaluate`, `optionsFor`, `rest`, the formula parser and `can(user, action, character)`. Integration tests on Docker Postgres, each in a rolled-back transaction: build, roll back and redo; idempotent seed; migrations from empty; the loader producing a golden `build.json`'s engine input. Three Playwright paths: create, level up and roll back; live play state across two browsers; the first path at a phone viewport.
- **CI.** Every push: lint, type check, unit, golden, the fixture schema check and integration tests. Pull requests to main and main itself: Playwright. No nightly run at launch.
- **Test-first** for the engine, the parser, the permission matrix and roll back/redo; not for layout, CSS or components.

## Alternatives considered

- **Foundry exports as the answer key with a defect list (ADRs 0004/0005):** measures the site against Foundry's code, covers level 9 only, and needs real player data scrubbed for a public repo.
- **The party's real builds as golden inputs:** waits on five players and brings player data back into the repo; representative builds can be chosen to cover more rules.
- **Golden builds to level 20 for every class at launch:** hundreds of hand-worked levels; tables, the sweep and property tests cover 10–20 more cheaply. Deferred to optional add-ons.
- **Golden tests run locally only:** CI would never check the rules math.

## Consequences

- **Launch criterion.** Launch is proven when all five Golden builds pass at every level 1–9, not when Sheets match the exports. The exports are untouched until the Foundry importer or content-import work.
- **Cost.** Every engine slice starts with hand-working its expected values from the book, so book work and code alternate.
- **Dependencies.** `fast-check` joins the dev dependencies.
- **Later.** Golden builds for levels 10–20, the same tests for the other eight classes, and multiclass property tests are optional add-ons.
