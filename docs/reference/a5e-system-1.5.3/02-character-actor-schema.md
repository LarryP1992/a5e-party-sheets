# 02 — Character actor schema

Scope: every field under `system` for an actor of `type: "character"`: path, type, default, whether it is stored, derived or runtime-only, and which code writes it. Also the actor flags the system reads and the properties it hangs on the actor document outside `system`. Read at A5E tag `1.5.3` (commit `140fbef`).

Paths are relative to the A5E repo root. Field paths are relative to `actor.system` unless they start with `flags.` or `actor.`. The prepare-step numbers (for example "step 11c") refer to the lifecycle table in [01](01-orientation.md).

## How to read this note

### Concept: a schema is a typed object definition

A Foundry **data model** declares every field with a type (`NumberField`, `StringField`, `SchemaField` for a nested object …), a default (`initial`) and validation options. It plays the role a Salesforce object definition plays: Foundry validates and cleans stored data against it and builds `actor.system` from it on load. A5E registers the character model as `CONFIG.Actor.dataModels.character = A5ECharacterData` (`src/hooks/init.ts:92`, `src/dataModels/actor/actorDataModels.ts:7-13`).

### Status column

| Status | Meaning | Salesforce analogy |
|---|---|---|
| **stored** | Persisted in `actor._source.system`. Survives reloads. Changes only through `actor.update(...)` (sheets, dialogs, managers, grants). | A normal field. |
| **stored, overwritten** | Persisted, but a `prepare*` step replaces the in-memory value on every load. The stored copy is stale and should be ignored. | A field a trigger recalculates in memory but never saves back. |
| **derived** | Declared with `persisted: false`. The samples confirm such fields never appear in stored data. Each preparation starts from `initial` (Foundry core behaviour, not in this source) and a `prepare*` step or an Active Effect fills it. | A formula field. |
| **runtime-only** | Not in the schema at all; code attaches it to `actor.system` during preparation. Present on the prepared actor, never stored, no default. | A transient Apex property. |

"Writer" names the code that produces the value. For stored fields the writer is usually the sheet (a form input bound to that path, which calls `actor.update`); this note names the system code paths that write them in addition.

### Field type shorthand

`Number` = `NumberField`, `String` = `StringField`, `HTML` = `HTMLField` (a string holding HTML), `Bool` = `BooleanField`, `Array<String>` = `ArrayField(StringField)`, `Set<String>` = `SetField(StringField)` (stored as a JSON array, a `Set` in memory: Foundry core behaviour), `Map<K, …>` = `MappingField` or `TypedObjectField` (an object with arbitrary keys whose values share one schema). `int` means `integer: true`.

Custom field classes used below:

| Class | File | Behaviour |
|---|---|---|
| `MappingField` | `src/dataModels/fields/MappingField.ts:34-147` | `TypedObjectField` subclass. `initialKeys` pre-creates entries (used for the six abilities and 21 skills, `src/dataModels/actor/common.ts:58`, `src/dataModels/actor/common.ts:438`); `initialValue` customises each entry's default (`src/dataModels/fields/MappingField.ts:84-100`). On initialize, missing per-key data is filled from the element default (`src/dataModels/fields/MappingField.ts:104-120`). |
| `RecordField` | `src/dataModels/fields/RecordField.ts:68-198` | Key field plus value field; entries that failed validation are dropped on initialize (`src/dataModels/fields/RecordField.ts:172-197`). Used only for the legacy `grants`. |
| `ExpertiseDieField` | `src/dataModels/fields/ExpertiseDieField.ts:11-122` | `Number`, int, default 0, min 0, max 5 (`src/dataModels/fields/ExpertiseDieField.ts:17-29`). When an Active Effect changes it, the field records a source string in the sibling `expertiseDieSources` (`src/dataModels/fields/ExpertiseDieField.ts:98-121`). |
| `RollModeField` | `src/dataModels/fields/RollModeField.ts:10-204` | `Number` with choices -1, 0, 1 (disadvantage, normal, advantage), default 0 (`src/dataModels/fields/RollModeField.ts:16-27`). Active Effect changes adjust the sibling `rollModeCounts` and resolve the mode (`src/dataModels/fields/RollModeField.ts:32-179`). See [09](09-active-effects.md). |

## Top-level map

`A5ECharacterData.defineSchema()` spreads schema fragments in this order (`src/dataModels/actor/CharacterDataModel.ts:234-248`). Later spreads win on a key clash, and `attributes` and `details` are each assembled inside `characterSchema` from character-only fields plus the shared fragment (`src/dataModels/actor/CharacterDataModel.ts:21-81`, `src/dataModels/actor/CharacterDataModel.ts:82-113`).

| Key | Fragment | Defined at |
|---|---|---|
| `abilities` | `abilities()` | `src/dataModels/actor/common.ts:21-61` |
| `bonuses` | `bonuses()` | `src/dataModels/actor/common.ts:280-295` |
| `currency` | `currency()` | `src/dataModels/actor/common.ts:297-306` |
| `grants` | `grants()` | `src/dataModels/actor/common.ts:316-321` |
| `proficiencies` | `proficiencies()` | `src/dataModels/actor/common.ts:323-346` |
| `skills` | `skills()` | `src/dataModels/actor/common.ts:396-442` |
| `spellBooks` | `spellBooks()` | `src/dataModels/actor/common.ts:444-460` |
| `traits` | `traits()` | `src/dataModels/actor/common.ts:462-494` |
| `attributes` | character fields + `attributes()` | `src/dataModels/actor/CharacterDataModel.ts:21-81`, `src/dataModels/actor/common.ts:63-262` |
| `details` | character fields + `details()` | `src/dataModels/actor/CharacterDataModel.ts:82-113`, `src/dataModels/actor/common.ts:308-314` |
| `classes` | character only | `src/dataModels/actor/CharacterDataModel.ts:114-116` |
| `resources` | `resources()` | `src/dataModels/actor/CharacterDataModel.ts:117`, `src/dataModels/actor/common.ts:348-353` |
| `rolls` | `rolls()`, whole block `persisted: false` | `src/dataModels/actor/CharacterDataModel.ts:118`, `src/dataModels/actor/common.ts:365-389` |
| `spellResources` | character only | `src/dataModels/actor/CharacterDataModel.ts:119-199` |
| `supply` | character only | `src/dataModels/actor/CharacterDataModel.ts:200-205` |
| `source` | `source()` | `src/dataModels/common.ts:119-121` |
| `migrationData` | `migrationData()` | `src/dataModels/common.ts:21-35` |

The data model's own prepare hooks do nothing for characters: `prepareBaseData` only calls `super` (`src/dataModels/actor/CharacterDataModel.ts:250-252`) and there is no `prepareDerivedData` override. All derivation happens in the document class `ActorA5E` ([01](01-orientation.md)).

## Shared block: d20 roll modification

`d20RollModification()` (`src/dataModels/common.ts:42-94`) is spread into every d20-rolled thing: `abilities.<abl>.check`, `abilities.<abl>.save`, `attributes.concentration`, `attributes.initiative`, `skills.<skill>`, `rolls.attack.<type>.incoming`/`.outgoing`, and `rolls.death`. Written once here, referred to as **[d20 block]** below.

| Sub-path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `bonus` | String | `''` | derived (`persisted: false`, `src/dataModels/common.ts:43`) | No prepare step writes it for characters. Legacy field; the old stored bonus strings were migrated into `system.bonuses` (comment `src/dataModels/actor/common.ts:127-128`). Always `''` in the samples. |
| `expertiseDice` | `ExpertiseDieField` (int 0-5) | 0 | stored | Sheet / grant application (skill expertise via proficiency grants, `src/dataModels/item/Grants/ProficiencyGrant.ts:133-135`); in memory also Active Effects and `prepareSkills`/`prepareRollOverrides` add grant-based dice (steps 11g, 12i: `src/documents/actor/actor.svelte.ts:1202-1216`, `src/documents/actor/actor.svelte.ts:1663-1673`). |
| `expertiseDieSources` | object `{ override: Number\|null, sources: Array<String> }` | `{ override: null, sources: [] }` | derived (`persisted: false`, `src/dataModels/common.ts:45-53`) | `ExpertiseDieField.addSource` (effects) and the grant steps above push source labels. |
| `maxRoll` | Number int 1-20 | 20 | stored | Sheet / Active Effects. |
| `minRoll` | Number int 1-20 | 1 | stored | Sheet / Active Effects. |
| `rollMode` | `RollModeField` (-1, 0, 1) | 0 | stored, then resolved in memory | Sheet stores a baseline. In memory, effects (via `RollModeField`) and `prepareRollOverrides` (`src/documents/actor/actor.svelte.ts:1625-1639`) resolve the final mode from counts. |
| `rollModeCounts` | `{ override: { value, source }, advantages: { count, suppressed, sources }, disadvantages: { … } }` | override nulls, counts 0, suppressed false, sources `[]` | derived (`persisted: false`, `src/dataModels/common.ts:71-93`) | `RollModeField` effect hooks; `prepareRollOverrides` (step 12i). |

