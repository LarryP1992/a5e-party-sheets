# 0004 — Rules enforcement: caps block, penalties warn, one checker on the server

**Status:** accepted · **Date:** 2026-11-28 · **Amends:** [0003](0003-character-write-model-store-choices-derive-numbers.md) (the `override` table) · **Amended by:** [0006](0006-golden-tests-adventurers-guide-only-answer-key.md) (golden tests)

## Context

The site is the party's live character sheet, so it has to say which choices and actions are legal. Two facts about the content limit what can be checked automatically:

- **Prerequisites are free text.** All 1,024 of them; Foundry only displays them. A conservative parser fully reads 70% of them, and 83% of the Adventurer's Guide's.
- **Many features are prose only.** 38% of A5E features (44% of the party's) have no structured mechanics.

The pack grants also disagree with the book in a few places (Ranger Knacks Known, Berserker Rages at 15th). ADR 0003 already narrowed Override to a standing GM ruling.

## Decision

- **Caps block, penalties warn.**
  - **Rule block.** A rule with nothing to compute is refused until the action is made legal or a GM Override excuses it. This covers illegal Build choices, a surplus of picks, a fourth attuned item, and one prepared spell too many. The attunement and preparation caps offer a swap list.
  - **Rule warning.** A rule that carries a penalty (armor without proficiency, a heavy load) never blocks. The engine applies the penalty and the Sheet shows it.
- **Counts.**
  - **Surplus and shortfall.** A surplus blocks. A shortfall is allowed and shown as Picks owed.
  - **What counts.** Only grantless picks (counted against the progression table) and Working-list preparations count against a limit. Spells added by a grant never count, and `always_prepared` stays on.
- **Caster kind is derived from the casting source's content.**
  - **Spells Known count:** spells are Build choices.
  - **Preparation formula:** the prepared count is capped.
  - **Both:** the casting source does both, as the wizard does.
  - **Prep formula without Spells Known:** the caster gets a Working list of any size from the class list. Its `spellbook_spell` rows have no granting choice or step.
- **A grant's own options are legal by construction.** Class spell lists and maneuver traditions apply only to grantless picks. An exception carried by an item is written as content (a grant or effect), not as an Override.
- **Prerequisites.**
  - **Seeded content.** Each prerequisite is parsed at seed time into Prerequisite clauses: an all-of list with one level of any-of groups. Parsed clauses block. Unparsed clauses are shown for the GM to judge and are listed in the seed report.
  - **Homebrew.** It uses the same clause shape, plus an "Other (GM judges)" clause, and behaves and displays exactly like official content.
- **The Adventurer's Guide is the authority.** The order is book, then pack text, then pack grants, then Foundry behaviour. Disagreements are fixed as site-owned correction rows that cite the book. They are never applied as edits to fetched pack content, and they stay *unconfirmed* until someone checks them against the book.
- **Override (amends 0003).**
  - **Who:** only the GM creates them.
  - **Kinds:** `set_number`, `adjust_number`, `excuse_choice`.
  - **Columns:** `target_key` comes from the engine's fixed list of outputs. `value` is `numeric`. `build_choice_id` cascades. `content_id` marks a stand-in for a prose-only feature. `reason` is required. Also `created_by_user_id`, `created_at`, `updated_at`.
  - **Order:** Overrides apply last. Adjustments add first, then a set wins.
  - **Clearing:** clearing deletes the row, and `change_log` keeps the history.
  - **Lifetime:** an Override lives as long as its parent. It cascades with its choice, goes dormant while its feature is outside the active build, and otherwise stands until cleared.
- **Rules drift is grandfathered.** The site never changes a stored choice on its own. The build is re-checked on every load, and a choice that is now illegal still counts but carries a Rule warning. Fixing it is deliberate: Revise a choice, or a GM Override. A correction that adds entitlements shows up as Picks owed.
- **Re-checking on edits.** Revise a choice re-checks the whole build, and every later choice it breaks must be fixed in the same transaction. Reactivating a rolled-back level unselects any kept choice that is now illegal and shows the reason.
- **One checker, on the server.** The database enforces structure only. The rules engine's single checker runs on every write. The UI calls the same checker to filter options and never decides legality on its own.

## Alternatives considered

- **Block everything** (including armor and encumbrance): wrong for A5E, where these are legal with a penalty, and miserable at the table.
- **Warn on everything:** a cap with no penalty would just leave the Sheet showing a wrong number.
- **Hand-encode every prerequisite, or leave them all advisory:** the first is too much work for 1,024 strings; the second throws away the 70% a parser reads for free.
- **Overrides for item exceptions:** that would duplicate content's own grant and effect model, and the exception would only apply to one character.
- **Auto-fix choices when content changes:** numbers would change between sessions with nobody knowing why.
- **Edit the fetched pack data to fix it:** that would be lost on every re-seed and would hide the deviation from the book.

## Consequences

- **The engine's interface.** It exposes a fixed list of output keys (for `target_key`) and a checker that returns blocks, warnings and Picks owed with their reasons.
- **The content library.** It holds Prerequisite clauses, correction rows with book citations, and a seed report of unparsed clauses.
- **Golden tests.** "Book over Foundry" counts as an explained difference. The level-9 Ranger is expected to show one more knack than its Foundry export until the book is checked.
