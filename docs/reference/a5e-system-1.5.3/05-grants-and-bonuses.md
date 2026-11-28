# 05 — Grants and Bonuses

Scope: item-side grants (schema, apply, undo), actor-side bonuses (schema, matching, combination) and the context filters that decide which bonus applies to which number or roll. Read at A5E tag `1.5.3` (commit `140fbef`).

Related notes: lifecycle order in [01](01-orientation.md); actor `system.bonuses` / `system.grants` field shapes in [02](02-character-actor-schema.md); item schemas in [03](03-item-schemas.md); resources (including resource grants' recovery) in [04](04-resources.md); the formulas that consume bonuses in [06](06-derived-calculations.md); roll-time assembly in [07](07-roll-time-math.md); `getRollData()` in [08](08-getrolldata.md); active effects in [09](09-active-effects.md); config tables in [10](10-config-tables.md); grant migrations 018/019/025/026 in [12](12-migrations-and-prior-survey.md).

All paths are relative to the A5E repo root.

---

## 1. The mental model

A5E splits "this feature gives you something" into two halves that live on different documents:

| Half | Lives on | Field | What it is |
|---|---|---|---|
| **Grant** | an *item* (feature, class, archetype, background, culture, heritage) | `item.system.grants.<grantId>` | A *recipe*: "give +1 to Strength saves", "add this feature", "make this skill proficient". It also stores an `applied` sub-object recording what it did. |
| **Bonus** | the *actor* | `actor.system.bonuses.<bonusType>.<bonusId>` | A *stored modifier*: a formula string plus a context filter. Some bonuses come from grants; others are typed in by hand on the sheet's Bonuses tab. |

The analogy for a Salesforce developer: a grant is like a **Flow that runs once when a record is inserted** (the item lands on the actor) and writes ordinary field values onto other records (the actor's bonuses, proficiencies, embedded items). After it runs, the written values are plain data. The grant keeps a receipt (`applied`) so the flow can be "rolled back" when the item is deleted. A bonus, in contrast, is like a **formula field input**: it is stored, but its effect on displayed numbers is recomputed on every data preparation and never saved back.

The important consequence: **most grant effects are persisted to the database when the grant is applied**. Reading a prepared actor shows them as ordinary stored data (a bonus entry, `proficient: 1`, an embedded item). A small set of grant types instead have no persisted effect and are read live during data preparation (expertise dice, roll overrides, exertion pools, resources). Section 5 lists both groups.

---

## 2. Grant schema (item side)

### 2.1 Where grants live and how they are typed

- `system.grants` on an item is a `GrantsField`, a `TypedObjectField` whose keys must be valid Foundry IDs (`src/dataModels/item/Grants/GrantsField.ts:101-107`) and whose values are a typed element chosen by the value's `type` (falling back to the deprecated `grantType`) (`src/dataModels/item/Grants/GrantsField.ts:31-50`, `src/dataModels/item/Grants/GrantsField.ts:66-76`). This is a **discriminated union**: one field, many shapes, with `type` saying which shape.
- `initialize` forces `options.clean = true` (`src/dataModels/item/Grants/GrantsField.ts:109-117`), so stored grant data is cleaned against its type's schema every time it is loaded.
- The registered types are the 22 keys of `ITEM_GRANT_TYPES` (`src/dataModels/item/Grants/index.ts:51-74`): `ability, attack, currency, damage, exertion, expertiseDice, feature, healing, hitPoint, initiative, item, maneuver, movement, proficiency, resource, rollOverride, senses, settings, skill, skillSpecialty, spell, trait`. The default export also maps `base: BaseGrant` (`src/dataModels/item/Grants/index.ts:26`), but `base` is not a valid stored type.
- `CONFIG.A5E.itemGrants` holds the same 22 keys mapped to localization labels (`src/config/registerGrantsConfig.ts:2-25`).
- Each item gets an `ItemGrantsManager` (a `Map<grantId, grant>`) in `prepareBaseData`: features at `src/documents/item/item.svelte.ts:368`, origin items (class, archetype, background, culture, heritage) at `src/documents/item/item.svelte.ts:583`. The manager writes the record key onto `grant.id` (`src/managers/ItemGrantsManager.ts:11-14`).

### 2.2 Fields every grant has (`BaseGrant`)

From `src/dataModels/item/Grants/BaseGrant.ts:10-44`:

| Field | Type / initial | Meaning |
|---|---|---|
| `id` | string, `''` | The grant id. Overwritten with the record key by `ItemGrantsManager` (`src/managers/ItemGrantsManager.ts:12`). |
| `_id` | string, **not persisted** | Deprecated (`:11-12`). |
| `name` | string | Display name. Also used as the bonus label (see 4.2). Each type overrides the initial value, e.g. `'New Ability Bonus Grant'`. |
| `label` | string | Deprecated (`:14-15`). |
| `img` | string | Icon; copied onto created bonuses. |
| `flags` | document flags | |
| `grantedBy` | `{ id, selectionId }`, **not persisted** (`:23-31`) | Runtime-only parent link used when a feature grant's chosen feature itself has grants ("sub-grants", section 3.3). |
| `level` | number, initial 1, min 1 (`:32`) | The level at which this grant fires. |
| `levelType` | `'character'` or `'class'`, initial `'character'` (`:33-38`) | Whether `level` is compared to character level or class level. |
| `optional` | boolean, initial false (`:39`) | Optional grants are offered as a checkbox in the apply dialog. |
| `restriction` | string (`:40`) | Declared but not read anywhere in `src/` (grep finds only this line). |
| `type` | string (`:41`) | The discriminator. |
| `grantType` | string (`:43`) | Deprecated discriminator. |

Every concrete type adds two more top-level sub-objects:

- `config`: the author-side settings (what to grant).
- `applied`: the receipt written when the grant is applied. Its shape comes from `src/dataModels/item/Grants/common.ts:125-134` (table in 2.4).

Many types also keep *deprecated* top-level copies of their config fields (e.g. `abilities`, `bonus`, `context` beside `config.abilities`, `config.bonus`, `config.context` at `src/dataModels/item/Grants/AbilityGrant.ts:33-52`). Only `config.*` is read by `getApplyData`. The move from top-level to `config` is migration 025 (see [12](12-migrations-and-prior-survey.md)).

Helpers on every grant:

- `fullId` = `"<itemId>.<grantId>"` (`src/dataModels/item/Grants/BaseGrant.ts:67-70`). The actor-side manager keys on this.
- `uuid` = `"<item.uuid>.Grant.<grantId>"` (`src/dataModels/item/Grants/BaseGrant.ts:81-84`).
- `_getAppliedUpdate(data)` returns `{ _id: item.id, "system.grants.<id>.applied": data }` (`src/dataModels/item/Grants/BaseGrant.ts:98-100`): every `getApplyData` uses it to write its receipt back onto the item.
- `requiresConfig()` (default false, `:110-112`): true means the player must make a choice, which forces the apply dialog.

### 2.3 Per-type reference

"Produces" says what lands on the actor. "Choice" says when `requiresConfig()` is true (player must pick). All `config.*.base` arrays are the always-granted picks; `config.*.options` are choices; `config.*.total` is the number of choices allowed.

#### Bonus-producing grants (write one `system.bonuses.<type>.<newId>` entry)

| Grant `type` | Config fields | Produces | Choice when | Cite |
|---|---|---|---|---|
| `ability` | `abilities{base,options,total}`, `bonus` (formula), `context{types, requiresProficiency, default}` | `system.bonuses.abilities.<id>` with `context.abilities = selected` | `abilities.options` non-empty | schema `src/dataModels/item/Grants/AbilityGrant.ts:14-28`; apply `:92-123`; choice `:141-143` |
| `attack` | `attackTypes{base,options,total}`, `bonus`, `context{spellLevels, requiresProficiency, default}` | `system.bonuses.attacks.<id>` with `context.attackTypes = selected` | `attackTypes.options` non-empty | `src/dataModels/item/Grants/AttackGrant.ts:14-28`; `:92-124`; `:142-144` |
| `damage` | `damageType`, `bonus`, `context{attackTypes, damageTypes, isCritBonus, spellLevels, default}` | `system.bonuses.damage.<id>` | never | `src/dataModels/item/Grants/DamageGrant.ts:13-17`; `:65-91`; `:101-103` |
| `healing` | `healingType`, `bonus`, `context{healingTypes, spellLevels, default}` | `system.bonuses.healing.<id>` | never | `src/dataModels/item/Grants/HealingGrant.ts:13-17`; `:65-91` |
| `hitPoint` | `bonus`, `context{perLevel, default}` | `system.bonuses.hitPoint.<id>` | never | `src/dataModels/item/Grants/HitPointGrant.ts:13-16`; `:62-87`; `:97-99` |
| `initiative` | `bonus`, `context{abilities, skills, default}` | `system.bonuses.initiative.<id>` | never | `src/dataModels/item/Grants/InitiativeGrant.ts:13-16`; `:62-89` |
| `movement` | `movementTypes{base,options,total}`, `bonus`, `unit` (initial `'feet'`), `context{isHover, default}` | `system.bonuses.movement.<id>` with `context.movementTypes = selected` | `movementTypes.options` non-empty | `src/dataModels/item/Grants/MovementGrant.ts:14-29`; `:92-121`; `:140-142` |
| `senses` | `senses{base,options,total}`, `bonus`, `unit`, `context{otherwiseBlind, default}` | `system.bonuses.senses.<id>` with `context.senses = selected` | `senses.options` non-empty | `src/dataModels/item/Grants/SensesGrant.ts:14-29`; `:95-124`; `:143-145` |
| `skill` | `skills{base,options,total}`, `bonus`, `context{passiveOnly, requiresProficiency, default}` | `system.bonuses.skills.<id>` with `context.skills = selected` | `skills.options` non-empty | `src/dataModels/item/Grants/SkillGrant.ts:14-28`; `:92-123`; `:141-143` |
| `exertion` | `bonus`, `exertionType` (`'bonus'`\|`'pool'`), `poolType` (`'none'`\|`'prof'`\|`'doubleProf'`) | If `exertionType === 'bonus'`: `system.bonuses.exertion.<id>`. If `'pool'`: nothing persisted; read live (section 5.2). | never | `src/dataModels/item/Grants/ExertionGrant.ts:12-28`; `:89-117`; `:127-129` |

How the bonus object is built (same pattern in each `getApplyData`): `selected = data.selected ?? config.<key>.base ?? []`; a fresh `bonusId = foundry.utils.randomID()`; the bonus is `{ context: { <targetKey>: selected, ...config.context }, formula: config.bonus, label: grant.name || item.name || '<Type> Grant', default: config.context.default ?? true, img: grant.img || item.img }` (e.g. `src/dataModels/item/Grants/AbilityGrant.ts:94-107`). The spread of `config.context` cannot overwrite the target key, because the grant-side context schemas (`*BonusContextGrant` in `src/dataModels/actor/Contexts.ts`) do not contain `abilities`/`attackTypes`/`skills`/`movementTypes`/`senses`; they add `default` instead (`src/dataModels/actor/Contexts.ts:3-5`).

Per-type quirks a re-implementer must know:

- `damage` does **not** copy `config.damageType` into the bonus (`src/dataModels/item/Grants/DamageGrant.ts:69-75`), so a grant-created damage bonus gets the actor schema's initial `damageType: ''` (`src/dataModels/actor/Bonuses.ts:49`). An untyped damage bonus is folded into the first damage roll instead of becoming its own roll (section 7.3).
- `healing` likewise does not copy `config.healingType` (`src/dataModels/item/Grants/HealingGrant.ts:69-75`); the bonus gets the initial `healingType: 'healing'` (`src/dataModels/actor/Bonuses.ts:63`).
- `hitPoint`, `movement`, `senses` and `exertion` do not set `default` on the bonus (`src/dataModels/item/Grants/HitPointGrant.ts:66-71`, `src/dataModels/item/Grants/MovementGrant.ts:96-105`, `src/dataModels/item/Grants/SensesGrant.ts:99-108`, `src/dataModels/item/Grants/ExertionGrant.ts:98-102`); it falls to the schema initial `true` (`src/dataModels/actor/Bonuses.ts:22`). These bonus types are prep-time only and never offered in a roll dialog, so `default` has no effect for them.
- `exertion`'s `static type` is `'ability'` (`src/dataModels/item/Grants/ExertionGrant.ts:79`), apparently a copy-paste slip; the stored `type` initial is `'exertion'` (`:57-62`) and that is what all code reads.

#### Document-producing grants (create embedded items)

| Grant `type` | Config fields | Produces | Choice when | Cite |
|---|---|---|---|---|
| `feature` | `selectionType` (`'limited'`\|`'pool'`), `features{base[], options[], total}` where each entry is `{uuid, limitedReselection, selectionLimit}`, `pool{count, filters}`, `changes` (JSON merged into each created doc) | Embedded `feature` items (created with `keepId: true` and `noGrant: true`) | `limited` with options, or always for `pool` | schema `src/dataModels/item/Grants/FeatureGrant.ts:13-56`; apply `:130-168`; choice `:183-185` |
| `item` | `selectionType`, `items{base[], options[], total}` with `{uuid, quantityOverride}`, `pool`, `changes` | Embedded `object` items; `quantityOverride` sets `system.quantity`; `system.containerId` cleared; `_id` deleted | same pattern | `src/dataModels/item/Grants/ItemGrant.ts:13-59`; `:133-191`; `:206-208` |
| `maneuver` | `selectionType`, `maneuvers{base[], options[], total}` with `{uuid}`, `pool`, `changes`, `consumerData{type, exertionAmount, recover, value}` | Embedded `maneuver` items with exertion cost and consumers rewritten per `consumerData` | same pattern | `src/dataModels/item/Grants/ManeuverGrant.ts:11-14`, `:17-62`; `:104-227`; `:244-246` |
| `spell` | `selectionType`, `spells{base[], options[], total}` (plain uuid strings), `pool`, `alwaysPrepared`, `changes`, `consumerData{type, recover, value}` | Embedded `spell` items with `system.spellBook` set; `system.prepared = 2` if `alwaysPrepared` or `consumerData.type === 'atWill'`. May also create a new spell book in `system.spellBooks` | same pattern | `src/dataModels/item/Grants/SpellGrant.ts:13-60`; `:102-205`; `:224-226` |

Document grant details:

- `getApplyData` returns `documents` (plain objects from `fromUuid(uuid).toObject()`) and an `applied` receipt with `documentIds: []` and `documentType` (`'feature'`, `'object'`, `'maneuver'`, `'spell'`). The ids are filled in only after the documents are created (`src/managers/ActorGrantsManager.ts:443-447`).
- Feature documents keep their compendium `_id` (`keepId: itemType === 'feature'`) and are created with `noGrant: true` so their own `_preCreate` does not apply their grants a second time; those grants are handled as sub-grants instead (`src/managers/ActorGrantsManager.ts:434-439`). Features already on the actor with the same id are skipped (`:424-430`).
- `pool` + `filters` (`filterSchema`, `src/dataModels/item/Grants/common.ts:117-123`: `{inclusive[], inclusiveMode, exclusive[], exclusiveMode}`) drive the compendium-browser picker in the selection dialog. They are UI-side; they have no effect on bonuses. `CONFIG.A5E.filters` (`src/config/registerFilterConfig.ts:6-151`) is the compendium-browser filter table (activation cost, rarity, spell components, schools, traditions), not a bonus filter.
- `feature.config.features.*.selectionLimit` is declared with a misspelled `inital: 1` option (`src/dataModels/item/Grants/FeatureGrant.ts:31`, `:42`), so it has no schema initial. `#isReSelectable` (`src/managers/ActorGrantsManager.ts:292-301`) reads it.
- `spell.config.consumerData` has its initials apparently swapped: `recover: ''` and `value: 'longRest'` (`src/dataModels/item/Grants/SpellGrant.ts:53-58`). `value` is used as the uses `max` (`:171`, `:181`).

#### Grants that write other actor fields directly

| Grant `type` | Config | Persisted actor update | Cite |
|---|---|---|---|
| `proficiency` | `keys{base: Set, options: [{count, candidates: Set}]}`, `isExpertise`, `upgradeToExpertise` | Selected keys are `"<profType>:<value>"` strings. `savingThrow:<abl>` → `system.abilities.<abl>.save.proficient = true` (`death`/`concentration` → `system.attributes.<x>.proficient = true`). `skill:<key>` → `system.skills.<key>.proficient = isExpertise ? 2 : 1`, or, if already proficient and `upgradeToExpertise`, `system.skills.<key>.expertiseDice += 1`. Others (`armor`, `tradition`, `languages`, `tool`, `weapon`) union into the array at the type's `propertyKey` | `src/dataModels/item/Grants/ProficiencyGrant.ts:14-36`; `:102-158`; keys `src/utils/prepareProficiencyConfigObject.ts:1-43` |
| `trait` | `traits{base, options, total, traitType}`, `upgradeResist`, `resistance` (roll modification) | Unions selected values into the trait's `propertyKey` (alignment, condition immunities, creature types, damage immunities/resistances/vulnerabilities, languages). `size` → `system.traits.size`. `conditionResistances` → one `system.traits.conditionResistances.<newId>` record per condition. `damageResistances` with `upgradeResist` turns an existing resistance into an immunity | `src/dataModels/item/Grants/TraitGrant.ts:15-37`; `:104-184`; keys `src/utils/prepareTraitGrantConfigObject.ts:1-49` |
| `skillSpecialty` | `specialties{base, options, total}`, `skill`, `selectionType`, `pool{count, proficientOnly}` | Unions specialties into `system.skills.<skill>.specialties`. Pool mode lets the player pick `{skill, specialty}` pairs, filtered to valid `CONFIG.A5E.skillSpecialties` and (if `proficientOnly`) proficient skills | `src/dataModels/item/Grants/SkillSpecialtyGrant.ts:13-36`; `:97-161`; choice `:191-194` |
| `currency` | `currency{value, denom}` | `system.currency.<denom> = existing + value` | `src/dataModels/item/Grants/CurrencyGrant.ts:12-17`; `:57-78` |
| `settings` | `settings` (object of setting id → value) | `flags.a5e.<id> = value`; previous values saved in `applied.previous` | `src/dataModels/item/Grants/SettingsGrant.ts:12-14`; `:55-86`; setting ids and defaults `src/config/registerGrantsConfig.ts:107-130` |
| `resource` | typed `config` (`counter` \| `dice` \| `uses`) with `slug`, `reference[]` level table, etc. | `system.resources.<slug> = { name, type }` persisted; the rest is built live during prep (see [04](04-resources.md)) | `src/dataModels/item/Grants/ResourceGrants.ts:18-85`; `:110-126` |

Notes:

- Two config tables describe proficiency/trait keys. `CONFIG.A5E.proficiencyGrantConfigObject` (`src/config/registerGrantsConfig.ts:27-62`) has no `languages` entry, but the runtime helper `prepareProficiencyConfigObject` that apply/undo actually use does (`src/utils/prepareProficiencyConfigObject.ts:13-17`). Likewise `prepareTraitGrantConfigObject` adds `conditionResistances` (`src/utils/prepareTraitGrantConfigObject.ts:13-17`), absent from `CONFIG.A5E.traitGrantConfigObject` (`src/config/registerGrantsConfig.ts:64-105`). Trust the helpers.
- `trait` returns `{}` (no receipt at all, so the grant stays un-applied) when nothing is selected or the trait type is unknown (`src/dataModels/item/Grants/TraitGrant.ts:122-125`).
- `proficiency`, `trait` and `skillSpecialty` read the existing list from the **prepared** actor (`foundry.utils.getProperty(actor, propKey)`, e.g. `src/dataModels/item/Grants/ProficiencyGrant.ts:149-152`) and write the union to the **source**. Anything an active effect had added to that list at that moment is baked into the stored value.
- `resource` sets `applied.level` to 1 regardless of the grant's level (`src/dataModels/item/Grants/ResourceGrants.ts:115`).

#### Grants with no persisted actor effect (receipt only)

| Grant `type` | Config | Receipt (`applied`) | Read during prep by | Cite |
|---|---|---|---|---|
| `expertiseDice` | `keys{base, options, total}`, `expertiseCount` (initial 1), `expertiseType` (initial `'abilityCheck'`) | `selected`, `total`, `expertiseType`, `expertiseCount` | `prepareSkills` (type `skill`) and `prepareRollOverrides` (`abilityCheck`, `abilitySave`, `attack`, `concentration`, `death`) | `src/dataModels/item/Grants/ExpertiseDiceGrant.ts:14-32`; `:100-117`; readers in 5.2 |
| `rollOverride` | `keys{base, options, total}`, `rollMode` (number; 1 = advantage, -1 = disadvantage), `rollOverrideType` (initial `'abilityCheck'`) | `selected`, `total`, `overrideType`, `rollMode` | `prepareRollOverrides` | `src/dataModels/item/Grants/RollOverrideGrant.ts:13-31`; `:99-116` |
| `exertion` with `exertionType: 'pool'` | `poolType` | `exertionType: 'pool'`, `bonusId: null` | `prepareMaxExertion` (reads the *live* `config.poolType`, not the receipt) | `src/dataModels/item/Grants/ExertionGrant.ts:108-114`; `src/documents/actor/actor.svelte.ts:1352-1355` |

### 2.4 The `applied` receipt shapes

From `src/dataModels/item/Grants/common.ts`. Every receipt has `level` (number, initial 1), `isApplied` (boolean, initial false) and `grantType` (string) (`:3-7`).

| `applied.grantType` | Extra fields | Used by grant types | Cite |
|---|---|---|---|
| `bonus` | `bonusId`, `bonusType` (the `system.bonuses` key: `abilities`, `attacks`, `damage`, `healing`, `hitPoint`, `initiative`, `movement`, `senses`, `skills`) | ability, attack, damage, healing, hitPoint, initiative, movement, senses, skill | `:9-14` |
| `document` | `documentIds` (Set of embedded item ids), `documentType` | feature, item, maneuver, spell | `:16-23` |
| `exertion` | `exertionType`, `bonusId` (nullable) | exertion | `:26-31` |
| `expertiseDice` | `selected[]`, `total`, `expertiseCount`, `expertiseType` | expertiseDice | `:33-43` |
| `proficiency` | `selected[]`, `upgraded` (boolean) | proficiency | `:45-53` |
| `resource` | `slug` | resource | `:55-59` |
| `rollOverride` | `selected[]`, `total`, `overrideType`, `rollMode` | rollOverride | `:61-71` |
| `settings` | `previous` (object) | settings | `:73-77` |
| `skillSpecialty` | `selected[]`, `total`, `skill`, `pool[{skill, specialty}]` | skillSpecialty | `:79-95` |
| `trait` | `selected[]`, `upgraded[]`, `total`, `traitType`, `resistanceIds[]` | trait | `:97-114` |
| (base only) | none; `grantType` stays `''` | currency | `src/dataModels/item/Grants/CurrencyGrant.ts:19`, `:60-63` |

**The bonus id ↔ grant id mapping is one-directional.** The grant's receipt stores `applied.bonusId` and `applied.bonusType`; the bonus entry on the actor stores nothing that points back to the grant. To find "which grant made this bonus", scan every applied grant on the actor's items for a matching `bonusId`. That is exactly what `BonusesManager.grantBonuses` does for the sheet (`src/managers/BonusesManager.ts:40-55`): it builds `{ <bonusType>: [{ id: bonusId, source: item.name || grant.name }] }`, treating `exertion` grants as bonus type `exertion` (`:48`).

---

## 3. Applying grants (`ActorGrantsManager`)

### 3.1 The actor's grant index is rebuilt in memory on every prep

`actor.grants` is an `ActorGrantsManager`, a `Map<fullId, grant>` constructed in `prepareData` right after embedded documents are prepared and before derived data (`src/documents/actor/actor.svelte.ts:555-562`; only for characters, `:558`). The constructor (`src/managers/ActorGrantsManager.ts:30-62`):

1. Walks every item whose type is in `feature, archetype, background, class, culture, heritage` (`:26`, `:34-36`).
2. Adds each grant whose `applied.isApplied` is true, keyed by `fullId` (`:38-46`). **Exception:** `resource` grants are added even when not applied (`:40-43`).
3. Builds `grantedFeatureDocuments`: for each feature grant, a map from created item id to the grant `fullId`s that created it (`:50-61`).

So "what grants does this actor have?" is answered from the **items**, not from the actor. The actor schema does declare `system.grants` (a `RecordField` of id → free-form object, `src/dataModels/actor/common.ts:316-321`), but nothing in 1.5.3's apply or undo code writes to or reads from it; it is a leftover of the pre-025 design where receipts lived on the actor (see migration 025 in [12](12-migrations-and-prior-survey.md) and section 8 below for what the samples hold).

Query helpers: `byType(type)` (`src/managers/ActorGrantsManager.ts:78-80`), `byAppliedType(appliedGrantType)` (`:73-75`), `getGrantedTraits(traitType)` (`:85-98`, used by the traits config dialog).

### 3.2 When grants apply

| Trigger | Entry point | Notes |
|---|---|---|
| A **feature** is created on a character | `_preCreateFeature` → `actor.grants.createInitialGrants(this, true)` (`src/documents/item/item.svelte.ts:1652-1658`) | Only on the creating user's client (`:1643`). The call is **not awaited** (`:1657`). Skipped when `options.noGrant` is set. Forces `keepId: true` (`:1655`). |
| An **origin item** (class, archetype, background, culture, heritage) is created on an actor | `_preCreateOrigin` → `await actor.grants.createInitialGrants(this, true)` (`src/documents/item/item.svelte.ts:1693-1701`) | Awaited. Same `noGrant` / `keepId` handling. |
| A second copy of an existing class is dropped | `_preCreateClass` bumps the existing class's `system.classLevels` by 1 and cancels the create (`src/documents/item/item.svelte.ts:1735-1741`) | This becomes a class level change (next row). |
| A class's `system.classLevels` changes | `_preUpdateClass` → `actor.grants.createLeveledGrants(currentLevel, newLevel, this)`; if it returns false the update is cancelled (`src/documents/item/item.svelte.ts:1866-1873`) | Handles both level up (apply new grants) and level down (undo). |

There is no "re-apply" button in the source paths reviewed here; adding a grant to an item already on an actor (`ItemGrantsManager.addGrant`, `src/managers/ItemGrantsManager.ts:110-131`) only writes the grant to the item.

### 3.3 Which grants are eligible (level gating)

`createInitialGrants` (`src/managers/ActorGrantsManager.ts:103-173`):

- **Levels used.** `characterLevel` = current character level + 1 if the actor already has any class, else current level (`:110-113`). The "+1" exists because a newly added class (or a feature added while leveling) counts as the next level. `classLevel` = current level in the item's class + 1 (`:121`), where the class slug is the class's own slug, an archetype's `system.class`, or a feature's slugified `system.classes` (`:115-119`).
- **Sub-grants.** For every `feature` grant whose level is reached, the referenced feature documents are loaded and *their* grants are collected recursively, each tagged with `grantedBy = { id: parentGrantId, selectionId: compendiumSource-if-the-parent-has-options }` (`#getSubGrants`, `:303-355`). This is how "choose a fighting style, and the style itself grants a bonus" works in one dialog.
- **Filter** (`:137-160`), for each grant not already applied (`this.has(fullId)`):
  - `levelType: 'character'`: skip if `grant.level > characterLevel`. If the item is a **class**, a character-level grant that is not under some class-level parent grant only applies when `grant.level === characterLevel` exactly (`:144-153`).
  - `levelType: 'class'`: skip if `grant.level > classLevel` (`:156`).
  - Optional grants go to a separate `optionalGrants` list as well (`:158`).
- New grants authored on a class or archetype default to `levelType: 'class'`; on anything else `'character'` (`src/managers/ItemGrantsManager.ts:117`).

`createLeveledGrants(currentLevel, newLevel, cls)` (`src/managers/ActorGrantsManager.ts:175-290`):

- `difference = newLevel - currentLevel`; new `characterLevel = levels.character + difference`; new class level = current class level + difference (`:180-183`).
- Level **down** (`sign === -1`): if the class would drop below level 1 the class item is deleted (`:188-192`); otherwise `removeGrantsByClassLevel(newClsLevel, slug)` then `removeGrantsByLevel(newCharacterLevel)` (`:194-195`). See 4.
- Level **up**: walks **every** allowed item on the actor, not just the class (`:201-205`), recomputing each item's class level (only the changed class gets `+difference`, `:212-213`) and applying the same level filter as above, plus:
  - A grant already applied, or whose parent is already applied, is skipped unless the parent feature grant is "re-selectable" (`:229-241`): a feature grant is re-selectable if any of its features has `limitedReselection: false` or `selectionLimit > 1` (`#isReSelectable`, `:292-301`).
  - A sub-grant whose parent is not also being applied now is skipped (`:264-265`).
  - An optional grant is offered only at the exact level it unlocks (unless it is a sub-grant or re-selectable) (`:267-275`). Optional grants skipped at that level are not offered again later.

### 3.4 How application executes and what persists

`#applyGrants(allGrants, optionalGrants, options)` (`src/managers/ActorGrantsManager.ts:357-600`):

1. **Decide whether to show a dialog** (`:364-369`): yes if any grant `requiresConfig()`, there are optional grants, the item is a class, or the item has spellcasting-ability options. Otherwise the apply data is built directly with `prepareGrantsApplyData` (`:379-393`).
2. **Dialog path** (`:395-414`): `GrantApplicationDialog` lets the player pick choices and optional grants, then calls the same `prepareGrantsApplyData` (`src/view/components/grants/GrantApplicationDialog.svelte:201-214`). Cancelling during a pre-create deletes the item (`src/managers/ActorGrantsManager.ts:410-412`).
3. `prepareGrantsApplyData` (`src/utils/prepareGrantsApplyData.ts:4-49`) calls each grant's `getApplyData(actor, choices)` and merges the results into one actor update (`:30`), one list of item receipt updates (`:33`) and a map of documents to create (`:36-40`). When two grants write the same array path in one batch, arrays are unioned (`:22-28`); this applies to real arrays only, not the `Set` values the trait grant produces.
4. **Persisting writes**, in order:

| Step | Call | Cite |
|---|---|---|
| Create granted documents | `actor.createEmbeddedDocuments('Item', docs, …)` | `src/managers/ActorGrantsManager.ts:433-440` |
| Create chosen archetype | `actor.createEmbeddedDocuments('Item', [archetypeData])` | `:456-464` |
| Actor updates (new bonuses, proficiencies, traits, currency, flags, resources, spell books) | `actor.update(updateData)` | `:467` |
| Grant receipts (`system.grants.<id>.applied`) | `actor.updateEmbeddedDocuments('Item', …)`; for the item still being created, `item.updateSource` (pre-create) instead | `:470-501` |
| Class HP for the new level (rolled, average or custom) and spellcasting ability | `cls.update` / `cls.updateSource` | `:504-537` |
| Default spellcasting ability and spell book | `actor.update`, `actor.spellBooks.add` | `:540-577` |
| Archetype spellcasting ability | `archetype.update` / `updateSource` | `:581-597` |

Every one of these is a database write. Grant application is **never** part of data preparation; it only runs from the create/update hooks in 3.2.

---

## 4. Undoing grants

### 4.1 Entry points

| Trigger | Call | Cite |
|---|---|---|
| A feature on an actor is deleted | `_onDeleteFeature` → `actor.grants.removeGrantsByItem(this)` | `src/documents/item/item.svelte.ts:1988-1996` |
| An origin item on an actor is deleted | `_onDeleteOrigin` → `removeGrantsByItem`; a deleted class also deletes its archetype | `src/documents/item/item.svelte.ts:2034-2042`, `:2049-2063` |
| Class level goes down | `removeGrantsByClassLevel` then `removeGrantsByLevel` | `src/managers/ActorGrantsManager.ts:186-196` |
| One grant is deleted from an item on an actor | `ItemGrantsManager.delete(id)` or `BaseGrant.deleteGrant()` → `actor.grants.removeGrant(id)` | `src/managers/ItemGrantsManager.ts:91-105`, `src/dataModels/item/Grants/BaseGrant.ts:124-135` |
| All | `removeAll()` | `src/managers/ActorGrantsManager.ts:717-733` |

Neither delete hook checks `userId === game.userId` (compare `_onDeleteObject`, `src/documents/item/item.svelte.ts:2007`). Whether `_onDelete` runs on every connected client is Foundry core behavior, not in this source; if it does, every client issues the same cleanup update.

### 4.2 What each method resets

- `removeGrantsByItem(item)` (`src/managers/ActorGrantsManager.ts:624-631`): actor-side removal for every grant on the item. It does not reset the receipts on the item (the item is being deleted anyway).
- `removeGrantsByClassLevel(classLevel, slug)` (`:633-677`): for applied grants on the class itself, or on features whose `system.classes` equals the slug, with `grant.level > classLevel`: resets `applied` to the schema initial (`:648-652`) and removes the actor effects. Then deletes the archetype if the new class level is at or below `cls.system.archetypeLevel` (`:666-675`).
- `removeGrantsByLevel(level)` (`:679-704`): same, for **every** applied grant with `grant.level > level`, regardless of `levelType` (`:684`). It compares a class-level grant's `level` against the new *character* level.
- `removeGrant(grantId)` (`:706-715`): actor-side removal only.

### 4.3 The reverse operations (`#getRemoveUpdates`, `src/managers/ActorGrantsManager.ts:735-930`)

| `applied.grantType` | Undo | Cite |
|---|---|---|
| `bonus` | Delete `system.bonuses.<bonusType>.<bonusId>` | `:738-745` |
| `exertion` | If `exertionType === 'bonus'`, delete `system.bonuses.exertion.<bonusId>` | `:747-754` |
| `document` | `actor.deleteEmbeddedDocuments('Item', ids still present)`, issued immediately and not awaited | `:756-771` |
| `proficiency` | Saves → `false`; skills → `0`, or `proficient - 1` (floor 0) if the grant's `config.upgradeToExpertise` is set; list types → remove the selected values from the prepared list and write the rest | `:773-817` |
| `resource` | Delete `system.resources.<slug>` | `:819-825` |
| `settings` | For each saved previous value, `flags.a5e.<id> = previous` **only if truthy** | `:827-837` |
| `skillSpecialty` | Remove the specialties from the skill(s) | `:839-874` |
| `trait` | Remove selected values; `size` → `''`; `conditionResistances` → delete each created record; `damageResistances` with `upgradeResist` also removes upgraded immunities | `:876-927` |
| (none) | `currency`, `expertiseDice` and `rollOverride` have no actor-side undo; the last two need none because they only existed in prep | `:929` |

Asymmetries worth knowing, all read from the code above:

- `proficiency` with `upgradeToExpertise`: apply may have *incremented `expertiseDice`* (when the skill was already proficient, `src/dataModels/item/Grants/ProficiencyGrant.ts:133-135`), but undo *decrements `proficient`* (`src/managers/ActorGrantsManager.ts:793-797`).
- `settings`: a boolean flag that the grant turned on, whose previous value was the default `false`, is not turned back off, because `false` is skipped (`src/managers/ActorGrantsManager.ts:833`; previous values come from `src/dataModels/item/Grants/SettingsGrant.ts:60-67`).
- `currency`: gold is not taken back.
- Bonuses a player edited after they were granted are still deleted by id; edits are not preserved.
- List undo is a plain set difference, with no reference counting (`src/managers/ActorGrantsManager.ts:809-813`, `:892-923`). If two grants both granted the same weapon proficiency, removing either one removes it from the actor.
- Nothing keeps receipts and actor data in sync after the fact. Deleting a granted bonus by hand is blocked in the sheet UI (section 6.2), but any other edit to the actor (removing a proficiency, clearing a list, deleting the bonus by other means) leaves the receipt claiming an effect that is no longer there. The samples contain both cases (section 8).

**Rule for consumers:** treat the actor's own fields (`system.bonuses`, `system.proficiencies`, `system.skills.*.proficient`, …) as the truth and the item receipts only as provenance.

---

## 5. Persisting vs in-memory: the rule for a read-only macro

### 5.1 Operations that write to the database (a read-only macro must not trigger them)

- Creating any `feature`/origin item on a character, unless `{ noGrant: true }` is passed (`src/documents/item/item.svelte.ts:1657`, `:1700`). Even creating into a throwaway actor will run grant application and possibly open a dialog.
- Updating a class's `system.classLevels` (`src/documents/item/item.svelte.ts:1866-1873`).
- Deleting a feature or origin item from an actor (`src/documents/item/item.svelte.ts:1994`, `:2037`).
- Any `ActorGrantsManager` method named `create*`, `remove*`, or `#applyGrants` (section 3.4 and 4).
- `ItemGrantsManager.add`, `clear`, `duplicate`, `delete` (`src/managers/ItemGrantsManager.ts:52-105`), `BaseGrant.deleteGrant` (`src/dataModels/item/Grants/BaseGrant.ts:124-135`), `BaseGrant.configureGrant` (opens a config dialog that edits the item).
- Actor bonus editing: `addBonus`, `duplicateBonus`, `deleteBonus` all call `actor.update` (`src/documents/actor/actor.svelte.ts:3036-3047`, `:3351-3371`, `:3338-3349`); `configureBonus` opens an editing dialog (`:3152-3158`).

### 5.2 Operations that only happen in memory during prep (safe to read)

- Building `actor.grants` (`src/managers/ActorGrantsManager.ts:30-62`) and `actor.BonusesManager` (`src/documents/actor/actor.svelte.ts:629`).
- Every `BonusesManager` method: all are reads that return arrays or formula strings (`src/managers/BonusesManager.ts`). Two side effects to be aware of: the `prepare*Bonuses` methods write `bonus.defaultLabel` (a non-persisted field, `src/dataModels/actor/Bonuses.ts:16-21`) onto the in-memory bonus, and `prepareHitPointsBonuses` trims `bonus.formula` in place (`src/managers/BonusesManager.ts:423`). Neither reaches the database.
- Grant-driven derived values computed in prep:
  - Skill expertise dice from `expertiseDice` grants with `expertiseType: 'skill'`: base `skill.expertiseDice` plus each matching grant's `expertiseCount`, clamped 0–5 (`src/documents/actor/actor.svelte.ts:1197-1216`).
  - Ability check/save, attack, concentration and death-save expertise dice and roll modes (`prepareRollOverrides`, `src/documents/actor/actor.svelte.ts:1621-1831`).
  - Max exertion pool from `exertion` pool grants (`src/documents/actor/actor.svelte.ts:1345-1368`).
  - `system.resources.<slug>` built from every `resource` grant, applied or not (`src/documents/actor/actor.svelte.ts:1543-1618`; details in [04](04-resources.md)).

Roll-override caution for re-implementers: in `prepareRollOverrides`, a `rollOverride` grant with `overrideType: 'abilityCheck'` adds its advantage/disadvantage to **every** ability's check (`src/documents/actor/actor.svelte.ts:1644-1661`), and the same for `abilitySave`, `skill` (every skill, `:1707-1724`) and `attack` (every attack type, `:1727-1747`). `applied.selected` is not consulted for roll mode, although it is consulted for expertise dice (`:1666`, `:1753`). Whether this is intended is not determinable from source; the macro should read the prepared `rollMode` values rather than recompute them.

---

## 6. Bonuses (actor side)

### 6.1 Schema

`system.bonuses` (`src/dataModels/actor/common.ts:280-295`), present on characters and NPCs (`src/dataModels/actor/CharacterDataModel.ts:237`, `src/dataModels/actor/NPCDataModel.ts:164`):

| Key | Shape | Cite |
|---|---|---|
| `abilities` | record of id → ability bonus | `src/dataModels/actor/common.ts:282` |
| `attacks` | record → attack bonus | `:283` |
| `damage` | record → damage bonus | `:284` |
| `exertion` | record → exertion bonus | `:285` |
| `healing` | record → healing bonus | `:286` |
| `hitPoint` | record → hit point bonus | `:287` |
| `initiative` | record → initiative bonus | `:288` |
| `movement` | record → movement bonus | `:289` |
| `senses` | record → senses bonus | `:290` |
| `skills` | record → skill bonus | `:291` |
| `maneuverDC` | plain formula string, initial `''` | `:292` |
| `spellDC` | plain formula string, initial `''` | `:293` |

`CONFIG.A5E.bonusTypes` lists the ten record keys (`src/config/registerBonusesConfig.ts:2-13`); `bonusDialogKeys` maps each to its config dialog (`:15-26`); `bonusLabels` holds UI strings (`:28-89`). `maneuverDC` and `spellDC` are not in `bonusTypes`; the sheet shows them as two free-text "Global Bonuses" fields.

Every record bonus shares the base fields (`src/dataModels/actor/Bonuses.ts:15-30`):

| Field | Initial | Notes |
|---|---|---|
| `formula` | `''` | A roll-formula string. Empty formulas are ignored everywhere (except senses with `unit: 'unlimited'`). |
| `label` | `''` | Shown in roll dialogs; falls back to a generated `defaultLabel`. |
| `default` | `true` | Whether the bonus is **pre-selected** in roll dialogs (section 7). Does not affect prep-time numbers. |
| `img` | `'icons/svg/upgrade.svg'` | |
| `defaultLabel` | `''`, **not persisted** | Filled in during matching. |

Type-specific fields:

| Bonus type | Extra fields | `context` fields (actor side) | Cite |
|---|---|---|---|
| abilities | none | `abilities[]` (initial `[]`), `types[]` (initial `['check','save']`), `requiresProficiency` (false) | `src/dataModels/actor/Bonuses.ts:32-37`; `src/dataModels/actor/Contexts.ts:10-29` |
| attacks | none | `attackTypes[]` ([]), `spellLevels[]` ([]), `requiresProficiency` (false) | `src/dataModels/actor/Bonuses.ts:39-44`; `src/dataModels/actor/Contexts.ts:39-51` |
| damage | `damageType` ('') | `attackTypes[]`, `damageTypes[]`, `isCritBonus` (false), `spellLevels[]` | `src/dataModels/actor/Bonuses.ts:46-52`; `src/dataModels/actor/Contexts.ts:61-74` |
| exertion | none | no context | `src/dataModels/actor/Bonuses.ts:54-58` |
| healing | `healingType` ('healing') | `healingTypes[]` (initial `['healing']`), `spellLevels[]` | `src/dataModels/actor/Bonuses.ts:60-66`; `src/dataModels/actor/Contexts.ts:80-89` |
| hitPoint | none | `perLevel` (false) | `src/dataModels/actor/Bonuses.ts:68-73`; `src/dataModels/actor/Contexts.ts:98-102` |
| initiative | none | `abilities[]`, `skills[]` | `src/dataModels/actor/Bonuses.ts:75-80`; `src/dataModels/actor/Contexts.ts:112-121` |
| movement | `unit` ('feet') | `movementTypes[]`, `isHover` (false) | `src/dataModels/actor/Bonuses.ts:82-88`; `src/dataModels/actor/Contexts.ts:130-139` |
| senses | `unit` ('feet') | `senses[]`, `otherwiseBlind` (false) | `src/dataModels/actor/Bonuses.ts:90-96`; `src/dataModels/actor/Contexts.ts:149-158` |
| skills | none | `skills[]`, `passiveOnly` (false), `requiresProficiency` (false) | `src/dataModels/actor/Bonuses.ts:98-103`; `src/dataModels/actor/Contexts.ts:165-175` |

The grant-side context schemas (`*BonusContextGrant`) are the same minus the target-list field, plus `default` (`src/dataModels/actor/Contexts.ts:3-5` and each `…Grant` export).

### 6.2 Where grant bonuses and hand-entered bonuses meet

Bonuses reach `system.bonuses` from three sources:

| Source | Persisted? | Id | Cite |
|---|---|---|---|
| A grant's `getApplyData` | yes, in the actor source | random, recorded in the grant's `applied.bonusId` | section 2.3 |
| The sheet's "add bonus" button | yes | random | `src/documents/actor/actor.svelte.ts:3036-3047` |
| An active effect whose change key is `flags.a5e.effects.bonuses.<type>` and whose value is a whole bonus object | **no**; written into the prepared `system.bonuses.<type>.<newRandomId>` each time effects apply | a fresh random id on every prep | `src/documents/activeEffect/ae.svelte.ts:88-98`, `:130-146`; key registration `src/documents/activeEffect/utils/modifyBaseOptions.ts:215-225` |

The first two are the same thing once written. A grant writes a normal entry into `system.bonuses.<type>` with a random id (section 2.3); a player clicking "add bonus" writes an empty `{}` entry with a random id that the schema fills with initials (`src/documents/actor/actor.svelte.ts:3036-3047`). `BonusesManager` reads `actor.system.bonuses` and does not distinguish them (`src/managers/BonusesManager.ts:35-38`). The only difference is presentational: the Bonuses tab asks `grantBonuses` whether an id belongs to a grant and, if so, shows a "Granted By" info icon instead of the delete button (`src/view/sheets/pages/ActorBonusesPage.svelte:10-18`, `:162-183`).

Consequences for consumers:

- To list bonuses that are in force, read the **prepared** `system.bonuses` (it includes effect-injected bonuses; the source does not). To label a bonus with its source feature, join through item `system.grants.*.applied.bonusId` (section 2.4). An effect-injected bonus has no stable id, so do not key on its id across exports. Effect-injected bonuses exist only for the six keys registered in `modifyBaseOptions.ts` (`abilities`, `attacks`, `damage`, `healing`, `initiative`, `skills`); the full effect-phase story is in [09](09-active-effects.md).
- For a bonus grant, the player's choice (which skill, which ability) is recorded **only** in the created bonus's context (`context.skills`, `context.abilities`, …); the `bonus` receipt has no `selected` field (`src/dataModels/item/Grants/common.ts:9-14`).
- A manually added bonus starts with empty target lists (`abilities: []`, `skills: []`, …), which match nothing until configured, except where empty means "all" (section 7.1).

### 6.3 Bonuses can be changed by active effects

`BonusesManager` is created in `prepareBaseData` and keeps a reference to the `system.bonuses` object (`src/managers/BonusesManager.ts:37`); its methods are called later in `prepareDerivedData` and at roll time, so they see whatever active effects have written into `system.bonuses` by then. Effect keys `system.bonuses.maneuverDC` / `system.bonuses.spellDC` are registered (`src/config/registerEffectLocalizationConfig.ts:207-208`). Effect phases and ordering are in [09](09-active-effects.md) and [01](01-orientation.md).

---

## 7. Context matching (exact rules)

This section is the part consumer 3 must reproduce exactly. All functions are in `src/managers/BonusesManager.ts`. Common to all: **a bonus whose `formula` is empty (falsy) never matches** (only senses has an exception). Target-list fields are compared with `Array.includes` on strings.

### 7.1 Matching table

| Bonus type | Function | A bonus matches when | Empty list means | Cite |
|---|---|---|---|---|
| abilities (specific ability) | `prepareAbilityBonuses(ablKey, type)` | `context.abilities` includes `ablKey` **and** `context.types` includes `type` (`'base'`, `'check'` or `'save'`) **and** (`!requiresProficiency` or the ability's **save** is proficient) | `abilities: []` → never; `types: []` → never | `:305-344`, test `:315-328`; proficiency source `:312` |
| abilities (global) | `prepareGlobalAbilityBonuses(type)` | `types` includes `type`, `requiresProficiency` is false, and `abilities` is exactly the set of all six ability keys (order ignored) | n/a | `:346-377`; set equality `src/utils/arraysAreEqual.ts:9-16` |
| attacks | `prepareAttackBonuses(item, attackType)` | `context.attackTypes` includes the roll's attack type **and** (item is not a spell, or `spellLevels` is empty, or `spellLevels` includes the spell's level as a string) | `attackTypes: []` → never; `spellLevels: []` → all levels | `:379-416`, test `:391-400` |
| damage | `_prepareGlobalDamageBonuses(item, rolls)` (roll time) / `prepareGlobalDamageBonuses` (same test, other input shape) | The action has at least one attack roll (else nothing matches); (`attackTypes` empty or includes the first attack roll's `attackType`, defaulting to `'meleeWeaponAttack'`) **and** (non-spell, or `spellLevels` empty, or includes the level) **and** (`damageTypes` empty or shares a value with the action's damage rolls' types) | `attackTypes: []` → all; `damageTypes: []` → all; `spellLevels: []` → all | `:477-521`, test `:493-505`; `:434-475`, test `:447-459` |
| healing | `_prepareGlobalHealingBonuses(item, rolls)` / `prepareGlobalHealingBonuses` | The action has at least one healing roll; (`healingTypes` empty or shares a value with the action's healing types) **and** (non-spell, or `spellLevels` empty, or includes the level) | `healingTypes: []` → all (but the schema initial is `['healing']`); `spellLevels: []` → all | `:563-604`, test `:577-588`; `:523-561` |
| hitPoint | `prepareHitPointsBonuses()` | Any non-empty formula | no context filter | `:418-428` |
| initiative | `prepareInitiativeBonuses({abilityKey, skillKey})` | (no `abilityKey`, or `abilities` empty, or includes it) **and** (no `skillKey`, or `skills` empty, or includes it); the key `'none'` is treated as absent | `[]` → all | `:606-638`, test `:619-627`, `'none'` `:616-617` |
| movement | `prepareMovementBonuses(type)` | `movementTypes` includes the movement key | `[]` → never | `:640-663` |
| senses | `prepareSensesBonuses(type)` | (`formula` non-empty **or** `unit === 'unlimited'`) **and** `senses` includes the sense key | `[]` → never | `:665-688`, test `:668-675` |
| skills (specific skill) | `prepareSkillBonuses(skillKey, abilityKey, type, includeAbilityBonuses)` | `skills` includes `skillKey` **and** not (`type !== 'passive'` and `passiveOnly`) **and** (`!requiresProficiency` or `skill.proficient !== 0`) | `[]` → never | `:690-737`, test `:703-712` |
| skills (global) | `prepareGlobalSkillBonuses(type)` | `requiresProficiency` false, passive rule as above, `skills` exactly equals all skill keys | n/a | `:739-769` |
| exertion | `getExertionBonusFormula()` | Any non-empty trimmed formula | no context | `:163-174` |

The asymmetry is the main trap: **for attacks, abilities, skills, movement and senses an empty target list matches nothing; for damage, healing and initiative an empty list matches everything.** And `spellLevels` is a filter that only bites when the item is a spell.

Fields stored but **not** used by the matching functions:

- `attacks.context.requiresProficiency`: declared (`src/dataModels/actor/Contexts.ts:43`), shown in the UI (`src/utils/getContextsMap.ts:107-108`), but `prepareAttackBonuses` never reads it (`src/managers/BonusesManager.ts:391-400`).
- `damage.context.isCritBonus`: not a match filter; it decides *where* a matched untyped bonus goes at roll time (crit-only formula vs ordinary modifier, `src/managers/RollPreparationManager.ts:233-243`).
- `movement.context.isHover`, `senses.context.otherwiseBlind`: stored and edited in the UI (`src/utils/getContextsMap.ts:245-246`, `:290`); not read by `BonusesManager` or `prepareMovement`/`prepareSenses`.
- `damage.damageType` / `healing.healingType` (top-level, not context): not a match filter; they choose how the matched bonus is rolled (7.3).

Details that change numbers:

- **Ability `requiresProficiency` always checks save proficiency**, even for `type: 'check'` or `'base'` (`src/managers/BonusesManager.ts:312`, `:325`).
- **Skill `requiresProficiency`** passes for `proficient` 1 or 2 (`!== 0`, `:709`). Jack of all trades does not count.
- **Spell level** is compared as a string: `spellLevels.includes(\`${spellLevel}\`)` (`:396`). The UI offers keys `'0'`…`'9'` from `CONFIG.A5E.spellLevels` (`src/config.ts:1304-1315`). At roll time the healing variant uses `item.system.level || 1` (`src/managers/BonusesManager.ts:571`), so a cantrip-level (0) healing spell is matched as level 1; the damage variant uses the raw level (`:483`).
- The damage match uses only the **first** attack roll's `attackType`, read as `attackRoll[0][1]?.attackType` (`src/managers/BonusesManager.ts:488`), i.e. it expects `[id, roll]` tuples. But the roll-time caller passes `action.getRollsByType()` (`src/managers/RollStateManager.ts:55`, `:106`), which groups plain roll objects with `Object.groupBy` (`src/dataModels/item/actions/ActionDataModel.ts:287-290`, `src/utils/groupBy.ts:5-7`), and its damage list is read as objects (`src/managers/BonusesManager.ts:489`). Read literally, `attackRoll[0][1]` is `undefined` at roll time, so `attackType` always falls back to `'meleeWeaponAttack'`: a damage bonus whose `attackTypes` is non-empty matches every attack if it lists `meleeWeaponAttack` and no attack otherwise. This is a reading of the code, not observed in Foundry; see Open questions.
- Attack types are `meleeWeaponAttack`, `rangedWeaponAttack`, `meleeSpellAttack`, `rangedSpellAttack` (`src/config.ts:376-381`; damage UI list `src/config/registerContextsConfig.ts:8-13`). Ability context `types` options are `base`, `check`, `save` (`src/config/registerContextsConfig.ts:2-6`). Healing context options are `healing`, `temporaryHealing`, `hitDice` (`:25-29`).

### 7.2 How matched bonuses combine (prep time)

Combination is always **string concatenation with `' + '`**, then one evaluation. There is no stacking rule, no "highest wins", and no de-duplication: every matched bonus is added.

| Formula wrapper | Joins | Substitutions | Cite |
|---|---|---|---|
| `getAbilityBonusesFormula(abl, type)` | matched formulas | first `@original` → the ability's **source** score (`_source.system.abilities.<abl>.value`) | `src/managers/BonusesManager.ts:121-131` |
| `getSkillBonusesFormula(skill, abl, type, includeAbilityBonuses)` | (ability `check` bonuses for `abl` if `includeAbilityBonuses`, then) skill bonuses; for `type: 'passive'` with expertise dice, appends `3` (characters, default setting) or half the die size | first `@original` → `_source.system.skills.<skill>.value`, a field the skill schema does not define (`src/dataModels/actor/common.ts:396-442`), so it is always `0` | `:257-288`; expertise `:271-285`; ability merge `:730-736` |
| `getAttackBonusFormula(item, type)` | matched formulas | none | `:150-161` |
| `getHitPointsBonusFormula()` | each formula, wrapped as `(formula) * @level` when `context.perLevel` | none | `:176-187` |
| `getInitiativeBonusFormula({…})` | matched formulas | none | `:207-217` |
| `getMovementBonusFormula(type)` | matched formulas | first `@original` → source distance | `:219-229` |
| `getSensesBonusFormula(type)` | matched formulas; if **any** matched bonus has `unit: 'unlimited'`, returns the literal `'unlimited'` | first `@original` → source distance | `:231-246` |
| `getExertionBonusFormula()` | all formulas | none | `:163-174` |
| `getGlobalAbilityBonusesFormula`, `getGlobalSkillBonusesFormula` | matched global formulas | none | `:138-142`, `:296-300` |

`String.prototype.replace` with a string pattern replaces only the **first** `@original` in each formula (e.g. `:125`).

The joined string is then evaluated by `getDeterministicBonus(formula, rollData)` (`src/dice/getDeterministicBonus.ts:11-37`): empty → 0; otherwise `new Roll(formula, rollData).evaluateSync({ strict: false })` and the total. How a non-strict synchronous evaluation treats dice terms is Foundry core behavior, not in this source (the in-code TODO says it "0[s] out full function terms", `:34`). An invalid formula shows a notification and returns `null` (`:29-31`).

**Prep-time numbers include every matching bonus regardless of `default`.** The `default` flag is only consulted by `getDefaultSelections` / `getDefaultSelectionsFromBonuses` (`src/managers/BonusesManager.ts:85-86`, `:99`) for roll dialogs. So a `default: false` skill bonus is in the sheet's skill modifier but not pre-ticked when the skill is rolled.

Where each wrapper is consumed in prep (full formulas in [06](06-derived-calculations.md)):

| Derived value | Bonus input | Cite |
|---|---|---|
| `abilities.<a>.value` | ability bonuses with type `base`, evaluated **without** roll data | `src/documents/actor/actor.svelte.ts:869-877` |
| `abilities.<a>.check/save.deterministicBonus` | `mod` + ability bonuses of that type | `:894-915` |
| `attributes.maneuverDC` | `8 + prof + bonuses.maneuverDC + max(str, dex check mod)` | `:917-932` |
| `attributes.spellDC` | `8 + prof + (bonuses.spellDC \|\| 0) + spellcasting ability check mod` | `:934-949` |
| `attributes.hp.max` | `+ hitPoint bonuses` (for characters, `prepareHitPoints` resets `hp.max` and re-adds them, so they count once) | `:1164-1173`, `:1371-1386` |
| `skills.<s>.deterministicBonus` | `skill.mod` + ability `check` bonuses for the skill's ability + skill bonuses (`check`) | `:1219-1238` |
| `skills.<s>.passive` | `10 + skill.mod + ability check deterministicBonus + skill bonuses (passive, no ability bonuses) + expertise term` (the per-skill `system.skills.<s>.bonuses.check` / `.passive` fields are not referenced by this function or by the check sum above; see [06](06-derived-calculations.md)) | `:1251-1266` |
| `attributes.movement.<m>.distance` | `+ movement bonuses`; a bonus formula that mentions another movement key is evaluated in a second pass | `:1269-1299` |
| `attributes.senses.<s>.distance` | `+ senses bonuses`, or set to unit `'unlimited'` | `:1303-1338` |
| `attributes.exertion.max` | `+ exertion bonuses` (only if class automation is available) | `:1345-1368` |

Note the passive score adds the ability's check `deterministicBonus` (which already includes ability check bonuses), so ability bonuses are not added twice.

### 7.3 Roll time (summary; detail in [07](07-roll-time-math.md))

At roll time the dialogs call the same `prepare*` functions to build the list, `getDefaultSelections` to pre-tick bonuses with `default !== false` and a non-empty formula (`src/managers/BonusesManager.ts:60-89`), then `getSelectedBonusesFormula(type, ids)` joins the chosen formulas with `' + '` (`:104-108`). This path does **not** substitute `@original` and does not re-check contexts. The formula string is kept unevaluated and becomes a term of the d20 or damage roll (`src/managers/ModifierManager.ts:77-97`, `:130-150`, `:189-214`, `:216-236`, `:266-283`).

Damage and healing bonuses are matched once per action (`src/managers/RollStateManager.ts:105-121`). After the dialog, a selected damage bonus with a `damageType` becomes its own damage roll of that type (`src/managers/RollPreparationManager.ts:162-184`); one without a type (or `'null'`) is folded into the first damage roll as a modifier, or into the crit-only formula if `context.isCritBonus` (`:233-243`, `:299-310`). Healing bonuses with `healingType` `healing` (or empty) and `temporaryHealing` become separate healing rolls (`:186-216`).

`maneuverDC` and `spellDC` are not matched at all: they are global strings added to the DC formula (`src/documents/actor/actor.svelte.ts:922`, `:940`; spell book DCs `src/dataModels/actor/SpellBook.ts:117-122`).

---

## 8. Checked against samples

Samples: `exports/2026-11-27-a5e-1.5.3/`, five level-9 single-class characters, all reporting `meta.systemVersion` `1.5.3`, so the source reading applies without a version caveat. "Source" means the enriched export's `source` (stored document); "derived" means `derived.system` (prepared actor).

### 8.1 Grant types present on items

Counts are grants in `source.items[].system.grants`, grouped by grant type (all item types combined). "Applied" counts grants with `applied.isApplied: true`.

| Grant type | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| ability | 11 (4 applied) | 11 (3) | 11 (3) | 11 (3) | 11 (3) |
| attack | | | | 1 (1) | |
| exertion | | | | 1 (1) | 1 (1) |
| expertiseDice | 1 (1) | 2 (2) | 2 (2) | | |
| feature | 27 (18) | 36 (22) | 30 (19) | 39 (22) | 43 (25) |
| item | 3 (1) | 2 (1) | 2 (0) | 2 (0) | 2 (0) |
| movement | 2 (2) | 1 (1) | 1 (1) | 1 (1) | 2 (2) |
| proficiency | 12 (12) | 6 (5) | 12 (9) | 12 (12) | 11 (11) |
| resource | 9 (9) | 9 (9) | 45 (45) | 18 (18) | 18 (18) |
| rollOverride | 1 (1) | | | | |
| senses | | | | 4 (4) | |
| skill | 1 (1) | | | | |
| trait | 3 (3) | 4 (4) | 1 (0) | 1 (1) | 2 (2) |

Not seen in any sample: `currency`, `damage`, `healing`, `hitPoint`, `initiative`, `maneuver`, `settings`, `skillSpecialty`, `spell`. Each class item carries 10 `ability` grants (presumably the ability score improvement levels); at level 9 most are unapplied, and the rest of each row's `ability` count is one grant on the background. `levelType: 'class'` appears on class/archetype grants and also on some grants on other item types; `optional: true` appears on 12–14 grants per sample.

Every applied grant's `applied.grantType` matched the table in 2.4 (`ability`/`attack`/`movement`/`senses`/`skill` → `bonus` with `bonusType` `abilities`/`attacks`/`movement`/`senses`/`skills`; feature/item → `document`; exertion → `exertion`; and so on). Both exertion receipts store `bonusId: ""` rather than the `null` the code writes (`src/dataModels/item/Grants/ExertionGrant.ts:110`); likely written by a migration (not determinable here).

### 8.2 Bonuses present on the actor

| Bonus type (`system.bonuses.*`) | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| abilities | 4, all `types: ['base']` | 3, `base` | 3, `base` | 3, `base` | 3, `base` |
| attacks | | | | 1 (`attackTypes` two entries, `spellLevels: []`, `default: false`) | |
| movement | 2 (`walk`) | 1 (`walk`) | 1 (`walk`) | 1 (`walk`) | 2 (`walk`; `swim` with formula `@attributes.movement.walk.distance`) |
| senses | | | | 2 (`darkvision`; `blindsight` with a formula referencing blindsight) | |
| skills | 1 (`skills: ['ani']`, `requiresProficiency: true`, formula `+1d4`) | | | | |
| damage, exertion, healing, hitPoint, initiative | none | none | none | none | none |
| `maneuverDC` / `spellDC` | `''` / `''` | `''` / `''` | `''` / `''` | `''` / `''` | `''` / `''` |

Context checks:

- No stored bonus context contains a `default` key, although the grants' `config.context` do. The grant-only `default` field is dropped when the bonus is cleaned against the actor schema (cleaning is Foundry core behavior; consistent with `src/dataModels/actor/Contexts.ts` having no `default` on the actor-side contexts). The bonus's top-level `default` carries the value: the Ranger 9 attack grant has `config.context.default: false` and its bonus has `default: false`, matching `src/dataModels/item/Grants/AttackGrant.ts:106`.
- The Druid 9 skill grant has `skills.base: []`, `options: [ani, nat, sur]`, `total: 1`; its bonus has `context.skills: ['ani']` and the receipt has no `selected`. This confirms that the choice lives only in the bonus context (6.2).
- Every bonus on every actor maps to an applied grant's `bonusId` (no hand-entered bonuses in these samples). The reverse fails on the **Ranger 9**: two applied `senses` grants (heritage and feature, both darkvision) point at `bonusId`s that no longer exist in `system.bonuses.senses`. Their receipts outlived their bonuses (4.3).
- No effect-injected bonuses were in force at export time: for all five samples, `derived.system.bonuses` has exactly the same ids as `source.system.bonuses`. Effects with `flags.a5e.effects.bonuses.*` keys exist on items in every sample, but none were active, so this checks nothing about injection.
- Derived bonuses carry the non-persisted `defaultLabel` field, as `src/dataModels/actor/Bonuses.ts:16-21` predicts.

`system.grants` on the actor: all five samples hold 33–44 entries of the **pre-025 shape** (`grantId`, `grantType`, `itemUuid`, `level`, plus `proficiencyData`/`traitData`/`expertiseDiceData`/`exertionData`/`documentIds`/`bonusId`), and the prepared actor has the same count. In every sample, every current bonus id also appears as a `bonusId` there. 1.5.3 code neither reads nor writes these entries (3.1), so they are migration history; consumers should ignore them and use item receipts.

### 8.3 Persisted grant effects match the actor (with drift)

- Proficiency receipts vs actor: every `skill:`, `savingThrow:`, `tool:`, `armor:` and `tradition:` pick in an applied proficiency grant is present on the actor in the Druid 9, Sorcerer 9 and Herald 9 samples. In the **Ranger 9** and **Berserker 9** samples, 49 `weapon:` picks are in receipts while `system.proficiencies.weapons` is empty, and the Berserker 9's receipts list `armor:light/medium/shield` while its armor list holds only `heavy`. So these lists were changed after the grants applied (consistent with the set-difference undo or a manual edit; which one is not determinable from the export).
- Document receipts: every id in an applied feature/item grant's `documentIds` is an item on the actor (28, 31, 25, 32, 34 ids respectively).

### 8.4 Derived numbers that depend on bonuses

Formulas are in [06](06-derived-calculations.md); here each value is recomputed from source + bonuses and compared to `derived.system`.

| Sample | Value | Recomputed | Derived | Bonus involved |
|---|---|---|---|---|
| Druid 9 | `abilities.dex.value` | 14 + 1 + 1 + 1 = 17 | 17 | three `abilities` bonuses with `types: ['base']`; one formula is `+1`, so the joined formula is `14 + +1 + 1 + 1` and still evaluates |
| Druid 9 | `attributes.maneuverDC` | 8 + 4 + `''` + max(1, 3) = 15 | 15 | dex mod 3 comes from the base bonuses (without them dex 14 gives 2 and DC 14) |
| Druid 9 | `attributes.spellDC` | 8 + 4 + 0 + wis mod 5 = 17 | 17 | wis 18 → 20 from two base bonuses |
| Druid 9 | `attributes.movement.walk.distance` | 0 + 30 + 5 = 35 | 35 | two `movement` bonuses (`walk`) |
| Druid 9 | `skills.ani.deterministicBonus` / `.passive` | 4 + `1d4` → 4; 10 + 4 + 5 + `1d4` → 19 | 4 / 19 | matched skill bonus `+1d4` (`requiresProficiency` satisfied). The dice term contributed **0** to both deterministic values |
| Druid 9 | `attributes.concentration.rollMode` | 0 + one `rollOverride` grant with `overrideType: 'concentration'`, `rollMode: 1` | 1 | prep-time grant (5.2) |
| Druid 9 | `skills.nat.passive` | 10 + 4 + 5 + 3 = 22 | 22 | `expertiseDice` grant (`skill`, `nat`): source `expertiseDice` 0, derived 1, and passive adds 3 |
| Sorcerer 9 | `abilities.cha.value`, `con.value` | 18 + 1 + 1 = 20; 14 + 1 + 1 = 16 | 20; 16 | `base` ability bonuses |
| Sorcerer 9 | `attributes.hp.max` | class maxHP 38 + con mod 3 × 9 + 0 = 65 | 65 | con mod 3 depends on the base bonuses (without them 2, giving 56) |
| Sorcerer 9 | `attributes.spellDC` | 8 + 4 + 0 + 5 = 17 | 17 | cha 20 |
| Sorcerer 9 | `skills.prf.passive`, `skills.per.passive` | 10 + 4 + 5 + 3 = 22 each | 22, 22 | two `expertiseDice` grants |
| Herald 9 | `abilities.str.value` → `attributes.maneuverDC` | 18 + 1 + 1 = 20 → 8 + 4 + 5 = 17 | 20 → 17 | `base` bonuses |
| Herald 9 | `abilities.cha.value` → `attributes.spellDC` | 18 + 1 = 19 → 8 + 4 + 4 = 16 | 19 → 16 | the +1 does not change the modifier, so the DC is unchanged by it |
| Herald 9 | `attributes.movement.walk.distance` | 0 + 30 = 30 | 30 | `movement` bonus |
| Herald 9 | `skills.inv.passive` (not proficient) | 10 + 0 + 0 + 3 = 13 | 13 | `expertiseDice` grant on an unproficient skill |
| Ranger 9 | `abilities.dex.value` → `attributes.maneuverDC` | 18 + 1 + 1 = 20 → 8 + 4 + 5 = 17 | 20 → 17 | `base` bonuses |
| Ranger 9 | `attributes.senses.darkvision.distance` | 0 + 120 = 120 | 120 | one `senses` bonus (the two dangling grants contribute nothing) |
| Ranger 9 | `attributes.senses.blindsight.distance` | formula references `blindsight`, so deferred; evaluates to 0 + 30 × sign(0) − 0 = 0; a zero bonus is skipped | 0 | `senses` bonus (`src/documents/actor/actor.svelte.ts:1319-1336`) |
| Ranger 9 | `attributes.exertion.max` | pool `doubleProf` → 2 × 4 = 8, + no exertion bonuses | 8 (source `max` 0) | `exertion` pool grant, read live from `config.poolType` |
| Berserker 9 | `abilities.con.value` → `attributes.hp.max` | 15 + 1 + 1 = 17 (mod 3) → 82 + 27 + 0 = 109 | 17 → 109 | `base` bonuses |
| Berserker 9 | `attributes.movement.swim.distance` | formula `@attributes.movement.walk.distance` mentions `walk`, so deferred until walk is 30 → 0 + 30 | 30 | deferred `movement` bonus (`src/documents/actor/actor.svelte.ts:1280-1298`) |
| Berserker 9 | `attributes.exertion.max` | `doubleProf` → 8 | 8 | `exertion` pool grant |

All 22 rows match. Three values that changed without any bonus are worth flagging so they are not misattributed: the Sorcerer 9's darkvision (0 → 120), the Herald 9's tremorsense (0 → 60) and the Berserker 9's darkvision (0 → 60) have no `senses` bonus; they come from active effects ([09](09-active-effects.md)).

---

## 9. Open questions / not determinable from source

1. **Damage-bonus attack-type matching at roll time.** `_prepareGlobalDamageBonuses` reads `attackRoll[0][1]?.attackType` (`src/managers/BonusesManager.ts:488`) while its caller passes plain roll objects (`src/dataModels/item/actions/ActionDataModel.ts:287-290`). Read literally, the attack type is always the `'meleeWeaponAttack'` fallback. Not verified in a running Foundry; no sample has a damage bonus with non-empty `attackTypes` stored on the actor. Consumer 3 should check this in Foundry before relying on either behavior.
2. **Roll-override `selected` ignored.** `prepareRollOverrides` applies `abilityCheck`/`abilitySave`/`skill`/`attack` roll modes to every key regardless of `applied.selected` (`src/documents/actor/actor.svelte.ts:1644-1747`). Not determinable whether this is intended. The only sample roll-override grant is `concentration`, which has no keys.
3. **`evaluateSync({ strict: false })` semantics** are Foundry core behavior, not in this source. The Druid 9 sample shows a `1d4` term contributing 0 to a deterministic bonus; whether that holds for every term type (functions, parenthetical dice, `@` references to missing data) is not determinable here.
4. **Whether `_onDelete` hooks run on every client** (and so whether `removeGrantsByItem` runs once or once per client) is Foundry core behavior, not in this source.
5. **Cleaning of unknown keys** (the grant `context.default` disappearing from stored bonuses) is Foundry core `SchemaField` behavior; the samples confirm the outcome but the mechanism is not in this source.
6. `BaseGrant.restriction` (`src/dataModels/item/Grants/BaseGrant.ts:40`) and the bonus-context fields `isHover`, `otherwiseBlind` and attacks' `requiresProficiency` are stored and editable but not read by any 1.5.3 calculation found here. They may be reserved for future use; not determinable.
7. `removeGrantsByLevel` compares every applied grant's `level` to the new **character** level, including `levelType: 'class'` grants (`src/managers/ActorGrantsManager.ts:684`). For a single-class character the two levels are equal; for a multiclass character a class-level grant could be removed by a character-level drop in a different class. Not exercised by the single-class samples.
8. How the Ranger 9 and Berserker 9 lost receipt-listed weapon/armor proficiencies, and how the Ranger 9 lost two granted senses bonuses, cannot be determined from the exports.

### For other notes

- [06](06-derived-calculations.md): skill `deterministicBonus` excludes the ability modifier (it is `skill.mod` + bonuses only; in all five samples, every proficient or expertise skill shows `deterministicBonus === mod`, including the Druid 9's Animal Handling, whose only matching bonus is a dice term); the per-skill `system.skills.*.bonuses.check/passive` fields are not read by `prepareSkills`.
- [09](09-active-effects.md): `flags.a5e.effects.bonuses.<type>` injection via the `custom` change handler (`src/documents/activeEffect/ae.svelte.ts:130-146`), creating a new random bonus id on each prep.
- [04](04-resources.md): `resource` grants are indexed and built into `system.resources` even when not applied (`src/managers/ActorGrantsManager.ts:40-43`).