Note the inconsistency: inside `rolls.*` the whole block is non-persisted (the parent `SchemaField` is `persisted: false`), so there `expertiseDice`, `maxRoll`, `minRoll` and `rollMode` are derived too, starting from defaults on every load.

## abilities

`Map<abl, …>` with `initialKeys` = keys of `CONFIG.A5E.abilities`: `str`, `dex`, `con`, `int`, `wis`, `cha` (`src/dataModels/actor/common.ts:21-61`, `src/config.ts:152-159`).

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `abilities.<abl>.value` | Number int | 10 | stored, then raised in memory | Stored: sheet. In memory, step 11a adds "base" ability bonuses from `system.bonuses.abilities` (`src/documents/actor/actor.svelte.ts:869-877`); Active Effects on this key apply in the initial phase. The prepared value is the final score. |
| `abilities.<abl>.mod` | Number int | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:25-31`) | **No A5E code writes it for characters.** It is filled as a side effect of `getRollData()`, which replaces `system.abilities.<abl>` with a copy whose `mod = check.mod` (`src/documents/actor/actor.svelte.ts:2113-2119`; mechanism and evidence in [01](01-orientation.md)). Read `check.mod` instead. |
| `abilities.<abl>.check.mod` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:33-38`) | Step 11b: `floor((value - 10) / 2)` (`src/documents/actor/actor.svelte.ts:880-884`). |
| `abilities.<abl>.check.*` | [d20 block] | | | |
| `abilities.<abl>.save.proficient` | Bool | false | stored | Sheet; proficiency grants (`src/dataModels/item/Grants/ProficiencyGrant.ts:127-131`); unapplying a grant clears it (`src/managers/ActorGrantsManager.ts:787-790`). |
| `abilities.<abl>.save.mod` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:44-49`) | Step 11b: `check.mod + (proficient ? prof : 0)` (`src/documents/actor/actor.svelte.ts:885`). |
| `abilities.<abl>.save.*` | [d20 block] | | | |
| `abilities.<abl>.check.deterministicBonus` | number | — | runtime-only | Step 11c: `mod` + ability check bonus formula, evaluated (`src/documents/actor/actor.svelte.ts:894-915`). Falls back to `mod`. |
| `abilities.<abl>.save.deterministicBonus` | number | — | runtime-only | Step 11c, same for saves. |

## attributes

Character-only fields come from `src/dataModels/actor/CharacterDataModel.ts:21-79`; the rest from the shared `attributes()` fragment (`src/dataModels/actor/common.ts:63-262`).

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `attunement.current` | Number int | 0 | stored, overwritten | Step 12b: count of items with `requiresAttunement && attuned` (`src/documents/actor/actor.svelte.ts:968-971`). Defined `src/dataModels/actor/CharacterDataModel.ts:23`. |
| `attunement.max` | Number int | 3 | stored | Sheet / Active Effects. `src/dataModels/actor/CharacterDataModel.ts:24`. |
| `exertion.current` | Number int | 0 | stored | Sheet; rest restores it to `exertion.max` when `recoverOnRest` (`src/managers/RestManager.ts:187-194`); psionic spell-point consumption for a `psyknight` starting class (`src/managers/ResourceConsumptionManager.ts:191-193`); `recoverExertionUsingHitDice` (`src/documents/actor/actor.svelte.ts:2329-2357`). `src/dataModels/actor/CharacterDataModel.ts:27-32`. |
| `exertion.max` | Number int | 0 | stored, overwritten | Step 12d `prepareMaxExertion` (`src/documents/actor/actor.svelte.ts:979`, `src/documents/actor/actor.svelte.ts:1345-1368`). The stored value is used as the baseline when there is no class item or no exertion pool grant. `src/dataModels/actor/CharacterDataModel.ts:33-38`. |
| `exertion.recoverOnRest` | Bool | true | stored | Sheet / Active Effects; read by `src/managers/RestManager.ts:189`. `src/dataModels/actor/CharacterDataModel.ts:39`. |
| `favorPoints.current` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:42-47`. |
| `favorPoints.max` | Number int | 0 | stored, overwritten | Step 12e: `= abilities.cha.mod` (`src/documents/actor/actor.svelte.ts:980-984`). Can be negative. `src/dataModels/actor/CharacterDataModel.ts:48-53`. |
| `hitDice.<d6\|d8\|d10\|d12>.current` | Number int, min 0 | 0 | stored, overwritten (with hit-dice automation) | Step 12c merges `HitDiceManager.bySize` over the stored object (`src/documents/actor/actor.svelte.ts:974-977`, `src/managers/HitDiceManager.ts:65-89`). With automation, sizes come from class items (`current = classLevels - hp.hitDiceUsed`), and sizes no class uses keep their stored values. Without automation the stored values stand and are spent by `consumeHitDice` (`src/managers/HitDiceManager.ts:91-104`). Schema `src/dataModels/actor/CharacterDataModel.ts:55-60`, `src/dataModels/actor/common.ts:264-278`. |
| `hitDice.<size>.total` | Number int, min 0 | 0 | as above | As above (`total = classLevels`). |
| `keyKnowledge` | Number int | 0 | stored | Sheet (interaction footer). `src/dataModels/actor/CharacterDataModel.ts:61-66`. |
| `projectName` | String | `''` | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:67`. |
| `projectTime` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:68-73`. |
| `religiousFavors` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:74-79`. |
| `ac.baseFormula` | String (roll formula) | `'10 + @dex.mod'` | stored | Sheet (armor class dialog) / Active Effects (final phase, override only: `src/documents/activeEffect/utils/modifyDerivedOptions.ts:5`). Evaluated at step 15 (`src/documents/actor/actor.svelte.ts:1011-1014`). `src/dataModels/actor/common.ts:65`. |
| `ac.value` | Number int | 0 | stored, overwritten | Step 15 `prepareArmorClass` (`src/documents/actor/actor.svelte.ts:1078-1084`). The stored copy is never maintained (0 in every sample). `src/dataModels/actor/common.ts:66`. |
| `ac.changes` | object | — | runtime-only | Stub at step 5 (`src/documents/actor/actor.svelte.ts:633-636`), rebuilt at step 11j (`src/documents/actor/actor.svelte.ts:956`, `src/documents/actor/actor.svelte.ts:1105-1161`), finalised at step 15. Shape: `{ override: { name, mode, value, id? or formula? }, bonuses: { components: [{ name, id, mode, value }], value } }`. `mode` uses `CONFIG.A5E.ARMOR_MODES` (`src/config.ts:26-28`: `OVERRIDE` is 2). |
| `concentration.limit` | Number int | 1 | stored | Sheet. No reader in prep. `src/dataModels/actor/common.ts:69`. |
| `concentration.sources` | Set<String> | `[]` | stored | Concentration tracking. `src/dataModels/actor/common.ts:70-73`. |
| `concentration.proficient` | Bool | false | stored | Sheet; proficiency grants (`src/dataModels/item/Grants/ProficiencyGrant.ts:129-130`). `src/dataModels/actor/common.ts:74`. |
| `concentration.*` | [d20 block] | | | `src/dataModels/actor/common.ts:75`; roll overrides at `src/documents/actor/actor.svelte.ts:1763-1797`. |
| `death.proficient` | Bool | **true** | stored | Proficiency grants (`src/dataModels/item/Grants/ProficiencyGrant.ts:128`). `src/dataModels/actor/common.ts:78`. |
| `death.success` | Number int | 0 | stored | `updateDeathSavingThrowFigures` (`src/documents/actor/actor.svelte.ts:2263-2286`); reset to 0 when HP rises from 0 (`src/documents/actor/actor.svelte.ts:4013-4021`). `src/dataModels/actor/common.ts:79-84`. |
| `death.failure` | Number int | 0 | stored | As above. `src/dataModels/actor/common.ts:85-90`. |
| `hp.value` | Number int | 10 | stored | Sheet; `applyDamage`/`applyHealing` and the bulk variants (`src/documents/actor/actor.svelte.ts:1922-2087`); long rest (`src/managers/RestManager.ts:230-236`); a natural 20 death save sets 1 (`src/documents/actor/actor.svelte.ts:2280`). Clamped at 0 in `_preUpdateCreature` (`src/documents/actor/actor.svelte.ts:4004-4006`). `src/dataModels/actor/common.ts:93-98`. |
| `hp.baseMax` | Number int | 10 | stored | Sheet. Used only when hit-point automation is off (`src/documents/actor/actor.svelte.ts:1372-1374`). `src/dataModels/actor/common.ts:99-104`. |
| `hp.temp` | Number int | 0 | stored | Damage/healing; clamped to 0 (`src/documents/actor/actor.svelte.ts:4009-4011`). `src/dataModels/actor/common.ts:105-110`. |
| `hp.bonus` | Number int | 0 | stored | Sheet; reset to 0 by a long rest (`src/managers/RestManager.ts:234-235`). Added to max in both HP paths (`src/documents/actor/actor.svelte.ts:1373-1374`, `src/documents/actor/actor.svelte.ts:1380-1384`). `src/dataModels/actor/common.ts:111-116`. |
| `hp.max` | Number int | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:117-123`) | Steps 11f and 12f (`src/documents/actor/actor.svelte.ts:1164-1173`, `src/documents/actor/actor.svelte.ts:1371-1386`); final-phase Active Effects (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:8`). |
| `initiative.ability` | String | `'dex'` | stored | Sheet. `src/dataModels/actor/common.ts:126`. |
| `initiative.*` | [d20 block] | | | `src/dataModels/actor/common.ts:129`. |
| `maneuverDC` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:131-136`) | Step 11d (`src/documents/actor/actor.svelte.ts:917-932`); `null` if the formula fails. |
| `movement.<burrow\|climb\|fly\|swim\|walk>.distance` | Number int, min 0 | 0 | stored, raised in memory | Stored: sheet. In memory: step 11h movement bonuses (`src/documents/actor/actor.svelte.ts:1269-1299`), then final-phase Active Effects. `src/dataModels/actor/common.ts:137-187`. |
| `movement.<type>.unit` | String | `'feet'` | stored | Sheet / Active Effects. |
| `movement.traits.hover` | Bool | false | stored | Sheet / Active Effects. `src/dataModels/actor/common.ts:188-190`. |
| `senses.<blindsight\|darkvision\|tremorsense\|truesight>.distance` | Number int, min 0 | 0 | stored, raised in memory | Step 11i (`src/documents/actor/actor.svelte.ts:1303-1338`), then final-phase Active Effects. `src/dataModels/actor/common.ts:192-234`. |
| `senses.<sense>.unit` | String | `'feet'` | stored | Step 11i may set `'unlimited'` in memory (`src/documents/actor/actor.svelte.ts:1313-1317`). |
| `senses.blindsight.otherwiseBlind` | Bool | false | stored | Sheet. `src/dataModels/actor/common.ts:202`. |
| `inspiration` | Bool | false | stored | `toggleInspiration` (`src/documents/actor/actor.svelte.ts:2523-2535`). `src/dataModels/actor/common.ts:235`. |
| `prof` | Number | 1 | derived (`persisted: false`, `src/dataModels/actor/common.ts:236`) | Step 6b: `max(2, floor((levels.character + 7) / 4))` (`src/documents/actor/actor.svelte.ts:659`). |
| `corruption` | Number int | 0 | stored | Sheet. `src/dataModels/actor/common.ts:237-242`. |
| `fatigue` | Number int | 0 | stored | Rest (`src/managers/RestManager.ts:111-128`); natural 1 on a death save (`src/documents/actor/actor.svelte.ts:2277`); consumers capped at 7 (`src/managers/ResourceConsumptionManager.ts:172-173`). `src/dataModels/actor/common.ts:243-248`. |
| `inebriated` | Number int | 0 | stored | Rest (`src/managers/RestManager.ts:139`). `src/dataModels/actor/common.ts:249-254`. |
| `strife` | Number int | 0 | stored | As fatigue (`src/managers/RestManager.ts:119`, `src/documents/actor/actor.svelte.ts:2278`). `src/dataModels/actor/common.ts:255-260`. |
| `spellcasting` | String (ability key) | `'int'` | stored | Sheet; class grant application sets it to the class's casting ability at class level 1 for the starting class (`src/managers/ActorGrantsManager.ts:540-547`). `src/dataModels/actor/common.ts:261`. |
| `spellDC` | number | — | runtime-only | Step 11e (`src/documents/actor/actor.svelte.ts:934-949`); final-phase Active Effects (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:10`). **Not in the schema** (written under `@ts-expect-error`). |

## skills

`Map<skill, …>` with `initialKeys` = keys of `CONFIG.A5E.skills`, 21 skills: `acr ani arc ath cul dec eng his ins itm inv med nat prc prf per rel sci slt ste sur` (`src/dataModels/actor/common.ts:396-442`, `src/config.ts:1411-1433`). A new skill entry's default `ability` comes from `CONFIG.A5E.skillDefaultAbilities` (`src/dataModels/actor/common.ts:391-394`, `src/config.ts:1481-1503`), falling back to `int`.

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `skills.<skill>.ability` | String (ability key, or a string starting `@attributes.spellcasting`) | per-skill default (above) | stored, resolved in memory | Sheet (skill config dialog). Step 11g replaces a value starting `@attributes.spellcasting` with `attributes.spellcasting` and an empty value with the default (`src/documents/actor/actor.svelte.ts:1187-1194`). `src/dataModels/actor/common.ts:399`. |
| `skills.<skill>.proficient` | Number int 0-2 (0 none, 1 proficient, 2 expertise) | 0 | stored | Sheet; proficiency grants write 1, or 2 when the grant is configured as expertise (`src/dataModels/item/Grants/ProficiencyGrant.ts:132-138`). `src/dataModels/actor/common.ts:400-406`. |
| `skills.<skill>.specialties` | Array<String> | `[]` | stored | Sheet; skill specialty grants (`src/dataModels/item/Grants/SkillSpecialtyGrant.ts:119`). `src/dataModels/actor/common.ts:407-410`. |
| `skills.<skill>.bonuses.check` | String | `''` | stored, **legacy** | No reader in `src/documents`, `src/managers`, `src/dice` or `src/utils` (repo grep); removed from the Active Effect key list (`src/documents/activeEffect/utils/modifyBaseOptions.ts:282`). Superseded by `system.bonuses.skills`. `''` in every sample. `src/dataModels/actor/common.ts:412`. |
| `skills.<skill>.bonuses.passive` | Number int | 0 | stored, **legacy** | Same (`src/documents/activeEffect/utils/modifyBaseOptions.ts:283`). 0 in every sample. `src/dataModels/actor/common.ts:413`. |
| `skills.<skill>.mod` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:415-420`) | Step 11g: proficiency part only (2 × prof, prof, floor(prof / 2) with Jack of All Trades, or 0) (`src/documents/actor/actor.svelte.ts:1181-1186`). It does **not** include the ability modifier. |
| `skills.<skill>.deterministicBonus` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:421-426`) | Step 11g: `mod` + skill check bonus formula (BonusesManager, with the ability included) (`src/documents/actor/actor.svelte.ts:1219-1238`). |
| `skills.<skill>.passive` | Number | 0 | derived (`persisted: false`, `src/dataModels/actor/common.ts:427-432`) | Step 11g: `10 + mod + abilities[ability].check.deterministicBonus + passive bonus formula` (`src/documents/actor/actor.svelte.ts:1251-1266`); `null` on error. |
| `skills.<skill>.*` | [d20 block] | | | `src/dataModels/actor/common.ts:433`. `expertiseDice` gains grant dice at step 11g (`src/documents/actor/actor.svelte.ts:1197-1216`); `rollMode` resolved at step 12i (`src/documents/actor/actor.svelte.ts:1706-1724`). |

The exact skill formulas are in [06](06-derived-calculations.md).

## bonuses

Concept: a **bonus** is a stored, named formula with a context that says when it applies (which abilities, which attack types …). It is the system's main way to add numbers, and it is evaluated at prepare time or roll time by `BonusesManager` ([05](05-grants-and-bonuses.md)).

`src/dataModels/actor/common.ts:280-295`. Each collection is a `TypedObjectField`: `Map<bonusId, entry>`, where the key is a random id.

| Path | Entry schema | Default | Status | Writer |
|---|---|---|---|---|
| `bonuses.abilities.<id>` | base + `context: { abilities: Array<String>, types: Array<String> (default ['check','save']), requiresProficiency: Bool }` | — (empty collection) | stored | Sheet bonus dialogs (`addBonus`, `deleteBonus`, `duplicateBonus`: `src/documents/actor/actor.svelte.ts:3036-3047`, `src/documents/actor/actor.svelte.ts:3338-3371`); grant application (`src/dataModels/item/Grants/AbilityGrant.ts:120`). `types` may include `'base'` for score increases applied at step 11a. Schema `src/dataModels/actor/Bonuses.ts:32-37`, `src/dataModels/actor/Contexts.ts:10-29`. |
| `bonuses.attacks.<id>` | base + `context: { attackTypes, spellLevels: Array<String>, requiresProficiency: Bool }` | — | stored | Same; `src/dataModels/item/Grants/AttackGrant.ts:121`. `src/dataModels/actor/Bonuses.ts:39-44`, `src/dataModels/actor/Contexts.ts:39-51`. |
| `bonuses.damage.<id>` | base + `damageType: String ('')` + `context: { attackTypes, damageTypes, spellLevels: Array<String>, isCritBonus: Bool }` | — | stored | Same; `src/dataModels/item/Grants/DamageGrant.ts:88`. `src/dataModels/actor/Bonuses.ts:46-52`, `src/dataModels/actor/Contexts.ts:61-74`. |
| `bonuses.exertion.<id>` | base only | — | stored | Same; `src/dataModels/item/Grants/ExertionGrant.ts:104`. Read at step 12d. `src/dataModels/actor/Bonuses.ts:54-58`. |
| `bonuses.healing.<id>` | base + `healingType: String ('healing')` + `context: { healingTypes (default ['healing']), spellLevels }` | — | stored | Same; `src/dataModels/item/Grants/HealingGrant.ts:88`. `src/dataModels/actor/Bonuses.ts:60-66`, `src/dataModels/actor/Contexts.ts:80-89`. |
| `bonuses.hitPoint.<id>` | base + `context: { perLevel: Bool }` | — | stored | Same; `src/dataModels/item/Grants/HitPointGrant.ts:84`. Read at steps 11f and 12f. `src/dataModels/actor/Bonuses.ts:68-73`, `src/dataModels/actor/Contexts.ts:98-102`. |
| `bonuses.initiative.<id>` | base + `context: { abilities, skills: Array<String> }` | — | stored | Same; `src/dataModels/item/Grants/InitiativeGrant.ts:86`. `src/dataModels/actor/Bonuses.ts:75-80`, `src/dataModels/actor/Contexts.ts:112-121`. |
| `bonuses.movement.<id>` | base + `unit: String ('feet')` + `context: { movementTypes: Array<String>, isHover: Bool }` | — | stored | Same; `src/dataModels/item/Grants/MovementGrant.ts:118`. Read at step 11h. `src/dataModels/actor/Bonuses.ts:82-88`, `src/dataModels/actor/Contexts.ts:130-139`. |
| `bonuses.senses.<id>` | base + `unit: String ('feet')` + `context: { senses: Array<String>, otherwiseBlind: Bool }` | — | stored | Same; `src/dataModels/item/Grants/SensesGrant.ts:121`. Read at step 11i. `src/dataModels/actor/Bonuses.ts:90-96`, `src/dataModels/actor/Contexts.ts:149-158`. |
| `bonuses.skills.<id>` | base + `context: { skills: Array<String>, passiveOnly: Bool, requiresProficiency: Bool }` | — | stored | Same; `src/dataModels/item/Grants/SkillGrant.ts:120`. Read at step 11g. `src/dataModels/actor/Bonuses.ts:98-103`, `src/dataModels/actor/Contexts.ts:165-175`. |
| `bonuses.maneuverDC` | String (formula) | `''` | stored | Sheet. Added at step 11d. `src/dataModels/actor/common.ts:292`. |
| `bonuses.spellDC` | String (formula) | `''` | stored | Sheet. Added at step 11e and in spell book stats. `src/dataModels/actor/common.ts:293`. |

"base" = `baseBonusData()` (`src/dataModels/actor/Bonuses.ts:15-30`):

| Field | Type | Default | Status |
|---|---|---|---|
| `defaultLabel` | String | `''` | derived (`persisted: false`), but no actor code writes it: `''` in every sample. |
| `default` | Bool | true | stored (pre-selected in roll dialogs) |
| `formula` | String | `''` | stored |
| `label` | String | `''` | stored |
| `img` | String | `'icons/svg/upgrade.svg'` | stored |

In memory, an Active Effect change with key `flags.a5e.effects.bonuses.<type>` adds a bonus entry under a fresh random id at `system.bonuses.<type>.<randomId>` (`src/documents/activeEffect/ae.svelte.ts:130-137`). So a prepared actor can carry bonus entries that are not in stored data, and their ids change on every preparation. None of the five samples has one (stored and derived id sets are identical). Unapplying a grant deletes the stored bonus it created (`src/managers/ActorGrantsManager.ts:741`, `src/managers/ActorGrantsManager.ts:750`).

## proficiencies

`src/dataModels/actor/common.ts:323-346`. All stored `Array<String>`, default `[]`, of config keys.

| Path | Writer |
|---|---|
| `proficiencies.armor` | Sheet (`configureArmorProficiencies`, `src/documents/actor/actor.svelte.ts:3103-3114`); proficiency grants (propertyKey `src/utils/prepareProficiencyConfigObject.ts:6`). |
| `proficiencies.languages` | Sheet; proficiency and trait grants (`src/utils/prepareProficiencyConfigObject.ts:16`, `src/utils/prepareTraitGrantConfigObject.ts:41`). |
| `proficiencies.tools` | Sheet; proficiency grants (`src/utils/prepareProficiencyConfigObject.ts:35`). |
| `proficiencies.traditions` | Sheet (maneuver traditions); proficiency grants (`src/utils/prepareProficiencyConfigObject.ts:11`). |
| `proficiencies.weapons` | Sheet; proficiency grants (`src/utils/prepareProficiencyConfigObject.ts:40`). |

Proficiency grants merge their selections into these arrays (`src/dataModels/item/Grants/ProficiencyGrant.ts:139-150`). Saving-throw and skill proficiencies are not here: they live on `abilities.<abl>.save.proficient` and `skills.<skill>.proficient`.

## traits

`src/dataModels/actor/common.ts:462-494`.

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `traits.size` | String (size key) | `'med'` | stored | Sheet; trait grants (`src/utils/prepareTraitGrantConfigObject.ts:46`). A change also resizes the prototype token unless disabled (`src/documents/actor/actor.svelte.ts:4023-4048`). |
| `traits.alignment` | Array<String> | `[]` | stored | Sheet; trait grants (`src/utils/prepareTraitGrantConfigObject.ts:6`). |
| `traits.conditionImmunities` | Array<String> | `[]` | stored | Sheet; trait grants; in memory, `flags.a5e.effects.conditionImmunities.all` effects (`src/documents/activeEffect/ae.svelte.ts:126-128`). |
| `traits.conditionResistances.<id>` | Map of `{ condition: String, custom: Bool, …conditionResistanceRollModification }` | `{}` | stored | Sheet; trait grants (`src/utils/prepareTraitGrantConfigObject.ts:16`); in memory, `flags.a5e.effects.conditionResistances` effects add entries under random ids (`src/documents/activeEffect/ae.svelte.ts:104-118`). The roll-modification part is the [d20 block] with `expertiseDice` as a plain int 0-6 and `bonus` as an int (`src/dataModels/common.ts:98-114`). |
| `traits.damageImmunities` | Array<String> | `[]` | stored | Sheet; trait grants (`src/dataModels/item/Grants/TraitGrant.ts:169` upgrades resistances to immunities); in memory, `…damageImmunities.all` effects. |
| `traits.damageResistances` | Array<String> | `[]` | stored | Sheet; trait grants (`src/dataModels/item/Grants/TraitGrant.ts:149-172`); in memory, `…damageResistances.all`. |
| `traits.damageVulnerabilities` | Array<String> | `[]` | stored | Sheet; trait grants; in memory, `…damageVulnerabilities.all`. |

## details

Character-only fields `src/dataModels/actor/CharacterDataModel.ts:82-111`, plus `bio` and `creatureTypes` from `src/dataModels/actor/common.ts:308-314`. All stored.

| Path | Type | Default | Writer / notes |
|---|---|---|---|
| `details.level` | Number int | 1 | Sheet. Used as the character level **only when class automation is off** (`src/documents/actor/actor.svelte.ts:681-688`). Every sample stores 1 while its real level is 9; use `actor.levels.character`. `src/dataModels/actor/CharacterDataModel.ts:96-101`. |
| `details.xp` | Number int | 0 | Sheet; party `distributeXP` (`src/documents/actor/actor.svelte.ts:3552-3582`). `src/dataModels/actor/CharacterDataModel.ts:111`. |
| `details.prestige` | Number int | 1 | Sheet. `src/dataModels/actor/CharacterDataModel.ts:107`. |
| `details.archetype`, `.background`, `.classes`, `.culture`, `.destiny`, `.heritage` | String | `''` | **Legacy free text.** The system reads origin data from items (`actor.classes`, `actor.culture`, `actor.heritage` getters, `src/documents/actor/actor.svelte.ts:371-395`); these strings are only removed from the Active Effect key list (`src/documents/activeEffect/utils/modifyBaseOptions.ts:289-302`). Empty in every sample. |
| `details.age`, `.appearance`, `.eyeColor`, `.gender`, `.hairColor`, `.skinColor` | String | `''` | Sheet (player text). |
| `details.height`, `.weight` | String | `''` | Sheet; `rollHeightAndWeight` writes `5' 9"`-style and `150 lbs.`-style strings (`src/documents/actor/actor.svelte.ts:407-444`). |
| `details.heightFormula`, `.weightFormula` | String (formula) | `''` | Sheet. Fall back to the heritage item's formulas (`src/documents/actor/actor.svelte.ts:397-405`). |
| `details.bonds`, `.flaws`, `.ideals`, `.goals`, `.notes` | HTML | `''` | Sheet (player text). |
| `details.bio` | String | `''` | Sheet (player text). `src/dataModels/actor/common.ts:309`. |
| `details.creatureTypes` | Array<String> | `[]` | Sheet; trait grants (`src/utils/prepareTraitGrantConfigObject.ts:21`). `src/dataModels/actor/common.ts:310-313`. |

