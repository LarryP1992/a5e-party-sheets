# 04 — Resources

Scope: actor-level named resources (`system.resources`), the old class-item resource table, resource grants, consumption, recovery, and migration 027. Read at A5E tag `1.5.3` (commit `140fbef`).

Related notes: grant mechanics in general are in [05](05-grants-and-bonuses.md); the action consumer schema is in [03](03-item-schemas.md); spell slot and spell point math is in [06](06-derived-calculations.md); how `@resource.<slug>` gets into a roll is in [08](08-getrolldata.md) and [07](07-roll-time-math.md); the migration runner in general is in [12](12-migrations-and-prior-survey.md).

## The big picture (read this first)

At 1.5.3 there are **two generations** of "class resources" in the data, and only one of them is live:

| Generation | Where it is stored | Status at 1.5.3 |
|---|---|---|
| **Old:** the class-item resource table | `item.system.resources` on `class` and `archetype` items. It is an **array** of `{ name, consumable, displayOnCore, reference: { "1": formula, …, "20": formula }, recovery, slug }` (`src/dataModels/item/ClassDataModel.ts:141-156`, `src/dataModels/item/ArchetypeDataModel.ts:9-38`). | **Dead data.** It is still in the schema and in stored documents, but nothing reads it at prepare time or roll time. Its editor tab is commented out (`src/view/sheets/OriginSheet.svelte:51-58`). The manager that read it, `ClassResourceManager` (`src/managers/ClassResourceManager.ts`), is never constructed anywhere: its only other mention is a type import (`src/view/sheets/pages/item/OriginResourcesPage.svelte:3`). |
| **New:** resource **grants** plus the actor resource map | Grant: `item.system.grants.<id>` with `type: "resource"` (`src/dataModels/item/Grants/ResourceGrants.ts:73-85`). Actor: `actor.system.resources.<slug>`, a map of typed resource models (`src/dataModels/actor/common.ts:348-353`). | **Live.** On every data preparation, the character turns each resource grant into a resource model in `system.resources` (`src/documents/actor/actor.svelte.ts:1543-1618`). Roll formulas reach it as `@resource.<slug>` (`src/documents/actor/actor.svelte.ts:2160-2163`). |

The concept here is a **schema migration that leaves the old column in place**. The old field was never dropped from the schema, so its values survive in stored JSON. The code that used it was switched off instead. It is like a Salesforce field that is no longer on any page layout and that no Flow or Apex reads: the data is still in the export, but it means nothing. **For the website and ETL: ignore `class.system.resources` and `archetype.system.resources`, and read `derived.system.resources`.**

## Actor `system.resources`: schema

`system.resources` is a `MappingField` (`src/dataModels/fields/MappingField.ts`, imported at `src/dataModels/actor/common.ts:3`) whose values are a `TypedSchemaField` over `RESOURCE_DATA_TYPES` (`src/dataModels/actor/common.ts:348-353`). The map key is the resource **slug**. `TypedSchemaField` picks the model class from each entry's `type` value. That is Foundry core behavior and is not in this source. A5E only supplies the `{ type: Class }` map (`src/dataModels/fields/ResourcesField.ts:350-355`).

