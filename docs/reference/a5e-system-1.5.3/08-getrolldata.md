# 08 — getRollData

Scope: what actor and item `getRollData()` return, where each key comes from, and how `@`-terms in formulas resolve. Read at A5E tag `1.5.3` (commit `140fbef`).

Related notes: [01](01-orientation.md) covers the prepare lifecycle; [04](04-resources.md) covers resource models (`@resource.<slug>`); [06](06-derived-calculations.md) covers the derived values these keys expose; [07](07-roll-time-math.md) covers how a roll uses the resolved formula; [09](09-active-effects.md) covers `@original` and `@token.*` in effect values.

## Concept: roll data is a computed view, not stored data

`getRollData()` builds a plain object on **every call**. Nothing caches it and nothing saves it. Formulas such as `1d8 + @str.mod` are strings stored on documents, and each `@path` is looked up in this object when a `Roll` is built.

A Salesforce analogy: merge fields in an email template are resolved against the record at send time, and the result is never stored back. When something is missing from roll data, the cause is almost always one of two things. Either the key never existed (a renamed path), or the call came from inside data preparation before the value was computed.

Two consequences:

- **Prepare time vs call time.** The object reflects whatever prepared state exists *when it is called*. A5E calls `getRollData()` during preparation too. Examples: ability check and save bonuses (`src/documents/actor/actor.svelte.ts:907`), maneuver and spell DC (`src/documents/actor/actor.svelte.ts:925`, `src/documents/actor/actor.svelte.ts:943`), skills, movement, senses and AC (`src/documents/actor/actor.svelte.ts:1013-1364`), and HP (`src/utils/getHPComponents.ts:21-26`). Those calls happen before `prepareResources()` (`src/documents/actor/actor.svelte.ts:988`). At those moments, `resource` holds only the *stored* entries, without the values derived from grants. The order is in [01](01-orientation.md).
- **Shallow copies.** The top level is a fresh object. Nested objects are mostly the live prepared objects (details below).

## Actor `getRollData(item = null)`

Entry point: `src/documents/actor/actor.svelte.ts:2088-2096`.

1. `const data = { ...super.getRollData() }` (`src/documents/actor/actor.svelte.ts:2089`). `super` is Foundry core `Actor#getRollData`. It is believed to return the prepared `this.system`, but that is Foundry core behavior and not in this source. The spread copies the top-level keys only. For a character, those are the `system` keys you see in `derived.system` (`abilities`, `attributes`, `bonuses`, `classes`, `currency`, `details`, `grants`, `migrationData`, `proficiencies`, `resources`, `rolls`, `skills`, `source`, `spellBooks`, `spellResources`, `supply`, `traits`; the schema is in [02](02-character-actor-schema.md)). Each value is the **live** nested object.
2. Characters and NPCs then run `getCreatureRollData(data, item)` (`src/documents/actor/actor.svelte.ts:2092`, body `src/documents/actor/actor.svelte.ts:2103-2176`). Vehicles run `getVehicleRollData(data)` (`src/documents/actor/actor.svelte.ts:2093`, body `src/documents/actor/actor.svelte.ts:2221-2233`).
3. It returns `data`.

### Keys added or overwritten for creatures (`getCreatureRollData`)

Every key below is computed **at call time** from already-prepared data, in this order:

