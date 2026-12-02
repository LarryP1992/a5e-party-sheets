# 0005 — Rules engine: a pure module, three entry points, one cell per number

**Status:** accepted · **Date:** 2026-11-29 · **Builds on:** [0003](0003-character-write-model-store-choices-derive-numbers.md) (what the engine reads), [0004](0004-rules-enforcement-caps-block-penalties-warn.md) (what the checker must return) · **Amended by:** [0006](0006-golden-tests-adventurers-guide-only-answer-key.md) (no Foundry defect list)

## Context

ADR 0003 stores choices and derives every number, so the rules engine runs on every Sheet load. ADR 0004 requires one checker that runs on the server for every write, a fixed list of output keys for Overrides, and Overrides applied last. Foundry's own pipeline is a poor model to copy. Its fixed phases (base data, then "initial" effects, grants, derivation, "final" effects, then AC) mean an initial-phase effect can't see `@dex.mod`, a movement formula that mentions another speed needs a second pass, and a term it can't resolve silently becomes 0 (reference notes 01, 08, 09). The content is mostly regular: about 50 effect change keys, 7 modes and 3 custom handlers cover 96.8% of A5E's effect changes and all of the party's, and 13 `@`-terms cover 97.5% of formula uses (pack content format survey). 38% of features exist only as prose. The book is the final authority (ADR 0004).

## Decision

- **A pure module with three entry points.** `src/lib/rules/` is plain TypeScript with no server-only imports: no database, clock or network inside.
  - `evaluate(input)` returns every Sheet value with its breakdown, plus findings: Rule blocks, Rule warnings, Picks owed and Not automated.
  - `optionsFor(input, slot)` returns the legal and illegal options for one grant or grantless pick, each with a reason.
  - `rest(input, 'short' | 'long')` returns a preview of what the rest restores and its prompts (supply, fatigue, strife). The player confirms it and the shell saves it.
  - **Checking a write** means evaluating the changed input. The write is refused only if it adds a *new* Rule block, so grandfathered drift never blocks unrelated edits.
- **Functional core, imperative shell.** A loader gathers the active build (through the active-only views), play state, Active effects, Overrides and every content document they reference, following references until nothing new turns up. It then calls the engine with one plain object. An id the engine meets that is not in the input is a loud error.
- **Where it runs: server only at launch, no cache.** Being pure lets the browser run it later; ticket 11 decides that. Every load recomputes. The engine never holds the whole library, only one character's content.
- **One cell per output key.** Every output key is a cell, computed lazily in dependency order and remembered for the rest of the run, as a spreadsheet would. A change's formula may read any other cell. A dependency cycle is an error naming its keys.
  - **Order within a cell:** base → add/subtract → multiply → upgrade/downgrade → effect override → Rule penalties → GM Override adjust → GM Override set. Halving applies to the total, not before bonuses.
  - **Keys are the site's own dotted names**, built from fixed vocabularies: `ability.str.score`/`.mod`, `save.str`, `skill.athletics`/`.passive`, `ac`, `hp.max`, `initiative`, `prof`, `speed.walk`, `sense.darkvision`, `maneuver.dc`, `spellcasting.<spellbook>.dc`/`.attack`, `slot.<1–9>.max`, `exertion.max`, `hit_dice.<die>.max`, `resource.<slug>.max`, `attack.<id>.hit`/`.damage`. This is the fixed list ADR 0004's `override.target_key` draws from, and every key can be overridden. Per-item keys use stable ids.
  - **Breakdowns always:** every value is `{ value, parts: [{ label, amount, source }] }`. `source` names the content, Active effect or Override responsible.
