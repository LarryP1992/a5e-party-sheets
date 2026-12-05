# 0003 — Character write model: store choices, derive every number

**Status:** accepted · **Date:** 2026-11-28 · **Supersedes:** [0002](0002-hybrid-snapshot-with-insert-only-read-model.md) · **Amended by:** [0004](0004-rules-enforcement-caps-block-penalties-warn.md) (the `override` table), [0010](0010-play-state-commands-and-concurrent-edits.md) (play-state columns; one version counter)

## Context

Characters are now built on the site from level 1 and the site owns the rules math; there are no Foundry uploads to snapshot. A character must be creatable, levelled up, rolled back one level at a time with its choices offered again, revised after the fact, and every number on the Sheet must come from the A5E content plus what the player decided. The content's own provenance model (`system.grants`) already identifies every decision by a stable (item `_id`, grant id) pair.

## Decision

- **Store choices, never derived values.** No table holds AC, HP max, slot maximums, modifiers, proficiency bonus, character level or class level. The rules engine recomputes the Sheet from content + Build choices + play state + Overrides on every load.
- **A build is an ordered list of Build steps.** `build_step` holds one Creation step (`step_number` 0) and one Level step per level (1–20). The step number is the character level; a Level step records the class it advanced (`class_content_id`, so multiclassing fits) and its HP decision (`hp_method`, `hp_roll`). `UNIQUE (character_id, step_number)`.
- **Build choices answer grants.** `build_choice` rows point at the content that offered the grant (`source_content_id`, `grant_id`) with the pick in `selection jsonb`, validated by one Zod schema per grant type. Fixed grants get no row. A feat taken instead of an ASI lives in the ASI grant's row. Picks with no grant in the data (spells, cantrips and maneuvers known) use site-defined grant ids. Sub-choices cascade from their parent choice.
- **Roll back deactivates; it does not delete.** Only `build_step.active` carries the flag; choices, granted items and granted spells follow their step. The next level-up offers the inactive step's choices again: accepted choices are reactivated and re-validated, changed ones replaced, and declining deletes that step and every inactive step above it. The rules engine reads the build only through active-only views, so no query can forget the filter.
- **Revise a choice** replaces one choice on an active step and re-validates the whole build in a single all-or-nothing transaction.
- **Content is referenced, never copied.** Choices, inventory and spellbooks hold content ids (the pack `_id`, `text`). Version pinning is the content library's decision.
- **Owned things are junction rows.** `inventory_item` (Character × Content) and `spellbook_spell` (Spellbook × spell content) carry their own state (`equipped`, `attuned`, `prepared_state`). Rows a grant created point at the granting choice or step and are hidden or deleted with it.
- **Play is separate from the build.** `play_state` (one row per Character) and `active_effect` (spells such as Bless, conditions, temporary GM boons, linked to the caster for concentration) carry no history. `override` holds only standing GM rulings; item effects are computed from content.
- **Bookkeeping.** `character.version` increments on every write and drives live updates and stale-edit detection. An append-only `change_log` records build, Override and GM changes in the same transaction. `character_source` keeps Foundry identities for a future integration.
- **Conventions carried over from 0002:** bigint identity keys, singular snake_case names, `timestamptz` everywhere, foreign-key columns named for their target, `text` + CHECK for content vocabularies, Better Auth owning its tables (its user ids are `text`). 0002's snapshot and normalized read-model tables are dropped; the 2026-11-27 exports remain files used as the golden-test answer key.

## Alternatives considered

- **Store what each grant did, as Foundry does:** derived values written onto the character drift from the content and must be repaired; undoing a level means reversing side effects.
- **Hard-delete on roll back:** simpler queries, but loses the "use previous choices" re-level the players want.
- **An Active flag on every choice and item:** flags can disagree with their step; one flag on the step plus active-only views cannot.
- **One table per grant type:** 18 near-identical tables for data that is only ever read whole.

## Consequences

- Every Sheet load runs the rules engine; at five characters this is cheap, and it is what golden tests exercise.
- Counts that exist only in prose class tables (spells, cantrips and maneuvers known, maneuver degree) need hand-seeded progression data before the builder can enforce them.
- Concurrency rules (strict for build edits, forgiving for play-state deltas) and the exact play-state columns are decided by the concurrent-edits work, not here.