| Key | Value | Source | Copy semantics |
|---|---|---|---|
| `prof` | `system.attributes.prof \|\| 0` | `src/documents/actor/actor.svelte.ts:2110` | number |
| `abilities.<key>` | `{ ...ability, mod: ability.check.mod }` | `src/documents/actor/actor.svelte.ts:2113-2119` | `data.abilities` already exists from the spread, so `??=` keeps the **live** `system.abilities` object, and the per-ability copy is written **into it** (`src/documents/actor/actor.svelte.ts:2114-2115`). Each copy is shallow, so `check` and `save` stay live. |
| `<ability>` (top level: `str`, `dex`, `con`, `int`, `wis`, `cha`) | Same shape as above | `src/documents/actor/actor.svelte.ts:2116` | Another shallow copy |
| `skills.<key>` | The live skill object | `src/documents/actor/actor.svelte.ts:2122-2128` | Live (same reference) |
| `<skill>` (top level: `acr`, `ath`, …) | The live skill object | `src/documents/actor/actor.svelte.ts:2125` | Live |
| `finesse.mod` | `max(dex.mod, str.mod)`, using the check mods from above | `src/documents/actor/actor.svelte.ts:2130-2132` | number |
| `level` | `system.details.level` (characters only) | `src/documents/actor/actor.svelte.ts:2134` | Overwritten later for characters (`src/documents/actor/actor.svelte.ts:2196`) |
| `maneuverDC` | `system.attributes.maneuverDC` | `src/documents/actor/actor.svelte.ts:2136` | number |
| `item` | `item.getRollData()` when an item is passed | `src/documents/actor/actor.svelte.ts:2139-2141` | See [Item roll data](#item-getrolldata) |
| `spell.mod`, `spellcasting.mod`, `spellDC` | For a spell item whose `system.spellBook` resolves: `spellBook.stats.mod` and `.dc` | `src/documents/actor/actor.svelte.ts:2143-2150` | numbers |
| `spell.mod`, `spellcasting.mod`, `spellDC` (fallback) | If `spell` or `spellDC` is still falsy: `abilities[attributes.spellcasting \|\| 'int'].check.mod`, and `system.attributes.spellDC` | `src/documents/actor/actor.svelte.ts:2152-2157`, `src/documents/actor/actor.svelte.ts:2179-2184` | numbers. A spell book DC of 0 also falls into this branch. |
| `resource.<slug>` | `resource.getRollData() ?? '0'` for every entry of `system.resources` | `src/documents/actor/actor.svelte.ts:2160-2163` | Number or formula **string**, per type (see [04](04-resources.md#per-type-fields-and-behavior)) |
| `level` (characters) | `this.levels?.character ?? data.level ?? system.details.level` | `src/documents/actor/actor.svelte.ts:2196` (`getCharRollData`, `src/documents/actor/actor.svelte.ts:2191-2206`) | number |
| `classes.<classSlug>` (characters) | `cls.getRollData()?.actorTransfer ?? {}`, which is `{ level, hitDiceSize, hitDiceUsed }` | `src/documents/actor/actor.svelte.ts:2198-2203`, `src/documents/item/item.svelte.ts:1583-1591` | A new object. It **replaces** the spread's `classes` (`system.classes` = `{ startingClass }`, `src/dataModels/actor/CharacterDataModel.ts:114-116`), so `@classes.startingClass` is not available. |
| `target` | `target.getRollData()`, only when exactly one token is targeted and it is a different actor | `src/documents/actor/actor.svelte.ts:2169-2173` | A recursive call on the target actor. Foundry core supplies `game.user.targets`. |

The class map keys come from `actor.classes`, keyed by `cls.slug`, which is `system.slug` or the slugified name (`src/documents/actor/actor.svelte.ts:371-380`, `src/documents/item/item.svelte.ts:163-165`).

`classes.<slug>.level` is `item.classLevels`, which is `system.classLevels` for a class (`src/documents/item/item.svelte.ts:189-199`, `src/documents/item/item.svelte.ts:1585`).

**The only early return** is `if (targets.length !== 1) return data;` (`src/documents/actor/actor.svelte.ts:2170`). It comes after every other key, so it can only omit `target`.

**There is no `classResources` key** at 1.5.3 (see [Open case](#open-case-herald-9-classresources-undefined)). There is also no `rollData.attributes.prof` override. `@attributes.prof` works because `attributes` comes through the spread.

### Side effect: `system.abilities` is modified in place

Because `data.abilities` is the live `system.abilities` (assuming core returns `this.system` by reference), each call **replaces** `system.abilities.<key>` with a shallow copy whose `mod` equals `check.mod` (`src/documents/actor/actor.svelte.ts:2114-2115`).

In all five samples, `abilities.<key>.mod === check.mod === floor((value - 10) / 2)`, so the effect is invisible there. It would become visible as soon as `check.mod` diverges from the base mod.

The macro should read ability values before calling `getRollData()`, or not depend on object identity. To check in the console: `const a = canvas.tokens.controlled[0].actor; const s = a.system.abilities.str; a.getRollData(); s === a.system.abilities.str` (`false` means the mutation happened).

### Vehicles (`getVehicleRollData`)

`prof = 0`, plus the same `abilities.<key>` and top-level `<ability>` shortcuts (`src/documents/actor/actor.svelte.ts:2221-2233`). There are no resources, classes or level.

## Item `getRollData()`

`src/documents/item/item.svelte.ts:1553-1560`:

- `{ ...super.getRollData() }` is a shallow copy of what Foundry core `Item#getRollData` returns. That is believed to be the item's `system`, but it is core behavior and not in this source.
- For origin items (`archetype`, `background`, `class`, `culture`, `destiny`, `heritage`; `src/documents/item/item.svelte.ts:132-141`), it runs `getOriginRollData` (`src/documents/item/item.svelte.ts:1565-1571`).
  - Only `class` adds anything: `actorTransfer: { level: this.classLevels, hitDiceSize: system.hp.hitDiceSize, hitDiceUsed: system.hp.hitDiceUsed }` (`src/documents/item/item.svelte.ts:1583-1591`).
  - `getArchetypeRollData` is empty (`src/documents/item/item.svelte.ts:1577`).
- **Actions have no `getRollData`.** No action data model defines one: a repo-wide search for `getRollData(` definitions finds only the actor, the item and the four resource classes. Action formulas are evaluated with `actor.getRollData(item)`, so `@item.<path>` points at the owning item's `system` (for example `@item.level` on a spell).

## How `@`-terms resolve

### Which function does the substitution

A5E has **no wrapper of its own** for `@`-substitution in rolls. It passes roll data to Foundry core:

- `new Roll(formula, rollData)` or a subclass (`BaseRoll`, `D20Roll`, `DamageRoll`). The constructor performs the substitution through core `Roll.replaceFormulaData`. That is Foundry core behavior, not in this source.
- Damage rolls: `constructRollFormula` calls `actor.getRollData(item)` once (`src/dice/constructRollFormula.ts:19`). It builds `new Roll(parts.join(' + '), rollData)` (`src/dice/constructRollFormula.ts:42`) and returns `Roll.getFormula(terms)` (`src/dice/constructRollFormula.ts:46`). The `@`-terms are therefore already substituted when `new DamageRoll(rollFormula, actor.getRollData(item))` is evaluated (`src/managers/RollPreparationManager.ts:261`, crit at `src/managers/RollPreparationManager.ts:267`).
- D20 rolls follow the same pattern (`src/dice/constructD20RollFormula.ts:26`, `src/dice/constructD20RollFormula.ts:42`, `src/dice/constructD20RollFormula.ts:57`).
- `DamageRoll`'s constructor only calls `super` and resets the formula (`src/dice/rolls/DamageRoll.ts:11-17`, `src/dice/rolls/DamageRoll.ts:55-58`). `BaseRoll` adds no substitution of its own (`src/dice/rolls/BaseRoll.ts:26-40`).
- Explicit `Roll.replaceFormulaData` calls appear only in two places:
  - `BaseRoll.constructParts`, with `{ missing: '0' }` (`src/dice/rolls/BaseRoll.ts:195-211`).
  - Active-effect application, with `{ missing: null }`. A change whose resolved value contains the text `"null"` is then dropped (`src/documents/activeEffect/activeEffect.svelte.js:180-183`).
- No call site passes `warn`.

### What a missing term becomes

- **Through `new Roll(formula, data)`:** whatever Foundry core does with an unresolved `@path` in the constructor. It is either left in the formula as text (later failing as an unresolved string term) or replaced by a default. This is **not determinable from this source.**
- **Through `BaseRoll.constructParts`:** `'0'` (`src/dice/rolls/BaseRoll.ts:205`).
- **Through active effects:** the change is skipped (`src/documents/activeEffect/activeEffect.svelte.js:180-183`). This only works if core renders `missing: null` as the text `"null"`, which A5E's check assumes.

To settle the core part, run this in the Foundry console:

```js
Roll.replaceFormulaData('@nope + 1', {});              // core default for a missing term
new Roll('@nope + 1', {}).formula;                     // what the constructor leaves
try { new Roll('@nope + 1', {}).evaluateSync({strict: true}).total } catch (e) { e.message }
try { new Roll('@nope + 1', {}).evaluateSync({strict: false}).total } catch (e) { e.message }
```

### `getDeterministicBonus`: the system's sync evaluator

`src/dice/getDeterministicBonus.ts:11-37` turns a formula into a number **synchronously**. Concept: a synchronous evaluation cannot wait for dice, so it only works for formulas with no randomness. Derived values (DCs, maxima, bonuses) use it.

| Input | Result | Line |
|---|---|---|
| `null`/`undefined`, a blank string, or the number `0` | `0` | `src/dice/getDeterministicBonus.ts:16-18` |
| A number | Converted to a string first | `src/dice/getDeterministicBonus.ts:21` |
| A formula whose `new Roll(formula, rollData)` throws, or whose `roll.formula` fails `Roll.validate` | **`null`**, plus a UI error notification `Invalid roll formula: …` | `src/dice/getDeterministicBonus.ts:25-32` |
| Otherwise | `roll.evaluateSync({ strict })`, then `.total ?? 0` | `src/dice/getDeterministicBonus.ts:35-36` |

Points to know:

- **`strict` defaults to `false`** (`src/dice/getDeterministicBonus.ts:23`). The `evaluateSync` call at `src/dice/getDeterministicBonus.ts:35` is **outside** the try/catch. Any throw from evaluation (for example strict mode meeting a die) goes to the caller, and the callers handle it differently:
  - `UsesResource.getRollData` catches it (`src/dataModels/fields/ResourcesField.ts:295-303`).
  - The maneuver and spell DC code catches it and sets the value to `null` (`src/documents/actor/actor.svelte.ts:917-949`).
  - The ability bonus code uses `try/finally` with **no catch** (`src/documents/actor/actor.svelte.ts:898-913`), so a throw propagates out of preparation.
- **Dice in non-strict mode:** core decides what a die contributes. A5E's comment "TODO: Dice improvements - Make it not 0 out full function terms" (`src/dice/getDeterministicBonus.ts:34`) implies non-strict evaluation zeroes non-deterministic terms (Foundry core behavior). This matters for resets such as a uses `max` of `'3d8'` (see [04](04-resources.md#rests)).
- **Missing `@`-terms:** they behave as core's `new Roll` treats them (see above). When the rollData argument is `{}`, as in `UsesResource.getRollData`, *every* `@`-term is missing.
- The `Roll` used is core `Roll`, not `BaseRoll`, so A5E's `evaluateSync` override (`src/dice/rolls/BaseRoll.ts:34-40`) does not apply.
- The return type says `number`, but the function can return `null`. Most callers add `?? 0`.

## Common `@`-terms (1.5.3)

Counts are occurrences across `packs/**/*.json` at the tag, to show which terms the shipped content relies on.

| Term | Resolves to | Defined at |
|---|---|---|
| `@str.mod` … `@cha.mod` | Ability check mod (`check.mod`) | `src/documents/actor/actor.svelte.ts:2116` |
| `@abilities.str.mod` | Same value | `src/documents/actor/actor.svelte.ts:2115` |
| `@abilities.str.save.mod`, `@abilities.str.value` | Live prepared fields (through the spread) | `src/documents/actor/actor.svelte.ts:2115` |
| `@prof` | `system.attributes.prof` | `src/documents/actor/actor.svelte.ts:2110` |
| `@attributes.prof`, `@attributes.hp.max`, `@attributes.movement.walk.distance` | Live `system.attributes.*` (through the spread) | `src/documents/actor/actor.svelte.ts:2089` |
| `@finesse.mod` | `max(@dex.mod, @str.mod)` | `src/documents/actor/actor.svelte.ts:2130-2132` |
| `@maneuverDC` | `system.attributes.maneuverDC` | `src/documents/actor/actor.svelte.ts:2136` |
| `@spell.mod`, `@spellcasting.mod`, `@spellDC` | Spell book stats, or the fallback | `src/documents/actor/actor.svelte.ts:2143-2157` |
| `@level` | Character level (sum of class levels) | `src/documents/actor/actor.svelte.ts:2196` |
| `@details.level` | Stored `system.details.level`. **Not** the class-level sum when class automation is on (see the samples) | `src/documents/actor/actor.svelte.ts:2089` |
| `@classes.<classSlug>.level`, `.hitDiceSize`, `.hitDiceUsed` | Class item values, for example `@classes.herald.level` | `src/documents/actor/actor.svelte.ts:2198-2203`, `src/documents/item/item.svelte.ts:1584-1588` |
| `@resource.<slug>` | Resource `getRollData()`, for example `@resource.divine-smite-damage` | `src/documents/actor/actor.svelte.ts:2160-2163` |
| `@resources.<slug>.value` / `.max` | Fields of the live resource model (through the spread). `.max` is the unevaluated formula string. | `src/documents/actor/actor.svelte.ts:2089` |
| `@skills.<key>.*`, `@<skillKey>.*` | Live skill objects, for example `@skills.prc.passive` | `src/documents/actor/actor.svelte.ts:2122-2128` |
| `@item.<path>` | The rolling item's `system.<path>`, for example `@item.level` | `src/documents/actor/actor.svelte.ts:2139-2141`, `src/documents/item/item.svelte.ts:1553-1560` |
| `@target.<…>` | The single targeted actor's roll data | `src/documents/actor/actor.svelte.ts:2169-2173` |

Pack usage at the tag:

- Heavy use: `@maneuverDC` 7886×, `@str.mod` 7439×, `@prof` 1330×, `@resource.<slug>` 242×, `@classes.<slug>.level` 209×.
- Terms that appear in the packs but are not produced by 1.5.3 roll data:
  - `@classResources.<slug>` 2× (`packs/classFeatures/gunslinger/baseFeatures/gunslingers-grit.json:167`, `packs/classFeatures/rogue/baseFeatures/thuggery.json:59`)
  - `@classes.<slug>.levels` 5× and `@scale.*` 2×, all in `packs/dnd5e-class-features`
  - `@movement.walk.distance` 23×
  - `@mod` 20×
  - `@saveDC` 8×
  - `@system.*` 2×

  Whether each of these sits in a roll formula or in an effect value (where other rules apply, see [09](09-active-effects.md)) was not audited here.

## Open case: Herald 9 `classResources` undefined

The same answer appears in [04](04-resources.md#open-case-herald-9-classresources-undefined), with the stored shape and the GM fix.

**1. Thrown-and-caught or just logged?** Thrown and caught. On the Herald 9 sample, the prepared `system.resources['divine-smite-damage']` is a **`uses`** resource with `max: '3d8'` (the level-9 row of the class's resource grant). `UsesResource.getRollData` runs `getDeterministicBonus('3d8', {}, { strict: true })` (`src/dataModels/fields/ResourcesField.ts:296`). The strict sync evaluation throws on the dice. That is Foundry core behavior, and the fact that the warning appeared proves the throw: the warning is only emitted inside the `catch` (`src/dataModels/fields/ResourcesField.ts:297-301`). The catch sets `value = this.max` = `'3d8'` (`src/dataModels/fields/ResourcesField.ts:302`). That value is truthy, so `'3d8'` is returned (`src/dataModels/fields/ResourcesField.ts:305-306`).

`foundry.utils.logCompatibilityWarning` is Foundry core. If the core compatibility mode made it throw, the error would escape `UsesResource.getRollData` and the resource loop (`src/documents/actor/actor.svelte.ts:2160-2163`), and **the whole `getRollData()` call would throw**. Because the call returned an object, it only logged.

**2. Why is `rollData.classResources` undefined?** At 1.5.3 nothing creates a `classResources` key. A repo-wide search of `src/` finds no assignment. The only hit is an active-effect option strip (`src/documents/activeEffect/utils/modifyBaseOptions.ts:268`).

- Resources live under the **singular** key `resource` (`src/documents/actor/actor.svelte.ts:2160-2163`).
- The plural `resources`, copied from `system` (`src/documents/actor/actor.svelte.ts:2089`), holds the model objects.
- The old `classResources` came from the retired class-item table (`ClassResourceManager`, never constructed at 1.5.3; see [04](04-resources.md#the-old-class-item-table-and-classresourcemanager-dead-code)).
- Migration 027 rewrote stored formulas from `@classResources` to `@resource` (`src/migration/migrations/027-migrate-resources.ts:267-273`). All seven Divine Smite and Empowered Smite damage rolls in the Herald 9 sample read `@resource.divine-smite-damage`, and no sample document contains `classResources` at all.
- Nothing is skipped: the only early return (`src/documents/actor/actor.svelte.ts:2170`) can drop only `target`, and the warning path does not throw. **No other roll data key is missing.**

**3. What does `@resource.divine-smite-damage` resolve to at roll time?** The string `'3d8'`, substituted by Foundry core when `constructRollFormula` builds `new Roll(formula, actor.getRollData(item))` (`src/dice/constructRollFormula.ts:19`, `src/dice/constructRollFormula.ts:42`). The damage roll therefore rolls a real 3d8 radiant. The warning is cosmetic. A formula still written `@classResources.divine-smite-damage` would hit a missing key and get core's missing-term treatment (see [above](#what-a-missing-term-becomes)), but none of the samples contains one.

**4. Does a migration convert it?** No.

- 027 is the newest migration (`src/migration/migrations/index.ts:14`; `LATEST_MIGRATION_VERSION = 0.027` at `src/migration/runner/base.ts:22`). It runs on world actors, including embedded items (`src/migration/runner/base.ts:68-88`), but only while `worldSchemaVersion < 0.027` (`src/migration/runner/foundryRunner.ts:647-649`). The samples are already at `0.027`.
- 027 **creates** `uses` grants from the old table (`src/migration/migrations/027-migrate-resources.ts:233-265`). No code anywhere converts a resource to `dice`.
- The shipped Herald class ships the same `uses` grant (`packs/classes/herald.json:1389-1441`).

To remove the warning, the GM changes the class item's Divine Smite Damage resource grant to type **Dice**, consume type **None**, with rows level 2 → 1d8, 5 → 2d8, 9 → 3d8, 13 → 4d8, 17 → 5d8, 19 → 6d8, and **Max left blank**. The GM also removes or converts the 8 duplicate copies. The full steps are in [04](04-resources.md#open-case-herald-9-classresources-undefined). `@resource.divine-smite-damage` then still yields `'3d8'` at level 9, now from `DiceResource.getFormula()` (`src/dataModels/fields/ResourcesField.ts:154-157`, `src/dataModels/fields/ResourcesField.ts:163-167`).

**A related check.** Lay on Hands (`max '(@classes.herald.level)*5'`) and Divine Smite Uses (`max '@prof'`) also run through the strict evaluation with **empty** roll data. If Foundry logged the warning *only* for Divine Smite Damage, then core did not throw on those missing `@`-terms, and those two return their current `value`. If it also logged them, they return their raw formula strings. To settle it, select the Herald token and run:

```js
const rd = canvas.tokens.controlled[0].actor.getRollData();
[rd.classResources, rd.resource]
// expected: undefined, { 'divine-smite-damage': '3d8', 'empowered-smite': 2, 'channel-divinity': 1, ... }
```

## Checked against samples

The exports contain no `getRollData()` snapshot, so these checks compare the source's rules with `source`, `derived.system` and `derived.levels`.

| Check | Samples | Result |
|---|---|---|
| `classResources` anywhere | All 5 (raw and enriched) | 0 occurrences |
| `@resource.<slug>` in stored formulas | All 5 | Herald 9: 7× `divine-smite-damage` (damage rolls). Ranger 9: 1× `darkness-die`. Berserker 9: 1× `rage-hit-points`. |
| `@level` (`levels.character`) vs `@details.level` | Herald 9 | `derived.levels.character = 9`, while `derived.system.details.level = 1`. So `@level` = 9 and `@details.level` = 1 (`src/documents/actor/actor.svelte.ts:2196` vs the spread). Use `@level` or `@classes.<slug>.level`. |
| `derived.system.classes` | Herald 9 | `{ startingClass: 'herald' }`. getRollData replaces it with the class map, so `@classes.herald.level` = 9 (`derived.levels.classes.herald`). |
| Ability `mod` vs `check.mod` | All 5 | Equal for every ability, so the in-place copy side effect cannot be observed in the samples. |
| `prof` / `maneuverDC` / `spellDC` | Herald 9 | 4 / 17 / 16 in `derived.system.attributes`. These are the values `@prof`, `@maneuverDC` and the fallback `@spellDC` read. |
| What `@resource.<slug>` would give, per [04](04-resources.md#the-uses-getrolldata-quirk) | Berserker 9 | `rage` max `'4'` → `4` (the max, not remaining). `rage-hit-points` max `'3'` → `3`. |

## Open questions / not determinable from source

- **What core `Actor#getRollData` and `Item#getRollData` return** (believed to be `this.system` by reference). This decides the shallow-copy semantics and the abilities side effect. Check: `const a = canvas.tokens.controlled[0].actor; Object.getPrototypeOf(a.constructor).prototype.getRollData.call(a) === a.system`.
- **Core missing-term handling** in `new Roll(formula, data)`, and the result of `evaluateSync` with strict false or true on dice and on unresolved terms. Use the console snippets above.
- **Whether `logCompatibilityWarning` can throw** under a non-default `CONFIG.compatibility.mode` (Foundry core). Check: `CONFIG.compatibility.mode` and `CONST.COMPATIBILITY_MODES`.
- **Whether the pack terms listed as unresolved** (`@movement.walk.distance`, `@mod`, `@saveDC`, `@system.*`) sit in contexts where some other roll data applies. That was not audited (see [14](14-compendium-packs.md)).