## classes

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `classes.startingClass` | String (class slug) | `''` | stored | Set to the first class item's slug when it is added to an actor with no classes (`src/documents/item/item.svelte.ts:1721-1726`); follows that class's slug changes (`src/documents/item/item.svelte.ts:1850-1857`); cleared when it is deleted (`src/documents/item/item.svelte.ts:2050-2056`). Read by `isStartingClass` (`src/documents/item/item.svelte.ts:264-271`), class grant application (`src/managers/ActorGrantsManager.ts:543`) and psionic consumption (`src/managers/ResourceConsumptionManager.ts:191`). `src/dataModels/actor/CharacterDataModel.ts:114-116`. |

The class items themselves are embedded items, not part of `system`: see [03](03-item-schemas.md).

## currency and supply

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `currency.cp`, `.sp` | Number int (nullable) | 0 | stored | Sheet; currency grants (`src/dataModels/item/Grants/CurrencyGrant.ts:68-71`); party `distributeCoins` (`src/documents/actor/actor.svelte.ts:3457-3550`). `src/dataModels/actor/common.ts:299-300`. |
| `currency.ep`, `.gp`, `.pp`, `.cr` | Number int, not nullable | 0 | stored | Same. `src/dataModels/actor/common.ts:301-304`. |
| `supply` | Number int | 0 | stored | Sheet; rests consume it before falling back to supply items (`src/managers/RestManager.ts:163-166`). The total shown includes equipped supply objects: `actor.totalSupply` (`src/documents/actor/actor.svelte.ts:447-462`). `src/dataModels/actor/CharacterDataModel.ts:200-205`. |

