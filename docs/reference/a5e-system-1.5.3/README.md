# A5E system reference (1.5.3)

A reference library on the source of the Level Up: Advanced 5th Edition (A5E) system for Foundry VTT. Development sessions on this project read these notes instead of the system repo. Every claim cites `file:line` in that repo at the pinned version.

## Version pin

| | |
|---|---|
| Repo | `Pjb518/FoundryVTT-Level-Up-Official` (local read-only clone) |
| Tag | `1.5.3` |
| Commit | `140fbef3ed793bb0fd0898b7e5779de4fa9d49ab` (2026-11-17) |
| Foundry | v14 only: `compatibility` minimum, verified and maximum are all `14` (`public/system.json:336-339`) |
| Sample data | `exports/2026-11-27-a5e-1.5.3/`, five level-9 single-class characters (Druid, Sorcerer, Herald, Ranger, Berserker) exported from a live 1.5.3 world. Local only, never committed. |

**Version-string quirk.** At the 1.5.3 tag, `public/system.json:5` and `package.json:3` both still say `"version": "1.5.2"`, but the samples' `meta.systemVersion` reads `1.5.3`. The source doesn't show how the released manifest gets 1.5.3 (presumably the release process bumps it). Trust the tag, not the in-repo version field.

## Conventions used in every note

- **Citations** are `path:line` or `path:start-end`, relative to the A5E repo root (`src/documents/actor/actor.svelte.ts:537`). A bare `:N` after a full citation means the same file.
- **"Foundry core behavior, not in this source"** marks anything that depends on Foundry itself (e.g. `Roll` evaluation, `DataModel` cleaning, document lifecycle hooks). The A5E repo has no Foundry source, so those parts are reasoned from how A5E calls core, not read. Most notes give a console check to settle them in a live world.
- **"Not determinable from source"** means the question can't be settled by reading the code.
- **Samples** are named by class and level only ("the Herald 9 sample"). They hold real player data, so no note quotes names, IDs or player-written text.
- Each note starts with a one-line scope and the tag it was read at. Most end with "Checked against samples" (what was recomputed from sample data and whether it matched) and "Open questions / not determinable from source".

## The notes