Both character and NPC data models include this field (`src/dataModels/actor/CharacterDataModel.ts:117`, `src/dataModels/actor/NPCDataModel.ts:61`). Only characters get resources from grants (see [Preparation](#preparation-grants--systemresources)).

There are **no** fixed `primary`, `secondary`, `tertiary`, `quaternary` or `legendary` keys at 1.5.3. Those slots were the pre-027 format (see [Migration 027](#migration-027-in-detail)). Stale references to them remain in the active-effect key lists (`src/config/registerEffectGroupConfig.ts:240-267`, `src/config/registerEffectLocalizationConfig.ts:225-234`). See [09](09-active-effects.md).

### Common fields (all four types)

`baseSchema` (`src/dataModels/fields/ResourcesField.ts:11-26`):

| Field | Type | Initial | Notes |
|---|---|---|---|
| `name` | string | `'New Resource'` (`src/dataModels/fields/ResourcesField.ts:12`) | Display name. |
| `slug` | string | `''` (`src/dataModels/fields/ResourcesField.ts:13`) | When it is blank, methods fall back to `name.slugify({ strict: true })` (for example `src/dataModels/fields/ResourcesField.ts:117`). |
| `per` | string, choices `CONFIG.A5E.resourceRecoveryOptions` | `'longRest'` (`src/dataModels/fields/ResourcesField.ts:14-19`) | Recovery trigger. See [Recovery](#recovery). |
| `grantedBy` | string, **`persisted: false`** | `''` (`src/dataModels/fields/ResourcesField.ts:20-25`) | Set in memory to the granting item's UUID (`src/documents/actor/actor.svelte.ts:1616`). It is never saved. This is **derived data**: like a Salesforce formula field, it is recomputed on every load and never stored. |

### Per-type fields and behavior

| `type` | Extra fields | `getRollData()` returns (the value of `@resource.<slug>`) | `useResource` | `resetResource` |
|---|---|---|---|---|
| `counter` (`src/dataModels/fields/ResourcesField.ts:28-32`, class `src/dataModels/fields/ResourcesField.ts:99-143`) | `value` number (initial 0) | `this.value` (`src/dataModels/fields/ResourcesField.ts:107-109`) | **Adds** `quantity` to `value`. It counts up (`src/dataModels/fields/ResourcesField.ts:112-127`). | Sets `value` to 0 (`src/dataModels/fields/ResourcesField.ts:130-142`). |
| `dice` (`src/dataModels/fields/ResourcesField.ts:34-61`, class `src/dataModels/fields/ResourcesField.ts:146-234`) | `size`, `denom`, `modifiers` (Set of strings), `defaultDie {size, denom}`, `value`, `max` (formula string), `consumeType` (`none`/`number`/`size`), `useType` (`decrement`/`increment`) | If `consumeType === 'none'` **and** `max` is non-empty, it returns `this.value`. Otherwise it returns the formula string from `getFormula()` (`src/dataModels/fields/ResourcesField.ts:163-167`). | `none`: `value -= quantity` (floor 0). `number`: changes `size`. `size`: steps `denom` along `CONFIG.A5E.DICE_SIDES`. It also rolls `getFormula(quantity)` to chat by default (`src/dataModels/fields/ResourcesField.ts:170-207`). | `none`: `value = getDeterministicBonus(max, actor.getRollData())`. `number`: `size = defaultDie.size`. `size`: `denom = defaultDie.denom` (`src/dataModels/fields/ResourcesField.ts:210-233`). |
| `item` (`src/dataModels/fields/ResourcesField.ts:63-67`, class `src/dataModels/fields/ResourcesField.ts:237-280`) | `itemId` | The linked embedded item's `system.uses.value`, or 0 (`src/dataModels/fields/ResourcesField.ts:245-253`) | Decrements the linked item's `system.uses.value` (`src/dataModels/fields/ResourcesField.ts:256-272`) | No-op: it returns `{ data: {}, recovered: 0 }` (`src/dataModels/fields/ResourcesField.ts:275-279`) |
| `uses` (`src/dataModels/fields/ResourcesField.ts:69-74`, class `src/dataModels/fields/ResourcesField.ts:283-345`) | `value` number (initial 0), `max` formula string | See [the uses quirk](#the-uses-getrolldata-quirk) below (`src/dataModels/fields/ResourcesField.ts:291-310`) | `value -= quantity` (floor 0) (`src/dataModels/fields/ResourcesField.ts:313-327`) | `value = getDeterministicBonus(max, actor.getRollData())` (`src/dataModels/fields/ResourcesField.ts:330-344`) |

`DiceResource.getFormula(quantity = 1)` (`src/dataModels/fields/ResourcesField.ts:154-160`):

- `consumeType 'none'` gives `` `${size}d${denom}${modifiers joined}` ``.
- Any other `consumeType` gives `` `${quantity}d${denom}…` ``. Because `getRollData()` calls `getFormula()` with no argument, `@resource.<slug>` for a `number` or `size` dice resource is always **one** die (`1d<denom>`), not `size` dice.

`CONFIG.A5E.resourceTypes` lists the four labels (`src/config.ts:1140-1145`).

Meaning of `value`: for `uses` and for `dice` with `consumeType 'none'`, `value` is **remaining** uses. `useResource` subtracts from it (`src/dataModels/fields/ResourcesField.ts:181`, `src/dataModels/fields/ResourcesField.ts:320`) and a rest refills it to the evaluated `max`. For `counter`, `value` counts **up** from 0.

### The `uses` getRollData quirk

`UsesResource.getRollData()` (`src/dataModels/fields/ResourcesField.ts:291-310`) does **not** simply return remaining uses:

1. If `max` is empty, it returns `this.value` (`src/dataModels/fields/ResourcesField.ts:309`).
2. Otherwise it calls `getDeterministicBonus(this.max, {}, { strict: true })` (`src/dataModels/fields/ResourcesField.ts:296`). The roll data is an **empty object**, so any `@`-term inside `max` has nothing to resolve against.
3. If that call throws, the code logs `foundry.utils.logCompatibilityWarning("Setting a uses resource max formula is no longer supported. Please use a dice resource instead. (<name>)", { once: true })` and sets `value = this.max`, which is the raw formula string (`src/dataModels/fields/ResourcesField.ts:297-303`).
4. If the resulting `value` is falsy (0, `null`, `''`), it returns `this.value`. Otherwise it returns `value` (`src/dataModels/fields/ResourcesField.ts:305-306`).

The code comment calls this a "FIXME: Temporary fix for accessing resources that have a dice" (`src/dataModels/fields/ResourcesField.ts:292`). The practical results:

| Stored `max` | What `@resource.<slug>` becomes |
|---|---|
| A plain number, for example `'4'` | `4`, which is the **maximum**, not remaining uses |
| `'0'` or blank | `this.value` (remaining) |
| A dice formula, for example `'3d8'` | The string `'3d8'` (warning logged once) |
| A formula with `@`-terms, for example `'@prof'` or `'(@classes.herald.level)*5'` | Depends on how Foundry core's `Roll` treats an `@`-term that is missing from `{}`. See [08 § missing terms](08-getrolldata.md#what-a-missing-term-becomes). If it becomes `0`, the result is `this.value`. If it makes `getDeterministicBonus` return `null`, the result is also `this.value`. If it makes the strict evaluation throw, the result is the raw formula string, and the warning is logged for that resource too. This is not determinable from source. |

## Preparation: grants → `system.resources`

`prepareResources()` (`src/documents/actor/actor.svelte.ts:1543-1618`) runs only for characters, from `prepareCharDerivedData` (`src/documents/actor/actor.svelte.ts:988`). The steps:

1. It collects `this.grants.byType('resource')` (`src/documents/actor/actor.svelte.ts:1544`). `ActorGrantsManager` admits a resource grant **even when `applied.isApplied` is false**. Every other grant type is skipped when unapplied (`src/managers/ActorGrantsManager.ts:38-46`).
2. It sorts the grants class → archetype → feature (`src/documents/actor/actor.svelte.ts:1546-1555`). When two grants share a slug, the **last one processed wins**, so feature grants override class grants.
3. It picks the level: `feature` items use the character level, and everything else uses `this.levels.classes[item.slug] ?? 1` (`src/documents/actor/actor.svelte.ts:1563-1568`). `levels.classes` is keyed by **class** slug (`src/documents/actor/actor.svelte.ts:690-700`). An **archetype** item's `slug` is its own slug (`src/documents/item/item.svelte.ts:163-165`), so the lookup misses and archetype resource grants always use **level 1**. This is a bug, and the Ranger 9 sample confirms it (see the checks below).
4. It picks the reference row: from `config.reference`, the row with the highest `level` that is ≤ the chosen level (`src/documents/actor/actor.svelte.ts:1573-1576` for dice, `src/documents/actor/actor.svelte.ts:1594-1597` for uses). For `dice` it fills `defaultDie`, `max`, `per`, `consumeType` and `useType`, plus `size` and `denom` when `consumeType === 'none'` (`src/documents/actor/actor.svelte.ts:1578-1592`). When no row qualifies, it falls back to `size 1`, `denom 4`, `per 'longRest'`. For `uses` it fills `per` and `max` (`src/documents/actor/actor.svelte.ts:1599-1602`). `counter` grants get no level config.
5. It merges `{ name: grant.name, slug, type: grant.config.type, ...config }` **onto `this._source.system.resources[slug]`** with `foundry.utils.mergeObject` (`src/documents/actor/actor.svelte.ts:1605-1610`). Foundry core's `mergeObject` defaults to `inplace: true`. That is core behavior, not in this source, but A5E passes `{ inplace: false }` explicitly when it wants a copy (`src/dice/rolls/BaseRoll.ts:235`). So when a stored entry exists, this step **edits the in-memory source object** too.
6. It builds the model: `new RESOURCE_DATA_TYPES[resource.type](resource, { parent: this })` and sets `grantedBy` (`src/documents/actor/actor.svelte.ts:1612-1616`).

What this means for consumers:

- **Grant-backed resources** take their `name`, `type`, `max` and `per` from the grant on every prepare, and only `value` (or `size`/`denom`) from the stored entry. A grant-backed resource with no stored entry has `value` 0 (the schema initial) until the first rest or reset.
- **Stored-only resources** (no grant) come straight from the stored `system.resources` entry. GMs create them through the sheet's generic resource dialog (`src/view/dialogs/actor/GenericActorResourceConfigDialog.svelte`).
- Applying a resource grant writes only `system.resources.<slug>: { name, type }` to the actor (`src/dataModels/item/Grants/ResourceGrants.ts:110-126`). Everything else is derived on prepare.

### Resource grant schema (summary; full grant mechanics in [05](05-grants-and-bonuses.md))

`config` is a `TypedSchemaField` keyed by `type` (`src/dataModels/item/Grants/ResourceGrants.ts:18-74`):

| `config.type` | Fields | `reference[]` row fields |
|---|---|---|
| `counter` | `slug`, `reference` | `level`, `per` (`src/dataModels/item/Grants/ResourceGrants.ts:19-29`) |
| `dice` | `slug`, `consumeType`, `useType`, `reference` | `size`, `denom`, `modifiers`, `max`, `level`, `per` (`src/dataModels/item/Grants/ResourceGrants.ts:30-58`) |
| `uses` | `slug`, `reference` | `max` (formula string), `level`, `per` (`src/dataModels/item/Grants/ResourceGrants.ts:59-70`) |

`per` choices come from `CONFIG.A5E.resourceRecoveryOptions`, with initial `'longRest'` (`src/dataModels/item/Grants/ResourceGrants.ts:11-15`). The grant editor offers `counter`, `dice` and `uses`, but never `item` (`src/view/components/grants/ResourceGrantConfig.svelte:170-175`). Switching the type **replaces the whole config** with `{ type, slug }`, so the level rows reset to the schema initial `[{ level: 1 }]` (`src/view/components/grants/ResourceGrantConfig.svelte:100-106`, `src/dataModels/item/Grants/ResourceGrants.ts:55`, `src/dataModels/item/Grants/ResourceGrants.ts:67`).

**Shipped content at 1.5.3 uses no dice grants.** A scan of `packs/classes/*.json` and `packs/archetypes/**/*.json` finds no resource grant with `config.type: "dice"`. Every dice-valued class resource ships as a `uses` grant with a dice formula in `max`. Examples: Herald "Divine Smite Damage" (`packs/classes/herald.json:1389-1441`, `config.type: "uses"` at `packs/classes/herald.json:1430`, rows `0`/`1d8`/…/`6d8`), Bard "Inspiration Die", Adept "Martial Arts", and the warlock curse-damage resources. So the warning above fires for the system's own compendium content, not only for homebrew.

## The old class-item table and `ClassResourceManager` (dead code)

For history and for reading old exports only:

- Item schema: `name`, `consumable` (bool), `displayOnCore` (bool), `reference` (a schema with keys `"1"`–`"20"`, each a formula string), `recovery` (string, initial `'longRest'`), `slug` (`src/dataModels/item/ClassDataModel.ts:141-156`).
- `ClassResourceManager` (`src/managers/ClassResourceManager.ts:12-113`) used to read that array. For the current class level it evaluated `reference[level]` with `getDeterministicBonus(raw, doc.getRollData(item), { strict: true })` and fell back to the raw string on a throw (`src/managers/ClassResourceManager.ts:51-76`). It produced a `rollData` map of slug → value. That map was what pre-027 formulas reached as `@classResources.<slug>`. At 1.5.3 nothing constructs the manager, and actor `getRollData()` has **no** `classResources` key (see [08](08-getrolldata.md)).
- Pre-027 actors also stored `system.resources.classResources` (slug → number). Migration 027 deletes it ([below](#migration-027-in-detail)). An active-effect helper still strips the key `system.resources.classResources` from option lists (`src/documents/activeEffect/utils/modifyBaseOptions.ts:268`).

## Consumption

Action consumers of `type: 'resource'` have `resource`, `resourceSlug` and `quantity` fields (`src/dataModels/item/actions/ActionConsumersDataModel.ts:58-69`). The full consumer schema is in [03](03-item-schemas.md). `resource` is a key of `CONFIG.A5E.resourceConsumerConfig` (`src/config/registerActionsConfig.ts:47-66`): `namedResource` (path `resources`), `exertion`, `fatigue` (deprecated), `favorPoints`, `hp`, `momentum`, `strife` (deprecated), `supply`.

`ResourceConsumptionManager.#consumeResource` (`src/managers/ResourceConsumptionManager.ts:136-179`):

- **`namedResource`**: it looks up `actor.system.resources[resourceSlug]` and returns silently if the slug is missing (`src/managers/ResourceConsumptionManager.ts:146-150`). `item` resources update their linked item directly (`src/managers/ResourceConsumptionManager.ts:152`). Every other type calls `useResource({ quantity, update: false })` and merges the returned update into a single `actor.update` (`src/managers/ResourceConsumptionManager.ts:153-156`, `src/managers/ResourceConsumptionManager.ts:52`). The quantity comes from the roll dialog's consumption data first, then `consumer.quantity`, then 1 (`src/managers/ResourceConsumptionManager.ts:139-140`).
- `momentum`: stores a boolean (`src/managers/ResourceConsumptionManager.ts:163-167`).
- `fatigue` and `strife`: **add** `quantity`, capped at 7 (`src/managers/ResourceConsumptionManager.ts:172-175`).
- Everything else: subtracts `quantity` (floor 0) at the config path (`src/managers/ResourceConsumptionManager.ts:178`).

`ResourceConsumerData.getActivationData` builds the dialog's current/max display (`src/dataModels/item/actions/ActionConsumersDataModel.ts:228-284`). For a `dice` resource with `consumeType` other than `none`, current/max are `size`/`defaultDie.size` or `denom`/`defaultDie.denom` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:253-266`). Otherwise current is `value` and max is `getDeterministicBonus(prop.max, actor.getRollData())` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:267-270`). That call is non-strict, so a dice `max` evaluates to 0 here. See [08](08-getrolldata.md#getdeterministicbonus-the-systems-sync-evaluator).

The pre-roll check `ConsumptionValidator.#validateResource` compares `quantity` against `value`, `size`, `denom` or the linked item's uses, depending on type, and pushes a warning when it is short (`src/utils/validators/ConsumptionValidator.ts:115-140`).

## Recovery

### Recovery options

`CONFIG.A5E.resourceRecoveryOptions` (`src/config.ts:1125-1138`): `shortRest`, `longRest`, `recharge`, `countdown`, `round`, `turn`, `minute`, `hour`, `day`, `week`, `month`, `year`. This is the `choices` list for both actor resources and grant rows (`src/dataModels/fields/ResourcesField.ts:18`, `src/dataModels/item/Grants/ResourceGrants.ts:14`).

`registerResourcesConfig()` (`src/config/registerResourcesConfig.ts:1-31`, spread into `CONFIG.A5E` at `src/config.ts:2375`, `src/config.ts:2540`) adds:

- `resourceGrantRecoveryOptions`: the same list minus `recharge` and `countdown` (`src/config/registerResourcesConfig.ts:2-13`). Only the grant editor's top-level recovery radio uses it (`src/view/components/grants/ResourceGrantConfig.svelte:139`).
- `diceResourceConsumeType` (`none`/`number`/`size`) (`src/config/registerResourcesConfig.ts:15-19`).
- `diceResourceUseType` (`decrement`/`increment`) (`src/config/registerResourcesConfig.ts:21-24`).

### Rests

`RestManager` (`src/managers/RestManager.ts`):

- A short rest resets resources whose `per` is in `['shortRest', 'recharge', 'round', 'turn', 'minute', 'hour']` (`src/managers/RestManager.ts:3`). A long rest adds `longRest` and `day` (`src/managers/RestManager.ts:5`, `src/managers/RestManager.ts:40-43`). `week`, `month`, `year` and `countdown` are never reset by a rest.
- `#restoreGenericResources` (`src/managers/RestManager.ts:197-215`) skips `item` types and entries with no `type` (`src/managers/RestManager.ts:201-203`), calls `resetResource(false)`, and merges the updates into one `actor.update` (`src/managers/RestManager.ts:205`, `src/managers/RestManager.ts:213`, `src/managers/RestManager.ts:77`).
- The summary line reads `restored` (`src/managers/RestManager.ts:207-210`), but `CounterResource` and `UsesResource` return `recovered` (`src/dataModels/fields/ResourcesField.ts:141`, `src/dataModels/fields/ResourcesField.ts:343`). Only dice resources produce a chat summary line. This is cosmetic.
- A uses reset evaluates `max` against the **real** roll data, but **non-strict** (`src/dataModels/fields/ResourcesField.ts:337`). A dice `max` such as `'3d8'` therefore resets `value` to whatever core's non-strict sync evaluation gives for dice terms. A5E's own comment suggests that is 0 (`src/dice/getDeterministicBonus.ts:34`). See [08](08-getrolldata.md#getdeterministicbonus-the-systems-sync-evaluator).
- After the resets, the hook `a5e.preRest` fires with the pending updates (`src/managers/RestManager.ts:70-74`).

### Turn and round recharge

`RestManager.recharge(actor, { duration })` (`src/managers/RestManager.ts:381-438`) resets resources whose `per === duration` (`src/managers/RestManager.ts:423-434`). Combat calls it with `'round'` for the combatant whose turn is starting (`src/encounter/Combatant.ts:41`), and with `'turn'` for every *other* combatant's actor when any turn starts (`src/encounter/Encounter.ts:92-95`).

### `rechargeGenericResource` (legacy)

`actor.rechargeGenericResource(slug)` (`src/documents/actor/actor.svelte.ts:2290-2322`) rolls `resource.recharge.formula` against `recharge.threshold`. No 1.5.3 resource schema has a `recharge` field (`src/dataModels/fields/ResourcesField.ts:11-74`), so the defaults always apply: `1d6`, threshold 6, `custom`, +1 (`src/documents/actor/actor.svelte.ts:2296-2299`). A repo-wide search finds no caller. The `recharge` recovery option is therefore only a label that resets on any rest.

### `RevitalizeManager`

`src/managers/RevitalizeManager.ts:1` is an empty class: `export default class RevitalizeManager {}`.

## Spell resources (only as far as they are resources)

Spell slots, spell points, inventions and artifact charges live under `system.spellResources`, **not** `system.resources` (`src/dataModels/actor/CharacterDataModel.ts:119`). They are prepared in `prepareSpellResources` (`src/documents/actor/actor.svelte.ts:987`), consumed by `#consumeSpellResource` (`src/managers/ResourceConsumptionManager.ts:181-205`), and restored by `RestManager.#restoreSpellResources` (`src/managers/RestManager.ts:246-271`). They never appear under `@resource`. The math is in [06](06-derived-calculations.md).

## Migration 027 in detail

File: `src/migration/migrations/027-migrate-resources.ts`. Version `0.027` (`src/migration/migrations/027-migrate-resources.ts:4`). This is also `LATEST_MIGRATION_VERSION` (`src/migration/runner/base.ts:22`).

### What it converts

**Actors** (`updateActor`, `src/migration/migrations/027-migrate-resources.ts:6-95`, only for `character` and `npc` at `src/migration/migrations/027-migrate-resources.ts:8`):

| Old shape | New shape |
|---|---|
| `system.resources.classResources` (slug → number) | The key is deleted (`src/migration/migrations/027-migrate-resources.ts:18-21`). Each non-`@` slug becomes `{ name: '', slug, value, max: '', per: '', type: 'uses' }` (`src/migration/migrations/027-migrate-resources.ts:64-78`). Slugs that start with `@` are deleted (`src/migration/migrations/027-migrate-resources.ts:65-68`). |
| Any other `system.resources.<key>` with no `max`, no `value` and no `hideMax` | Deleted (`src/migration/migrations/027-migrate-resources.ts:25-28`) |
| An entry with `hideMax` | `{ name: label, value, slug, per, type: 'counter' }` (`src/migration/migrations/027-migrate-resources.ts:34-44`) |
| Anything else (the old `primary`/`secondary`/… slots) | `{ name: label, max, value, slug, per, type: 'uses' }` (`src/migration/migrations/027-migrate-resources.ts:45-57`) |
| `system.bonuses.*.*.formula` | `@classResources` → `@resource`, `system.resources` → `resource` (`src/migration/migrations/027-migrate-resources.ts:83-94`, `src/migration/migrations/027-migrate-resources.ts:267-273`) |

**Items** (`updateItem`, `src/migration/migrations/027-migrate-resources.ts:97-113`):

- Action items (`src/migration/migrations/027-migrate-resources.ts:134-209`): AC `baseFormula`/`formula`, `uses.max`, and damage/healing/generic roll `formula` (or another roll's `bonus`) get the same `@classResources` → `@resource` rewrite.
- Consumers of `type: 'resource'` are rebuilt. `resource: 'classResource'` becomes `'namedResource'`, and `resourceSlug` is taken from the old `classIdentifier` with `'@classResources.'` stripped (`src/migration/migrations/027-migrate-resources.ts:158-178`).
- Grant `config.bonus` gets the same rewrite (`src/migration/migrations/027-migrate-resources.ts:211-231`).
- **Class and archetype items** (`#updateOriginItem`, `src/migration/migrations/027-migrate-resources.ts:233-265`): for each entry in the old `system.resources` array, it builds a `uses` resource grant. Each `reference` row becomes `{ max, level, per: recovery }`, and consecutive levels with the same value are collapsed (`src/migration/migrations/027-migrate-resources.ts:235-242`). The grant is added under a **fresh `randomID()`** (`src/migration/migrations/027-migrate-resources.ts:262-263`). It does **not** remove the old array, and it does not check whether an equivalent grant already exists.

**Active effects** (`updateEffect`, `src/migration/migrations/027-migrate-resources.ts:115-132`): change values or `value.formula` get the formula rewrite.

### When it runs

- **World migration**: `handleMigration()` runs on `ready` for a GM (`src/hooks/ready.ts:64`, `src/migration/handlers/handleMigration.ts:4-5`). It builds the list with `MigrationList.constructFromVersion(worldSchemaVersion)`, which keeps migrations with `version > current` (`src/migration/MigrationList.ts:17-24`, `src/migration/handlers/handleMigration.ts:32`). It runs only if `worldSchemaVersion < 0.027` (`src/migration/runner/base.ts:33-35`, `src/migration/runner/foundryRunner.ts:647-649`).
- It covers world actors, **including their embedded items and effects**: `getUpdatedActor` calls `updateItem(item, actorData)` for every embedded item (`src/migration/runner/base.ts:68-88`). It also covers world items, invalid actors and items, unlinked token actors with delta data, and **world-package** compendiums (`src/migration/runner/foundryRunner.ts:497-595`).
- `worldSchemaVersion` is set to `0.027` only at the very end of a run (`src/migration/runner/foundryRunner.ts:670`).
- **Import and create**: actor and item `_preCreate` run a document migration when the incoming `system.migrationData.version` is below `0.027` (`src/documents/actor/actor.svelte.ts:3826-3829`, `src/documents/item/item.svelte.ts:1615-1617`).
- **Manual**: the directory context menu calls `handleDocumentMigration` (`src/hooks/getDocumentDirectoryContext.ts:26`), which does nothing when the document is already at `0.027` or later (`src/migration/runner/foundryRunner.ts:602`).

### Not idempotent

Concept: a migration is **idempotent** when running it twice gives the same result as running it once. Migration 027 is not:

- `#updateOriginItem` appends a new grant set on every run.
- On an already-migrated actor, `name: resource.label` reads a field that no longer exists. The name is lost, and the schema initial `'New Resource'` applies (`src/dataModels/fields/ResourcesField.ts:12`).

A world-level run does not skip documents that are already at `0.027`. `#migrateDocuments` migrates every document in the collection (`src/migration/runner/foundryRunner.ts:105-124`). So any repeat of the world run, for example when an earlier run stopped before `src/migration/runner/foundryRunner.ts:670` and left `worldSchemaVersion` unchanged, appends another copy. See the sample checks below.

## Open case: Herald 9 `classResources` undefined

The symptom: on the Herald 9 sample, `actor.getRollData()` logs *"Setting a uses resource max formula is no longer supported. Please use a dice resource instead. (Divine Smite Damage)"*, and `rollData.classResources` is `undefined`. Note [08](08-getrolldata.md#open-case-herald-9-classresources-undefined) gives the same answer from the roll-data side.

**Stored shape (Herald 9 sample, mechanics only).**

- The class item still has the old 5-entry `system.resources` array (Lay on Hands, Divine Smite Damage, Channel Divinity, Divine Smite Uses, Empowered Smite). Divine Smite Damage has `consumable: false`, `recovery: ''`, and `reference` values `"0"` at level 1, `"1d8"` at 2–4, `"2d8"` at 5–8, `"3d8"` at 9–12, `"4d8"` at 13–16, `"5d8"` at 17–18 and `"6d8"` at 19–20.
- `system.grants` holds **45** resource grants: those 5 slugs, **9 copies each**. Every Divine Smite Damage copy is `config.type: "uses"` with `reference` `[{max:"0",level:1}, {max:"1d8",level:2}, {max:"2d8",level:5}, {max:"3d8",level:9}, {max:"4d8",level:13}, {max:"5d8",level:17}, {max:"6d8",level:19}]` and `per: "longRest"`.
- The actor's stored `system.resources` holds only `lay-on-hands` and `empowered-smite`. The derived data adds `divine-smite-damage` as `{ type: "uses", value: 0, max: "3d8", per: "longRest" }`.
- Seven damage rolls on three compendium features (Divine Smite, Empowered Smite, Greater Empowered Smite) use the formula `@resource.divine-smite-damage`. **No document in any sample contains the string `classResources`.**

**1. Is the error thrown-and-caught, or just logged?** It is thrown and caught. `getDeterministicBonus('3d8', {}, { strict: true })` throws inside `evaluateSync` (Foundry core: a strict sync evaluation refuses dice terms). We know the throw happens because the warning only logs inside the `catch` (`src/dataModels/fields/ResourcesField.ts:295-303`). The catch then sets `value = this.max`, the string `'3d8'` (`src/dataModels/fields/ResourcesField.ts:302`). That is truthy, so `getRollData()` returns `'3d8'` (`src/dataModels/fields/ResourcesField.ts:305-306`).

Could `logCompatibilityWarning` itself throw? It is Foundry core, not in this source. Core can raise it as an error depending on the `CONFIG.compatibility` mode. If that happened, the throw would escape `UsesResource.getRollData`, then the `forEach` at `src/documents/actor/actor.svelte.ts:2160-2163`, and **all** of `actor.getRollData()` would throw. It would not return an object missing one key. Because the symptom was a returned object, the warning was only logged.

**2. Why is `rollData.classResources` undefined?** At 1.5.3, `getRollData()` never creates a `classResources` key. Nothing is skipped:

- No `classResources` assignment exists anywhere in `src/` (repo-wide search). The only hit is the active-effect key strip at `src/documents/activeEffect/utils/modifyBaseOptions.ts:268`.
- Resources are injected under the **singular** key `resource` (`src/documents/actor/actor.svelte.ts:2160-2163`).
- The plural `resources` key also exists, because the spread of `system` copies it (`src/documents/actor/actor.svelte.ts:2089`). It holds the resource model objects themselves.
- The only early return is `if (targets.length !== 1) return data;` (`src/documents/actor/actor.svelte.ts:2170`). It comes **after** resources and the character keys, so it can drop only `target`. No other key is missing.

Migration 027 already renamed the term: it rewrote `@classResources.` to `@resource.` in stored formulas (`src/migration/migrations/027-migrate-resources.ts:267-273`), and that is exactly what the sample's rolls contain. Use `rollData.resource['divine-smite-damage']`, which is `'3d8'` at level 9.

**3. What does `@resource.divine-smite-damage` resolve to at roll time?** The string `'3d8'`. Foundry core's formula-data replacement substitutes it into the damage formula, so the roll is a genuine `3d8` and the dice are rolled (see [07](07-roll-time-math.md)). **The roll works.** The warning is cosmetic, and `{ once: true }` limits it to one message per session (core behavior).

Two related details:

- The stored `value` stays meaningless: a long rest resets it to the non-strict sync evaluation of `'3d8'` (`src/dataModels/fields/ResourcesField.ts:337`).
- A pre-027 formula still written `@classResources.divine-smite-damage` would hit a missing key, and core's missing-term handling applies (see [08](08-getrolldata.md#what-a-missing-term-becomes)). The shipped packs still contain two such formulas: `packs/classFeatures/gunslinger/baseFeatures/gunslingers-grit.json:167` and `packs/classFeatures/rogue/baseFeatures/thuggery.json:59`.

**4. Does a migration fix it, or must the GM reconfigure?** No migration changes it. Migration 027 is the newest (`src/migration/migrations/index.ts:14`, `src/migration/runner/base.ts:22`), and it **creates** `uses` grants (`src/migration/migrations/027-migrate-resources.ts:244-260`). Nothing ever converts a resource to `dice`. The shipped Herald class has the same `uses` grant (`packs/classes/herald.json:1389-1441`). The sample world is already at `0.027`, so 027 will not run again on a normal load.

To silence the warning, the GM must reconfigure the grant on the **class item** (the actor's embedded Herald item, Grants tab, the Divine Smite Damage resource grant):

1. Set Resource Type to **Dice**. This wipes the level rows (`src/view/components/grants/ResourceGrantConfig.svelte:100-106`).
2. Leave consume type **None**.
3. Add rows: level 2 → size 1, d8; level 5 → size 2, d8; level 9 → 3, d8; level 13 → 4, d8; level 17 → 5, d8; level 19 → 6, d8.
4. **Leave every row's Max blank.** A dice resource with `consumeType 'none'` and a non-empty `max` returns `value` instead of the dice formula (`src/dataModels/fields/ResourcesField.ts:164`).
5. Either delete the other 8 duplicate Divine Smite Damage grants or convert all 9. All copies share the slug and the last one processed wins (`src/documents/actor/actor.svelte.ts:1559-1616`), so a leftover `uses` copy could undo the change.

After that, `getRollData()` returns `getFormula()` = `'3d8'` at level 9 (`src/dataModels/fields/ResourcesField.ts:154-157`, `src/dataModels/fields/ResourcesField.ts:166`) with no warning, and the roll formulas need no change. A row for level 1 is unnecessary, because the feature arrives at level 2. With no qualifying row, prepare falls back to `1d4` (`src/documents/actor/actor.svelte.ts:1580-1591`).

Settle it in Foundry (F12 console, with the Herald token selected):

```js
const a = canvas.tokens.controlled[0].actor;
const rd = a.getRollData();
[rd.classResources, rd.resource?.['divine-smite-damage'], a.system.resources['divine-smite-damage']?.type]
// expected: [undefined, '3d8', 'uses']; after the GM fix: [undefined, '3d8', 'dice'] and no warning
CONFIG.compatibility.mode  // core setting; shows whether compatibility warnings could escalate to errors
```

## Checked against samples

All five level-9 samples in `exports/2026-11-27-a5e-1.5.3/` (systemVersion 1.5.3, so the reference applies).

| Check | Samples | Result |
|---|---|---|
| Actor and items carry `system.migrationData.version` | All 5 | All `0.027`. The actor `lastMigration.schema` is also `0.027`, so the last recorded run started from a document already at `0.027`. |
| Resource grants per class/archetype item | All 5 | **Every** resource grant appears exactly **9 times**: Druid 1×9, Sorcerer 1×9, Herald 5×9, Ranger class 1×9 + archetype 1×9, Berserker 2×9. Each class item still carries the old `system.resources` array with the same slugs. This fits repeated 027 runs (`#updateOriginItem` appends at `src/migration/migrations/027-migrate-resources.ts:262-263`). Why there were exactly 9 runs is not determinable from source. |
| All resource grants are `config.type: "uses"` | All 5 | Yes. No `dice` or `counter` grant in any sample. |
| `derived.system.resources[slug].max` = the grant row with the highest level ≤ class level | Druid, Sorcerer, Herald, Berserker class grants | Matches. For example, the Herald 9 `divine-smite-damage` max is `3d8` (the level-9 row), and `empowered-smite` max is `2` (the level-8 row). |
| Archetype grants use level 1 | Ranger 9 (archetype "Darkness Die", rows `0`@1, `1d6`@7, `1d8`@15) | Derived `max` is `'0'`, the level-1 row, not `1d6`. This confirms the `levels.classes[item.slug]` miss for archetypes. |
| Grant-backed resources with no stored entry have `value` 0 | Herald 9 (`divine-smite-damage`, `channel-divinity`, `divine-smite-uses`), Berserker 9 (`rage-hit-points`), Ranger 9 (`darkness-die`) | All derived `value: 0`, and all are absent from the stored `system.resources`. |
| Stored-only resources (no `grantedBy`) | Druid 9 (3 entries) | Derived `grantedBy` is empty, and each stored `name` is the schema initial `'New Resource'`. That fits a repeat 027 run dropping `name` (`src/migration/migrations/027-migrate-resources.ts:39`, `src/migration/migrations/027-migrate-resources.ts:50`). |
| `@classResources` vs `@resource` in stored formulas | All 5 (raw and enriched) | Zero occurrences of `classResources`. `@resource.<slug>` occurs 7× in Herald 9 (`divine-smite-damage`), 1× in Ranger 9 (`darkness-die`) and 1× in Berserker 9 (`rage-hit-points`). |
| Divine Smite consumers | Herald 9 | `resource: "namedResource"`, `resourceSlug: "divine-smite-uses"` (and `empowered-smite` on the Empowered Smite variants), which is the 027 consumer shape. |

The exports contain no `getRollData()` snapshot. The open-case values in the [Open case](#open-case-herald-9-classresources-undefined) section are therefore derived from source plus `derived.system.resources`, not read directly. Run the console check above to confirm them.

## Open questions / not determinable from source

- **Foundry core behavior that the open case relies on:** whether a strict `evaluateSync` always throws on dice terms, what non-strict evaluation gives for dice (0 is assumed from A5E's comment at `src/dice/getDeterministicBonus.ts:34`), and whether `logCompatibilityWarning` can throw under `CONFIG.compatibility.mode`. Check them in the console: `new Roll('3d8').evaluateSync({strict:false}).total`, and `try { new Roll('3d8').evaluateSync({strict:true}) } catch(e) { e.message }`.
- **What a uses resource with an `@`-term in `max` returns** from `getRollData()`: the current value, or the raw formula. It depends on core's missing-term handling. Check with `canvas.tokens.controlled[0].actor.getRollData().resource` on the Herald 9 actor (`lay-on-hands`, `divine-smite-uses`). If the raw formula comes back, those resources also trigger the warning, but `{ once: true }` dedupes per message text and each message carries its own name.
- **Why 9 copies of each grant:** the mechanism is clear (027 appends on each run), but the number of runs on this world is not determinable from source.
- **Raw export vs database for grant-backed entries.** `prepareResources` merges in place into `_source` (core `mergeObject` default). The raw export of `system.resources` for grant-backed slugs may therefore show in-memory values (`name`, `max`, `per`) rather than the stored row. That cannot be settled without comparing against the database.
- Whether `per: ""` in pack grant rows (`packs/classes/herald.json`, Divine Smite Damage) becomes `'longRest'` through core field cleaning (the samples show `'longRest'`) is core behavior and not determinable from source.