`actor.inventory.currency` wraps `system.currency` in a `Currency` object (`src/documents/actor/ActorInventory.ts:10-18`); `actor.inventory.allCurrency` adds container items' currency (`src/documents/actor/ActorInventory.ts:25-35`).

## resources

Concept: a **discriminated union**. `resources` is a `MappingField` of `TypedSchemaField(RESOURCE_DATA_TYPES)` (`src/dataModels/actor/common.ts:348-353`): each entry's `type` string picks which of four schemas validates it, like a record type choosing a page layout (`src/dataModels/fields/ResourcesField.ts:350-355`). Keyed by slug. Behaviour (use, recharge, roll data) is in [04](04-resources.md).

| Type | Fields (all stored unless marked) | Defined at |
|---|---|---|
| all | `name` String `'New Resource'`; `slug` String `''`; `per` String `'longRest'`, choices `CONFIG.A5E.resourceRecoveryOptions` (shortRest, longRest, recharge, countdown, round, turn, minute, hour, day, week …, `src/config.ts:1125`); `grantedBy` String `''` **derived** (`persisted: false`) | `src/dataModels/fields/ResourcesField.ts:11-26` |
| `counter` | `value` Number 0 | `src/dataModels/fields/ResourcesField.ts:28-32` |
| `dice` | `size` Number 1; `denom` Number 4; `modifiers` Set<String>; `defaultDie { size 1, denom 4 }`; `value` Number 0; `max` String `''` (formula); `consumeType` String `'none'` (none, number, size); `useType` String `'decrement'` (decrement, increment) | `src/dataModels/fields/ResourcesField.ts:34-61`, `src/config/registerResourcesConfig.ts:15-24` |
| `item` | `itemId` String `''` | `src/dataModels/fields/ResourcesField.ts:63-67` |
| `uses` | `value` Number 0; `max` String `''` (formula, for example `@prof`) | `src/dataModels/fields/ResourcesField.ts:69-74` |