- **Formulas.** A small recursive-descent parser written for this project, never `eval` and never a general math library. It handles numbers, `@`-terms, `+ − × ÷`, parentheses, `min max floor ceil round sign`, computed dice counts `(expr)dN`, `[flavor]` labels and `kh`/`r`/`x`. Dice stay symbolic. Strings are parsed while computing, each tree remembered. An **alias table** maps Foundry `@`-terms, old paths and misspellings onto cells (`@dex.mod` → `ability.dex.mod`, `@movement.walk.distance` → `speed.walk`, `@details.level` → `@level`, `@finnese` → `@finesse`). The seed step runs the same parser over all content and lists failures in the seed report. An unknown term makes its change **Not automated**, never 0.
- **Effects.** Launch supports the ~50 change keys, 7 modes, 3 custom handlers and 4 path aliases from the survey. `@token.light.*` is dropped on purpose (there are no tokens). Any other change is shown on the Sheet as **Not automated**, as prose-only features are. An `active_effect` row points at its content and effect; the engine reads the changes from content. Only a GM boon, which has no content, carries its own changes, written in the same change shape. The shell's "Use" action creates rows; the engine only reads them.
- **Conditions are site-owned content.** Rows for the 30 named conditions (Foundry's generic placeholders dropped), their changes written in the change shape and checked against the book. A multi-level condition's level lives on its `active_effect` row and every level up to it applies. "Implies" rules (stunned → incapacitated) are data. Rules without a number show as text.
- **Roll-time numbers are shown without rolling.** To-hit as a bonus, damage as a dice expression with typed extra damage listed separately, and save DCs as numbers. Situational bonuses (Foundry's `default: false`, target-dependent), expertise dice, advantage or disadvantage, cantrip scaling at the character's level and upcasting are shown as notes. A prompt whose DC evaluates to 0 is Not automated. Formulas come out as **structured dice expressions**, not display strings, so a later `roll(formula, randomSource)` can be added beside the other entry points without a rewrite.
- **Book over Foundry, and a list of Foundry defects.** Where Foundry computes against the book, the engine follows the book. `src/lib/rules/foundry-defects.ts` lists each case as a typed entry: a code, a citation (book or reference note) and the output keys whose exported values it explains. Golden tests import it. The first entries:
  - `@resource.<slug>` returns remaining uses, not the maximum.
  - Archetype resources scale with the archetype's class level, not always level 1.
  - `permanent`-typed effects (28) apply as passive, each verified.
  - Initiative and death-save roll modes and initiative expertise dice apply.
  - `tools`/`weapons` trait grants give their proficiencies.
  - A damage bonus's attack-type filter is respected.
  - Third-caster slots follow the book's table, not ×0.33.
  - Container weight is counted once.
  - An ability bonus that `requiresProficiency` checks the matching proficiency.
- **Play state stores what is used; the engine derives what remains.** Damage taken, uses spent, slots spent and hit dice spent are stored. Remaining = max − used, so a higher maximum (level-up, Aid) raises current values as the rules intend. Temp HP is a plain stored value. The rest of play-state storage is ticket 11's.

## Alternatives considered

- **One entry point, evaluated once per candidate option:** hundreds of runs to filter a spell list, and the option reasons would have to be inferred from diffs.
- **Many exported functions (`computeAC`, `checkPrerequisites`, …):** a shallow module; every caller must know the order of operations.
- **A fixed pipeline of phases, as Foundry has:** keeps Foundry's ordering bugs and needs second passes; the cell model computes the order instead.
- **The engine fetching content as it goes:** hides database calls inside "pure" code and makes tests need a fake database.
- **Caching results by version:** saves microseconds of arithmetic; the cost is the loader's queries, which a cache does not avoid cleanly.
- **Breakdowns on request:** a second "explain" path would drift from the real computation.
- **A general math library, or parsing at seed time and storing trees:** libraries don't keep dice symbolic; stored trees add a storage decision for the content library with no gain at this scale.
- **Foundry's paths as output keys:** they carry Foundry's storage quirks (`check.mod` vs `deterministicBonus`).
- **Ignoring or zeroing unsupported changes:** silent wrong numbers at the table.
- **Copying changes onto applied effects:** a content fix would not reach effects already applied.
- **Seeding conditions from Foundry's config:** many of its keys are stale and its multi-level automation never runs.
- **Matching Foundry so golden tests pass:** contradicts the book as the final authority.
- **Storing current values in play state:** a level-up or Aid would leave them stale.

## Consequences

- **Tests.** The engine is tested with plain-object fixtures, no database. A golden mismatch must name a Foundry defect or it fails. Cycles, set-vs-adjust Override order and Not automated paths need unit tests.
- **The content library.** It holds the site-owned condition rows. The seed report also lists formulas the parser rejects and terms the alias table does not resolve.
- **Concurrent edits.** Play state stores used amounts; Active effects reference content.
- **The Sheet.** It needs a Not automated label for prose-only features and unsupported changes, plus breakdown display for every number.
- **Dice rolling** is the first add-on, required for project completion. The engine's structured dice expressions are its seam.