| # | Note | What it covers |
|---|---|---|
| 01 | [Orientation](01-orientation.md) | Repo layout, path aliases, boot sequence (init/setup/ready), and the exact order in which a character's data is prepared, items included |
| 02 | [Character actor schema](02-character-actor-schema.md) | Every `system` field on a character: type, default, stored vs derived vs runtime-only, and which code writes it |
| 03 | [Item schemas](03-item-schemas.md) | Every item subtype's `system` schema, plus the shared action, roll, prompt, consumer, target, range, area and uses structures |
| 04 | [Resources](04-resources.md) | Actor `system.resources`, uses vs dice resources, the retired class-item resource table, resource grants, consumption, recovery, migration 027, and the Herald open case |
| 05 | [Grants and bonuses](05-grants-and-bonuses.md) | Every grant type, apply/undo (and which writes persist), every bonus type, how bonuses combine, and the exact context-matching rules |
| 06 | [Derived calculations](06-derived-calculations.md) | Every number computed during prep: formula, inputs, method, prep step, rounding, edge cases, with sample recomputation |
| 07 | [Roll-time math](07-roll-time-math.md) | How attack, damage, healing, d20 check, save, prompt DC, crit and roll-override formulas are built at roll time, plus the no-roll helpers a macro can call |
| 08 | [getRollData](08-getrolldata.md) | Every key actor and item `getRollData()` return, how `@`-terms resolve, what a missing term becomes, and the Herald open case |
| 09 | [Active effects](09-active-effects.md) | Valid change keys, change modes, which effects apply, application order vs derivation, conditions as effects |
| 10 | [Config tables](10-config-tables.md) | Every `CONFIG.A5E` key, how labels are localized, and the exact numeric tables (slots, spell points, progressions, class configs) |
| 11 | [Rich-text enrichers](11-rich-text-enrichers.md) | A5E's custom enrichers and the Foundry core syntaxes content relies on, how common each is, and how to render each one as static HTML |
| 12 | [Migrations and prior-survey check](12-migrations-and-prior-survey.md) | How migrations run and what they upgrade (and don't), then a claim-by-claim re-check of the earlier 1.2.15 survey |
| 13 | [Public API](13-public-api.md) | `game.a5e`, hooks fired and listened to, sockets, macros, settings, and which document methods a read-only macro may call |
| 14 | [Compendium packs](14-compendium-packs.md) | The system's packs, their JSON sources and build, mapping `Compendium.a5e.*` UUIDs to source files, content gating |
| 15 | [Licensing](15-licensing.md) | MIT (code) vs OGL 1.0a (game content), and what a public site may reuse, with what attribution |

## If you need X, read Y

| If you need… | Read |
|---|---|
| Where some code lives, or which step of data prep a value exists at | [01](01-orientation.md) |
| Whether an actor field is saved or recomputed, and what writes it | [02](02-character-actor-schema.md) |
| An item's fields, or the shape of an action, roll, prompt or consumer | [03](03-item-schemas.md) |
| A class feature's uses or dice pool (`@resource.<slug>`), or how it recovers on rest | [04](04-resources.md) |
| Why an actor has a bonus, proficiency or feature, or which bonus applies to which roll | [05](05-grants-and-bonuses.md) |
| To re-implement a sheet number exactly (prof, mods, saves, skills, passives, AC, HP, hit dice, initiative, movement, senses, slots/points, spell DC, maneuver DC, exertion, favor, attunement, carrying capacity) | [06](06-derived-calculations.md) |
| A to-hit bonus, damage formula, crit rule or save DC as rolled | [07](07-roll-time-math.md) |
| To evaluate a formula in a macro without rolling | [07](07-roll-time-math.md) for the helpers and the recipe, [08](08-getrolldata.md) for the roll data passed in, [13](13-public-api.md) for what's safe to call |
| What an `@`-term in a formula resolves to, or why one is empty | [08](08-getrolldata.md) |
| Whether an active effect can change a derived number | [09](09-active-effects.md) |
| A display label for a stored key, or a slot/spell-point table | [10](10-config-tables.md) |
| To render description HTML (`@UUID`, `[[/r …]]`, A5E enrichers) on a static site | [11](11-rich-text-enrichers.md), plus [14](14-compendium-packs.md) to resolve `@UUID` links |
| To handle an export from an older system version, or to check an old assumption | [12](12-migrations-and-prior-survey.md) |
| To know whether a method has side effects (DB write, chat, dice, dialog) | [13](13-public-api.md) |
| To trace an item back to its compendium source | [14](14-compendium-packs.md) |
| To know whether the site may show rules text, labels or icons, and with what attribution | [15](15-licensing.md) |

## By consumer

- **Read-only sheet site and ETL (reads enriched exports):** 02 and 03 for shapes, 10 for labels, 11 and 14 for description HTML and links, 12 for older exports, 15 before showing content.
- **Export macro (runs in Foundry, must call the system's own functions):** 01 for when values exist, 08 for roll data, 07 for no-roll evaluation, 13 for what is safe to call, 05 for which grant operations persist (never trigger those).
- **Re-implementing A5E math on the site:** 06 first, then 05 (bonus matching), 09 (effect order), 10 (tables), 07 (roll-time math), 04 (resources).

## Findings that cut across notes

- **`@classResources` is gone at 1.5.3.** Class resources are actor `system.resources` entries, exposed in roll data as `@resource.<slug>` (singular). Migration 027 rewrote stored formulas. See [08, open case](08-getrolldata.md#open-case-herald-9-classresources-undefined) and [04, open case](04-resources.md#open-case-herald-9-classresources-undefined).
- **Grant application writes to the database.** Apply and undo run from create/update/delete flows and persist. The "applied" record lives on the item, not on the actor's `system.grants`, which is pre-migration history. A read-only macro must not trigger these flows ([05](05-grants-and-bonuses.md)).
- **Dice count as 0 in prep-time numbers.** Formulas evaluated during prep go through `getDeterministicBonus`, and a dice term contributes 0. The Druid 9 sample's `1d4` skill bonus adds nothing to the skill or passive score ([06](06-derived-calculations.md)).
- **`abilities.<k>.mod` exists only because `getRollData()` has a side effect.** Nothing assigns it during prep. `getRollData()` overwrites `system.abilities` entries in place with copies that carry `mod`, and favor max (`cha.mod`) relies on that ([06](06-derived-calculations.md), [07](07-roll-time-math.md), [08](08-getrolldata.md)).
- **Some sheet numbers exist only at roll time.** Initiative, the spell attack bonus and every save-prompt DC are computed when rolled. On the prepared item, a prompt's `dc` is 0. The export macro has to compute them with the system's helpers ([07](07-roll-time-math.md) §9).
- **Skill numbers exclude the ability modifier.** A skill's `deterministicBonus` leaves it out, and the sheet adds `check.mod` separately ([06](06-derived-calculations.md)).
- **An empty context target list means different things for different bonus types.** For attacks, abilities, skills, movement and senses it matches nothing; for damage, healing and initiative it matches everything ([05](05-grants-and-bonuses.md)).
- **Spell-slot rounding differs between single class and multiclass.** A single class rounds up and a multiclass rounds down. The third-caster multiplier is the literal `0.33`, and a multiclass total of 0 throws during prep ([06](06-derived-calculations.md), [10](10-config-tables.md)).
- **Shipped compendium data has quirks the site will see.** The Ranger class has `casterType: 'none'`, so prep gives it no slots. 26 save prompts are `custom` with an empty bonus, so their DC is 0 (e.g. Charm Monster). A few pack formulas still use `@classResources` or terms that resolve to nothing ([07](07-roll-time-math.md), [08](08-getrolldata.md), [14](14-compendium-packs.md)).
- **Migration 027 duplicated resource grants.** Every sample class and archetype item carries each resource grant exactly 9 times. 027's grant builder isn't idempotent: each run adds another copy. Prep collapses the copies by slug, and the ETL should dedupe on `config.slug`. Why it ran nine times is not determinable from source. One plausible cause is that the world first-run check keeps finding no stored `a5e.worldSchemaVersion` and re-runs migrations 023–027 on each GM load. Check that setting in the live world ([12](12-migrations-and-prior-survey.md), [04](04-resources.md)).
- **Labels:** at `i18nInit` the runtime `CONFIG.A5E` maps are overwritten in place with English text, so an external site should read the source config keys plus a flattened `public/lang/en.json` ([10](10-config-tables.md)). Features store their class in the deprecated `classes` field, never `class` ([03](03-item-schemas.md)).
- **Suspected but not confirmed in Foundry:** at roll time, damage bonuses filtered by attack type appear to always compare against melee weapon attacks. Two notes found this independently by reading the code ([05](05-grants-and-bonuses.md), [07](07-roll-time-math.md)).

## Refreshing for a new system version

1. The clone stays read-only at the pinned tag, so ask the maintainer before fetching the new tag. Then read it with `git show <tag>:<path>` (or in a separate copy) without moving the pinned checkout.
2. Copy this folder to `a5e-system-<new version>/` and update the pin above.
3. Re-check citations mechanically (each `path:line` must exist), then re-verify each note's claims. Start with 06, 07 and 08, which consumers 2 and 3 depend on most.
4. Diff `src/migration/migrations/` between tags. A new migration usually means a changed shape somewhere.