Writers:

- **Stored**: the sheet; resource-grant application writes `{ name, type }` at `system.resources.<slug>` (`src/dataModels/item/Grants/ResourceGrants.ts:110-125`); using and recharging resources (`src/dataModels/fields/ResourcesField.ts` `useResource` methods; `rechargeGenericResource`, `src/documents/actor/actor.svelte.ts:2290-2322`).
- **In memory**, step 12h `prepareResources` (`src/documents/actor/actor.svelte.ts:1543-1618`): for every `resource` grant (applied or not), the entry at `grant.config.slug` (or the slugified grant name) is rebuilt as a resource model from the stored entry merged with the grant's name, slug, type and the level-table row for the current level (`max`, `per`, die size …), and gets `grantedBy = <granting item uuid>`. So a prepared actor can have **more** resources than are stored: the Herald 9 sample stores 2 and has 5 after preparation.
- The merge is `foundry.utils.mergeObject(resources[slug] ?? {}, …)` where `resources = this._source.system.resources` (`src/documents/actor/actor.svelte.ts:1557`, `src/documents/actor/actor.svelte.ts:1605-1610`). Foundry core's `mergeObject` modifies its first argument by default (Foundry core behaviour, not in this source), so for resources that already have a stored entry this also writes the grant's values into the in-memory `_source`. An export made with `toObject()` can therefore show grant-derived `max`/`per` in the "stored" copy that the database may not hold.

## spellBooks

`TypedObjectField(SchemaField(spellBookSchema))`, keys must be valid Foundry ids (`src/dataModels/actor/common.ts:444-460`). Default: one book under a random id with `default: true` (`src/dataModels/actor/common.ts:449-458`). Every sample has exactly one.

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `spellBooks.<id>._id` | DocumentId | random | stored | `SpellBookManager.add` (`src/managers/SpellBookManager.ts:51-60`). `src/dataModels/actor/SpellBook.ts:7-11`. |
| `spellBooks.<id>.name` | String | `'New Spell Book'` | stored | Sheet. `src/dataModels/actor/SpellBook.ts:12-16`. |
| `spellBooks.<id>.img` | String | `'icons/svg/book.svg'` | stored | Sheet. `src/dataModels/actor/SpellBook.ts:17-20`. |
| `spellBooks.<id>.default` | Bool | false (true for the initial book) | stored | `add` makes the first book default; `delete` promotes another (`src/dataModels/actor/SpellBook.ts:200-214`). |
| `spellBooks.<id>.config.ability` | String | `'default'` (= use `attributes.spellcasting`) | stored | Sheet. `src/dataModels/actor/SpellBook.ts:27`. |
| `spellBooks.<id>.config.disableSpellConsumers` | Bool | false | stored | Sheet. |
| `spellBooks.<id>.config.showArtifactCharges`, `.showSpellInventions`, `.showSpellPoints` | Bool | false | stored | Sheet. |
| `spellBooks.<id>.config.showSpellSlots` | Bool | true | stored | Sheet. `src/dataModels/actor/SpellBook.ts:48-52`. |
| `spellBooks.<id>.slug` | string | — | runtime-only | Step 13: `slugify('spellbook-' + name)` (`src/dataModels/actor/SpellBook.ts:103`). |
| `spellBooks.<id>.spells` | `Collection<id, spell Item>` | — | runtime-only | Step 13: spell items whose `system.spellBook` is this id (`src/dataModels/actor/SpellBook.ts:91-101`). |
| `spellBooks.<id>.stats` | `{ ability, dc, mod }` | — | runtime-only | Step 13: `dc = 8 + prof + bonuses.spellDC + abilities[ability].check.mod` (fallback 10), `mod = check.mod` (`src/dataModels/actor/SpellBook.ts:108-138`). |

Grant application also creates books: spell grants (`src/dataModels/item/Grants/SpellGrant.ts:123`) and class grant application (`src/managers/ActorGrantsManager.ts:573-574`).

At step 13 the manager **replaces** each `system.spellBooks[id]` plain object with a `SpellBook` data-model instance (`src/managers/SpellBookManager.ts:15-29`), which is why the prepared values carry `slug`, `spells` and `stats` while stored data does not. The same instances are reachable as `actor.spellBooks` (a `Map`).

## spellResources

`src/dataModels/actor/CharacterDataModel.ts:119-199`. With spell-resource automation on (the default when the actor has a class), the maxima come from class items; see step 12g in [01](01-orientation.md) and the formulas in [06](06-derived-calculations.md).

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `spellResources.slots.<1..9>.current` | Number, min 0 | 0 | stored | Sheet; spell-slot consumption (`src/managers/ResourceConsumptionManager.ts:187-189`); rests (`src/managers/RestManager.ts:262-264`). `src/dataModels/actor/CharacterDataModel.ts:171-176`. |
| `spellResources.slots.<n>.max` | Number, nullable, min 0 | 0 | stored, overwritten | Step 12g. With automation the in-memory max is reset to 0 and rebuilt (`src/documents/actor/actor.svelte.ts:1411-1413`); without it `max = override or 0` (`src/documents/actor/actor.svelte.ts:1397-1399`). Either way the stored value is never used (0 in every sample). `src/dataModels/actor/CharacterDataModel.ts:177-182`. |
| `spellResources.slots.<n>.override` | Number, min 0 | 0 | stored | Sheet. A non-zero override replaces the computed max (`src/documents/actor/actor.svelte.ts:1446`). `src/dataModels/actor/CharacterDataModel.ts:183-188`. |
| `spellResources.points.current` | Number int | 0 | stored | Spell-point consumption (`src/managers/ResourceConsumptionManager.ts:194-196`); rests (`src/managers/RestManager.ts:252-256`); `recoverPsionicPointsUsingHitDice` (`src/documents/actor/actor.svelte.ts:2360-2387`). `src/dataModels/actor/CharacterDataModel.ts:149-154`. |
| `spellResources.points.max` | Number, nullable, min 0 | 0 | stored, overwritten | Step 12g (`src/documents/actor/actor.svelte.ts:1401`, `src/documents/actor/actor.svelte.ts:1414`, `src/documents/actor/actor.svelte.ts:1450-1456`, `src/documents/actor/actor.svelte.ts:1526`). `src/dataModels/actor/CharacterDataModel.ts:155-160`. |
| `spellResources.points.override` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:161-166`. |
| `spellResources.inventions.current`, `.override` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:134-147`. |
| `spellResources.inventions.max` | number | — | runtime-only | Step 12g (`src/documents/actor/actor.svelte.ts:1403`, `src/documents/actor/actor.svelte.ts:1416`, `src/documents/actor/actor.svelte.ts:1458-1466`, `src/documents/actor/actor.svelte.ts:1528`). **Not in the schema.** |
| `spellResources.artifactCharges.current` | Number int | 0 | stored | Artifact-charge consumption (`src/managers/ResourceConsumptionManager.ts:198-203`). `src/dataModels/actor/CharacterDataModel.ts:120-126`. |
| `spellResources.artifactCharges.override` | Number int | 0 | stored | Sheet. `src/dataModels/actor/CharacterDataModel.ts:127-132`. |
| `spellResources.artifactCharges.max` | number | — | runtime-only | Step 12g (`src/documents/actor/actor.svelte.ts:1405`, `src/documents/actor/actor.svelte.ts:1418`, `src/documents/actor/actor.svelte.ts:1468-1475`, `src/documents/actor/actor.svelte.ts:1530`). **Not in the schema.** |
| `spellResources.maxSpellLevel` | `{ <classSlug>: number }` | — | runtime-only | Step 12g, automation path only (`src/documents/actor/actor.svelte.ts:1533-1539`): filled only for classes whose `casting.maxLevel` is set (reference-table casters such as spell-point or invention classes, `src/documents/item/item.svelte.ts:639-654`). `{}` in every sample. |
| `spellResources.maxPrepared` | Number int | 0 | stored | Sheet input (`src/view/sheets/components/actor/ActorSpellsFooter.svelte:82-83`). `getMaxPreparedSpells` returns it when non-zero (`src/utils/getMaxPreparedSpells.ts:6-9`). `src/dataModels/actor/CharacterDataModel.ts:193-198`. |

Bug worth knowing: `getMaxPreparedSpells`'s fallback skips every item, because `item.type !== 'class' || item.type !== 'archetype'` is always true (`src/utils/getMaxPreparedSpells.ts:12`). So the class `maxPreparedFormula` is never used and the stored `maxPrepared` is the only source of the number.

## rolls

`rolls` is a `SchemaField` with `persisted: false` (`src/dataModels/actor/CharacterDataModel.ts:118`), so everything under it is **derived**: it never reaches the database and starts from defaults every preparation. It exists as a target for Active Effects and roll-override grants (concept: a scratch area for per-roll-type modifiers).

| Path | Content | Writer |
|---|---|---|
| `rolls.attack.<meleeSpellAttack\|meleeWeaponAttack\|rangedSpellAttack\|rangedWeaponAttack>.incoming` | [d20 block] (attacks made **against** this actor) | Active Effects. `src/dataModels/actor/common.ts:356-382`. |
| `rolls.attack.<type>.outgoing` | [d20 block] (attacks this actor makes) | Active Effects; step 12i roll-mode and expertise grants (`src/documents/actor/actor.svelte.ts:1726-1761`). |
| `rolls.death` | [d20 block] | Active Effects; step 12i (`src/documents/actor/actor.svelte.ts:1799-1830`). `src/dataModels/actor/common.ts:383-388`. |

How rolls consume these is in [07](07-roll-time-math.md).

## grants (legacy)

| Path | Type | Default | Status | Writer / reader |
|---|---|---|---|---|
| `grants.<id>` | `RecordField(DocumentIdField → ObjectField)`: any object | `{}` | stored, **legacy** | Pre-0.025 actor-side records of applied grants. Read only by migrations (`src/migration/migrations/018-migrate-trait-proficiency-grant.ts:10`, `src/migration/migrations/025-migrate-grants.ts:386-394`, `src/migration/migrations/026-migrate-grants.ts:40-52`), which copy the state onto items. No migration deletes them. `src/dataModels/actor/common.ts:316-321`. |

The live grant state is on the **items**: `item.system.grants.<grantId>.applied` (written by `src/dataModels/item/Grants/BaseGrant.ts:99`), collected at step 8 into `actor.grants` (`src/managers/ActorGrantsManager.ts:30-62`). The samples hold 33 to 44 legacy records each, with keys `bonusId`, `documentIds`, `grantId`, `grantType`, `itemUuid`, `level`, `type`, and per-type `proficiencyData`, `traitData`, `expertiseDiceData` or `exertionData`. Treat them as history; see [05](05-grants-and-bonuses.md).

## source and migrationData

| Path | Type | Default | Status | Writer |
|---|---|---|---|---|
| `source` | String | `''` | stored | Sheet. `''` in every sample. `src/dataModels/common.ts:119-121`. |
| `migrationData.version` | Number, nullable | null | stored | `_preCreate` stamps the latest version (`src/documents/actor/actor.svelte.ts:3814-3825`); the migration runner sets it after migrating (`src/migration/runner/base.ts:241-242`). Exposed as `actor.migrationVersion` (`src/documents/actor/actor.svelte.ts:285-287`). `src/dataModels/common.ts:23-27`. |
| `migrationData.type` | String | `''` | stored | `_preCreate` sets `'Actor'` (`src/documents/actor/actor.svelte.ts:3821-3824`). `src/dataModels/common.ts:28`. |
| `migrationData.lastMigration.schema` | Number, nullable | — | stored | Runner: the version migrated **from** (`src/migration/runner/base.ts:244-248`). `src/dataModels/common.ts:30`. |
| `migrationData.lastMigration.system` | String, nullable | — | stored | Runner: `game.system.version`. `src/dataModels/common.ts:31`. |
| `migrationData.lastMigration.foundry` | String, nullable | — | stored | Runner: `game.version`. `src/dataModels/common.ts:32`. |

## Runtime-only additions to `system` (summary)

Not in the schema; attached during preparation; never stored. A consumer reading a prepared actor will see them; a consumer reading stored data will not.

| Path | Written at |
|---|---|
| `abilities.<abl>.check.deterministicBonus`, `abilities.<abl>.save.deterministicBonus` | step 11c, `src/documents/actor/actor.svelte.ts:894-915` |
| `attributes.ac.changes` | steps 5, 11j, 15: `src/documents/actor/actor.svelte.ts:633-636`, `src/documents/actor/actor.svelte.ts:956`, `src/documents/actor/actor.svelte.ts:1005-1085` |
| `attributes.spellDC` | step 11e, `src/documents/actor/actor.svelte.ts:934-949` |
| `spellResources.inventions.max`, `spellResources.artifactCharges.max`, `spellResources.maxSpellLevel` | step 12g, `src/documents/actor/actor.svelte.ts:1389-1540` |
| `spellBooks.<id>.slug`, `.spells`, `.stats` (the entry itself becomes a `SpellBook` instance) | step 13, `src/managers/SpellBookManager.ts:15-29`, `src/dataModels/actor/SpellBook.ts:91-138` |
| `resources.<slug>` entries that exist only because of a resource grant | step 12h, `src/documents/actor/actor.svelte.ts:1543-1618` |
| `bonuses.<type>.<randomId>` and `traits.conditionResistances.<randomId>` from Active Effects | effect application, `src/documents/activeEffect/ae.svelte.ts:104-137` |

## Actor properties outside `system`

The system also hangs data on the actor document itself. These are plain JavaScript properties or getters on `ActorA5E`, so `actor.toObject()` never includes them; an export has to read them explicitly (the enriched export macro reads `levels`, `HitDiceManager.bySize` and `spellBooks`).

### Set during preparation

| Property | Type | Written at | Notes |
|---|---|---|---|
| `actor.levels` | `{ character: number, classes: { <slug>: number } }` | step 6a, `src/documents/actor/actor.svelte.ts:678-703` (declared `src/documents/actor/actor.svelte.ts:140`) | The real character level. Feeds `@level` and `@classes.<slug>.level`. |
| `actor.classAutomationFlags` | `{ classes, hitDice, hitPoints, spellResources }` booleans | step 6, `src/documents/actor/actor.svelte.ts:649-654`; reset in `_initialize`, `src/documents/actor/actor.svelte.ts:527-529` | |
| `actor.automationAvailable` | boolean | step 6, `src/documents/actor/actor.svelte.ts:646-647` | True when the actor has a class item. |
| `actor.BonusesManager` | `BonusesManager` | step 5, `src/documents/actor/actor.svelte.ts:629` | Bonus formula lookups ([05](05-grants-and-bonuses.md)). |
| `actor.inventory` | `ActorInventory` (Collection of object items + `Currency`) | step 7a, `src/documents/actor/actor.svelte.ts:594-595` | |
| `actor.grants` | `ActorGrantsManager` (`Map<grant.fullId, Grant>`) | step 8, `src/documents/actor/actor.svelte.ts:558` | Characters only. |
| `actor.HitDiceManager` | `HitDiceManager` | step 12a, `src/documents/actor/actor.svelte.ts:964` | `bySize`, `max`, `value`, `smallest`, `largest` getters (`src/managers/HitDiceManager.ts:40-89`). |
| `actor.spellBooks` | `SpellBookManager` (`Map<id, SpellBook>`, `default` getter) | step 13, `src/documents/actor/actor.svelte.ts:565-570` | |
| `actor._lazy` | `{ classes: undefined }` | step 1, `src/documents/actor/actor.svelte.ts:539-541` | Never populated, see [01](01-orientation.md). |
| `actor.dialogs` | object of open dialog instances | constructor, `src/documents/actor/actor.svelte.ts:152-158` | UI only. |
| `actor.effectPhases` | `{ beforeDerived: [], afterDerived: [] }` | constructor, `src/documents/actor/actor.svelte.ts:208` | Never used. |
| `actor.statuses`, `actor.overrides`, `actor.tokenActiveEffectChanges` | Foundry core members | written by A5E's `applyActiveEffects`, `src/documents/actor/actor.svelte.ts:1888-1914` | Foundry core defines them; not in this source. |

### Getters (computed on every access)

| Getter | Returns | Where |
|---|---|---|
| `classes` | `{ <slug>: class Item }` (characters; `undefined` otherwise) | `src/documents/actor/actor.svelte.ts:371-380` |
| `culture`, `heritage` | first item of that type, or `undefined` | `src/documents/actor/actor.svelte.ts:383-395` |
| `heightWeightFormulas` | `{ height, weight }`: `details.*Formula`, else the heritage item's formulas | `src/documents/actor/actor.svelte.ts:397-405` |
| `totalSupply` (and deprecated alias `supply`) | `system.supply` + quantity of equipped supply objects | `src/documents/actor/actor.svelte.ts:447-467` |
| `coins` | `system.currency` | `src/documents/actor/actor.svelte.ts:328-331` |
| `wealth` | `{ coins, wealth }` in gold: coins converted with `CONFIG.A5E.currencyToGold`, plus object prices (items with a special price are skipped) | `src/documents/actor/actor.svelte.ts:334-364` |
| `isBloodied` | `hp.value / hp.max ≤ 50 %` | `src/documents/actor/actor.svelte.ts:270-275` |
| `availableSpellSlots` | slot levels with `max > 0` and `current > 0` | `src/documents/actor/actor.svelte.ts:257-267` |
| `visionData` | sense flags + `attributes.senses` | `src/documents/actor/actor.svelte.ts:308-321` |
| `migrationVersion` | `system.migrationData.version` | `src/documents/actor/actor.svelte.ts:285-287` |
| `temporaryEffects`, `actorEffects` | effect lists | `src/documents/actor/actor.svelte.ts:252-254`, `src/documents/actor/actor.svelte.ts:294-305` |
| `reactive` | the actor, subscribed for Svelte reactivity | `src/documents/actor/actor.svelte.ts:212-216` |

## Actor flags the system reads

Concept: **flags** are Foundry's free-form per-document storage (`actor.flags.<scope>.<key>`), outside the schema, like a JSON text field. A5E keeps per-actor switches there. All are stored under `flags.a5e`. Many are written by **settings grants**, which copy a configured value into `flags.a5e.<key>` (`src/dataModels/item/Grants/SettingsGrant.ts:62-79`, config `src/config/registerGrantsConfig.ts:107-130`).

| Flag | Read at | Default when unset | Written by |
|---|---|---|---|
| `automateClasses` | `src/documents/actor/actor.svelte.ts:650` | `automationAvailable` | No writer found in `src`. |
| `automateHitDice` | `src/documents/actor/actor.svelte.ts:651` | `automationAvailable` | Actor settings tab (`src/view/sheets/pages/subPages/ActorGeneralSettingsTab.svelte:138-143`). |
| `automateHitPoints` | `src/documents/actor/actor.svelte.ts:652` | `automationAvailable` | No writer found in `src`. |
| `automateSpellResources` | `src/documents/actor/actor.svelte.ts:653` | `automationAvailable` | Actor settings tab (`src/view/sheets/pages/subPages/ActorGeneralSettingsTab.svelte:152-157`). |
| `automaticallyExecuteAvailableMacros` | `src/documents/item/item.svelte.ts:775` | true | Actor settings tab (`src/view/sheets/pages/subPages/ActorGeneralSettingsTab.svelte:166-171`). |
| `automatePrototypeTokenSize` | `src/documents/actor/actor.svelte.ts:4024-4027` | world setting, then true | — |
| `jackOfAllTrades` | `src/documents/actor/actor.svelte.ts:1179`, `src/managers/ModifierManager.ts:119`, `src/managers/ModifierManager.ts:253` | false | Settings grant (`src/config/registerGrantsConfig.ts:119`). |
| `halflingLuck` | `src/dice/constructD20RollFormula.ts:30`, `src/dice/constructD20Term.ts:8` (adds `r1` to the d20) | false | Settings grant (`src/config/registerGrantsConfig.ts:118`); roll settings tab (`src/view/sheets/pages/subPages/ActorRollSettingsTab.svelte:16-23`). |
| `deathSaveThreshold` | `src/documents/actor/actor.svelte.ts:2281` | 10 | Settings grant (`src/config/registerGrantsConfig.ts:116`); final-phase Active Effects (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:47`). |
| `criticalHitThresholdWeapon`, `criticalHitThresholdSpell` | `src/managers/RollPreparationManager.ts:137-138` | 20 | Settings grant (`src/config/registerGrantsConfig.ts:114-115`); Active Effects (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:48-49`). |
| `carryCapacityAbility` | `src/utils/calculateCarryCapacity.ts:6` | `'str'` | Settings grant (`src/config/registerGrantsConfig.ts:108-113`). |
| `doubleCarryCapacity` | `src/utils/calculateCarryCapacity.ts:12` | false | Settings grant (`src/config/registerGrantsConfig.ts:117`). |
| `restoreSpellPointsOnShortRest` | `src/managers/RestManager.ts:249` | true | Settings grant (`src/config/registerGrantsConfig.ts:120-124`). |
| `restoreSpellSlotsOnShortRest` | `src/managers/RestManager.ts:250` | false | Settings grant (`src/config/registerGrantsConfig.ts:125-129`). |
| `sheetIsLocked` | `src/utils/view/toggleSheetLockedState.ts:2` | true | Sheet lock toggle (`src/utils/view/toggleSheetLockedState.ts:3`). UI only. |
| `destinyFulfilled` | no reader found in `src` | — | Set false when a destiny is dropped on the sheet (`src/documents/sheets/ActorSheet.svelte.ts:185`). |
| `effects.*` (for example `flags.a5e.effects.bonuses.abilities`) | Active Effect pseudo-keys, expanded into real paths during effect application | — | See [09](09-active-effects.md). |

The samples' `flags.a5e` hold only `sheetIsLocked`, `destinyFulfilled` and (two samples) `filters`, so every automation flag falls back to `automationAvailable` = true. `filters` is a sheet filter store; migration 014 deletes its old sub-keys (`src/migration/migrations/014-migrate-spellbooks.ts:27-28`) and no preparation code reads it.

## Checked against samples

All five samples (Druid 9, Sorcerer 9, Herald 9, Ranger 9, Berserker 9; A5E 1.5.3, Foundry core 14.371). Key paths were flattened with per-entry ids collapsed (`spellBooks.<id>`, `resources.<slug>`, `bonuses.<type>.<id>`, `grants.<id>`).

| Check | Result |
|---|---|
| Raw export `system` paths vs `enriched.source.system` paths | Identical in all five. |
| Every stored path vs this schema | **No stored key lacks a schema field.** The only stored data the runtime ignores is schema-declared legacy data: `grants.*` (33-44 records per sample), `skills.*.bonuses.{check,passive}` (all default), `details.{archetype, background, classes, culture, destiny, heritage}` (all empty). Whether Foundry would strip unknown keys on load is Foundry core behaviour, not in this source; the samples give no case to test it. |
| Stored paths missing from `derived.system` | None. |
| Paths only in `derived.system` | Exactly the `persisted: false` fields (`abilities.*.mod`, `check.mod`, `save.mod`, every [d20 block] `bonus`, `expertiseDieSources`, `rollModeCounts`, `attributes.{hp.max, prof, maneuverDC}`, `skills.*.{mod, deterministicBonus, passive}`, `bonuses.*.*.defaultLabel`, `resources.*.grantedBy`, all of `rolls`) plus the runtime-only list above (`attributes.ac.changes`, `attributes.spellDC`, `abilities.*.{check,save}.deterministicBonus`, `spellResources.{inventions,artifactCharges}.max`, `spellResources.maxSpellLevel`, `spellBooks.*.{slug, spells, stats}`). Nothing else. |
| Stored-but-overwritten fields: stored vs prepared value | `ac.value` stored 0 in all, prepared 12-20; `attunement.current` 0 vs 2-3; `favorPoints.max` 0 vs the Charisma mod (-3 to 5); `exertion.max` 0 vs 0 or 8 (8 = 2 × prof in the Ranger 9 and Berserker 9 samples); `hitDice.*` all 0 vs class dice; `spellResources.slots.*.max` all 0 vs for example 4/3/3/3/1 in the Druid 9 and Sorcerer 9 samples. Confirms these stored copies are stale. |
| `details.level` | Stored 1 in all, real level 9 (`derived.levels.character`). |
| `abilities.*.mod` | Equals `check.mod` for all 30 ability entries although no A5E code writes it for characters (the `getRollData` side effect). |
| Resources | Every stored entry is `type: uses`. Prepared actors have at least as many entries: equal for the Druid 9 and Sorcerer 9 samples, more for the Herald 9 (2 stored, 5 prepared), Ranger 9 (1, 2) and Berserker 9 (1, 2) samples, the extras carrying `grantedBy`. |
| Bonus entry ids | Stored and prepared ids are identical per bonus type in all five (no effect-injected bonuses present). |
| Spell books | One per sample; prepared entries add `slug` (starts `spellbook-`), `spells` (0 to 81 spells) and `stats`; `stats.dc` equals `attributes.spellDC` in all five. |

## Open questions / not determinable from source

- What Foundry core v14 does with `persisted: false` beyond keeping the field out of stored data (the samples confirm that part), for example whether `updateSource` or `toObject()` ever include such fields.
- Whether Foundry core strips stored keys that have no schema field: not determinable from source, and the samples contain none to observe.
- Whether `foundry.utils.mergeObject` in `prepareResources` really mutates `_source.system.resources` in place (it does if Foundry core's `inplace` default is true; Foundry core behaviour, not in this source). If so, the raw export's resource entries may already contain grant-derived values.
- `automateClasses` and `automateHitPoints` have readers but no writer anywhere in `src`; whether a macro or module is expected to set them is not determinable from source.
- `concentration.limit` and `attunement.max` have no reader in the preparation or roll code that was searched (`src/documents`, `src/managers`); their use is probably display-only.
- `exertion.max` without automation, and `hp.baseMax`, are the only stored "max" values that still matter, and only when the corresponding automation flag is off. None of the samples exercises that path.
