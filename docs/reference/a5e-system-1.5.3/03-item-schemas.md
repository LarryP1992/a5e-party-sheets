# 03 — Item Schemas

Scope: every Item subtype's `system` schema, the shared structures items carry (actions, rolls, prompts, consumers, uses, scaling), and what `ItemA5E` derives on top. Read at A5E tag `1.5.3` (commit `140fbef`).

Related notes: actor-side schema in [02](02-character-actor-schema.md); `grants` contents in [05](05-grants-and-bonuses.md); resource recovery and the actor `resources` map in [04](04-resources.md); actor math that consumes class items in [06](06-derived-calculations.md); how rolls/prompts/consumers are evaluated at activation in [07](07-roll-time-math.md); `getRollData()` in [08](08-getrolldata.md); CONFIG tables in [10](10-config-tables.md); migrations in [12](12-migrations-and-prior-survey.md).

---

## 1. Concepts you need first

- **A DataModel is a schema in code.** Each `new fields.StringField({ initial: '' })` line declares one stored field, its type and its default, much like a Salesforce custom-field definition. Foundry validates and *cleans* the stored JSON against it on load (Foundry core behavior, not in this source).
- **Stored vs derived.** Stored = what is in the database / raw export (`item.system` source, `item._source.system`). Derived = values the code computes during `prepareBaseData` / `prepareDerivedData` or in getters every time the document loads. Derived data is like a Salesforce formula field: recomputed on every load, never saved. In this note "derived" always cites where it is computed.
- **`persisted: false`** marks a schema field that exists on the in-memory model but is never written to the database (a "transient" field). Several roll/prompt/consumer fields (`id`, `defaultLabel`, `dc`) use it.
- **Discriminated unions.** `TypedSchemaField` picks one of several sub-schemas from the value's `type` key (like a Salesforce record type choosing a page layout). `TypedObjectField` is a map `{ [randomId]: value }`. Rolls, prompts, consumers and grants are all "a map of id → typed value" (Foundry core behavior for the dispatch, not in this source).

---

## 2. Registration

| What | Where |
|---|---|
| Subtype → DataModel map (12 types) | `src/dataModels/item/itemDataModels.ts:14-28` |
| Installed into Foundry | `CONFIG.Item.dataModels = itemDataModels` at `src/hooks/init.ts:95` |
| Document class | `CONFIG.Item.documentClass = ItemA5E` at `src/hooks/init.ts:70`; class defined `src/documents/item/item.svelte.ts:38` |
| Manifest `documentTypes.Item` (same 12 keys) | `public/system.json:318-331` |
| Label table `CONFIG.A5E.itemTypes` | `src/config.ts:788-800` — lists 11 types; **`heritage` is missing** and `archetype` uses `'Types.Item.archetype'` (other entries `'TYPES.Item.*'`) |

The 12 subtypes: `archetype`, `background`, `class`, `culture`, `destiny`, `heritage` (the "origin" items) and `feature`, `hacking`, `interaction`, `maneuver`, `object`, `spell` (the "action" items).

`ItemA5E` groups them with two type guards:

- `isActionItem()` — feature, hacking, interaction, maneuver, object, spell (`src/documents/item/item.svelte.ts:120-129`). Exactly the types whose schema includes `actions` and `uses`.
- `isOriginItem()` — archetype, background, class, culture, destiny, heritage (`src/documents/item/item.svelte.ts:132-141`).

Other files in `src/documents/item/`: `src/documents/item/data.ts` (TypeScript interfaces only: `ClassCastingData`, `RevitalizeOptions`, `ActionActivationOptions`; `src/documents/item/data.ts:3-35`) and `src/documents/item/Currency.ts` (a value class for coin math, not a document; `src/documents/item/Currency.ts:12`).

---

## 3. Shared base fields (every subtype)

`A5EBaseItemData.defineSchema()` spreads seven helpers (`src/dataModels/item/base.ts:32-42`):

| Field | Type | Default | Notes / cite |
|---|---|---|---|
| `description` | HTMLField | `''` | `src/dataModels/item/common.ts:36-38` |
| `secretDescription` | HTMLField | `''` | GM-only text. `src/dataModels/item/common.ts:40-42` |
| `favorite` | Boolean | `false` | `src/dataModels/item/common.ts:50-52` |
| `macro` | JavaScriptField (async) | `''` | Item-level macro. `src/dataModels/item/common.ts:59-61` |
| `source` | String | `''` | Book/source key. `_preCreate` sets `'homebrew'` when blank (`src/documents/item/item.svelte.ts:1622-1625`). `src/dataModels/item/common.ts:68-70` |
| `slug` | String | `''` | Stored slug; the **effective** slug is the getter `item.slug = system.slug \|\| name.slugify({strict:true})` (`src/documents/item/item.svelte.ts:163-165`). `src/dataModels/common.ts:10` |
| `tags` | Set&lt;String&gt; | `[]` | Custom predicate tags. `src/dataModels/common.ts:11-13` |
| `migrationData.version` | Number, nullable | `null` | `src/dataModels/common.ts:23-27` |
| `migrationData.type` | String | `''` | `src/dataModels/common.ts:28` |
| `migrationData.lastMigration.{schema,system,foundry}` | Number / String / String, nullable | — | `src/dataModels/common.ts:29-33` |

There is **no** shared `prerequisites`, `ac` or `uses` on the base: `prerequisite` (singular string) exists only on feature, maneuver and spell; `ac` only on feature and object; `uses` only on the six action types.

### 3.1 Reusable blocks from `src/dataModels/item/common.ts`

**`actions()`** — `actions: new ActionField({ validateKey: isValidId })` (`src/dataModels/item/common.ts:9-11`). Map of 16-char id → action (section 6).

**`armor()`** — `ac` sub-schema (`src/dataModels/item/common.ts:18-29`):

| Field | Type | Default | Notes |
|---|---|---|---|
| `ac.baseFormula` | String | `''` | The authored formula. |
| `ac.formula` | String | `''` | **Overwritten in `prepareDerivedData`** (see 4.3); treat the stored value as stale. |
| `ac.grantsDisadvantage` | Boolean | `false` | |
| `ac.maxDex` | Number ≥0 | `0` | 0 = no cap. |
| `ac.minStr` | Number ≥0 | `0` | |
| `ac.mode` | Number | `2` | `CONFIG.A5E.ARMOR_MODES` `{ADD:1, OVERRIDE:2}` (`src/config.ts:26-29`). |
| `ac.requiresNoShield` | Boolean | `false` | |
| `ac.requiresUnarmored` | Boolean | `false` | |

How the actor turns these into AC: [06](06-derived-calculations.md).

**`uses()`** — item-level limited uses (`src/dataModels/item/common.ts:77-102`):

| Field | Type | Default | Allowed values |
|---|---|---|---|
| `uses.value` | Integer ≥0 | `0` | current uses (stored) |
| `uses.max` | String | `''` | a formula string, evaluated at use time |
| `uses.per` | String | `''` | sheet offers `CONFIG.A5E.resourceRecoveryOptions` keys (`src/view/sheets/components/item/UsesConfiguration.svelte:100-104`; table `src/config.ts:1125-1138`): shortRest, longRest, recharge, countdown, round, turn, minute, hour, day, week, month, year. Not enforced by the schema. |
| `uses.recharge.formula` | String | `''` | |
| `uses.recharge.threshold` | Integer | `0` | |
| `uses.recharge.type` | String, `choices` | `'recoverAll'` | `CONFIG.A5E.usesRecoveryTypeOptions` = recoverAll, formula, loseAll (`src/config.ts:1960-1964`) |
| `uses.countdown.size` | Integer | `6` | |
| `uses.countdown.threshold` | Integer | `6` | |

Recovery behavior: [04](04-resources.md).

---

## 4. `ItemA5E`: what the document class derives

`ItemA5E` (`src/documents/item/item.svelte.ts:38`) adds no schema fields. It adds **in-memory** state, getters and lifecycle hooks. None of this is in the raw export; the website sees it only if the export macro serializes it (see section 9).

### 4.1 Data preparation order

Foundry calls `prepareBaseData` then `prepareDerivedData` on each item (Foundry core behavior, not in this source). A5E's overrides:

1. `_initialize` resets the managers and `tags`, then core initialization builds the `system` DataModel (`src/documents/item/item.svelte.ts:348-356`). Building `system.actions` already runs each action's, roll's and prompt's `prepareBaseData` (step 3 below), so those finish **before** the item's own `prepareBaseData`.
2. `prepareBaseData` (`src/documents/item/item.svelte.ts:363-376`):
   - `this.actions = new ActionsManager(this)` for every type (non-action types get an empty map). The manager copies each action's map key into `action.id` and picks `actions.default`: the action with `default: true`, else the first (`src/managers/ActionsManager.ts:11-31`).
   - `this.grants = new ItemGrantsManager(this)` for features (`src/documents/item/item.svelte.ts:368`) and origin items (`src/documents/item/item.svelte.ts:583`). Grants are covered in [05](05-grants-and-bonuses.md).
   - `populateTags()` builds `item.tags` (a Set used by predicates): `type:<type>`, `source:<source>`, `<type>:slug:<slug>`, `<type>:id:<id>`, the custom `system.tags`, plus per-type tags (`src/documents/item/item.svelte.ts:379-564`). Object tags always add `object:rarity:mundane` whatever `system.rarity` is (`src/documents/item/item.svelte.ts:451`).
   - objects that are containers get `this.containerItems = new ContainerManager(this)` (`src/documents/item/item.svelte.ts:571-575`). **Side effect:** the ContainerManager constructor can call `item.update()` to delete entries whose UUID no longer resolves (`src/managers/ContainerManager.ts:24-46`), so data prep can write to the database.
   - class and archetype items get `this.casting = this.prepareCasterData()` (`src/documents/item/item.svelte.ts:593-604`, `src/documents/item/item.svelte.ts:607-657`), a `ClassCastingData` object (`src/documents/item/data.ts:3-13`) built from `CONFIG.A5E.casterProgression[system.spellcasting.casterType]` (`src/config/registerClassesConfig.ts:253-328`). A class with no caster type falls back to its archetype's `casting` (`src/documents/item/item.svelte.ts:609-611`). The slot/point math is [06](06-derived-calculations.md)'s subject.
3. (Runs during step 1.) `ActionField.initialize` calls each action's `init()`, which calls its `prepareBaseData()`: fill `img`, copy map keys into consumer/prompt/roll `id`, run each prompt's and roll's `prepareBaseData()` (`src/dataModels/item/actions/ActionDataModel.ts:214-216`, `src/dataModels/item/actions/ActionDataModel.ts:298-321`, `src/dataModels/item/actions/ActionDataModel.ts:364-374`); see 6.
4. `prepareDerivedData` (`src/documents/item/item.svelte.ts:677-686`): calls every action's `prepareDerivedData()` (`src/managers/ActionsManager.ts:33-35`), then for `object` and `feature` runs `prepareArmorData()`.

### 4.2 `prepareArmorData` rewrites `system.ac.formula`

`src/documents/item/item.svelte.ts:689-713`. If `ac.baseFormula` is empty nothing happens. Otherwise:

1. `formula = baseFormula`.
2. If `maxDex > 0`, every `@dex.mod` / `@abilities.dex.mod` becomes `min(@dex.mod, <maxDex>)` (`src/documents/item/item.svelte.ts:697-702`).
3. If the item is an `object` with `damagedState === 2` (`CONFIG.A5E.DAMAGED_STATES.BROKEN`, `src/config.ts:83-87`): armor becomes `10 + max(floor((<f> - 10) / 2), 1)`, anything else `max(floor((<f>) / 2), 1)` (`src/documents/item/item.svelte.ts:704-710`).
4. Result written to `system.ac.formula` in memory (`src/documents/item/item.svelte.ts:712`).

So the prepared `ac.formula` is derived and the stored one is a leftover. Read the prepared value (or recompute with these rules).

### 4.3 Getters (computed on access, never stored)

| Getter | Applies to | Returns | Cite |
|---|---|---|---|
| `sourceId` | all | `_stats.compendiumSource \|\| null` | `src/documents/item/item.svelte.ts:158-160` |
| `slug` | all | `system.slug \|\| name.slugify({strict:true})` | `src/documents/item/item.svelte.ts:163-165` |
| `class` | archetype | the actor's class item whose `slug === system.class` | `src/documents/item/item.svelte.ts:172-186` |
| `classLevels` | class: `system.classLevels`; archetype: its class's | number | `src/documents/item/item.svelte.ts:189-199` |
| `associatedLevels` | class | level keys of `hp.levels` with a non-zero value | `src/documents/item/item.svelte.ts:210-221` |
| `archetype` | class | actor archetype whose `system.class === this.slug` | `src/documents/item/item.svelte.ts:224-235` |
| `averageHP` | class | `floor(hitDice.size / 2) + 1` | `src/documents/item/item.svelte.ts:238-244` |
| `hitDice` | class: `{current: totalHitDice - hp.hitDiceUsed, total: totalHitDice, size: hp.hitDiceSize}`; others `{0,0,0}` | object | `src/documents/item/item.svelte.ts:247-261` |
| `isStartingClass` | class | `actor.system.classes.startingClass === slug` | `src/documents/item/item.svelte.ts:264-271` |
| `maxHP` | class | `prepareMaxHitPoints()`: sum of `hp.levels[n]` for `n <= actor.levels.character` (20 with no actor) | `src/documents/item/item.svelte.ts:274-277`, `src/documents/item/item.svelte.ts:660-670` |
| `totalHitDice` | class | `classLevels` | `src/documents/item/item.svelte.ts:280-283` |
| `container` | object | looks `system.containerId` up **as an id** (`actor.items.get`) | `src/documents/item/item.svelte.ts:290-299` (see 8.2: the stored value is a UUID) |
| `containerItemNames`, `contents` | container objects | names / child documents from the ContainerManager | `src/documents/item/item.svelte.ts:302-318` |
| `weight` | object | container: `containerItems.weight + system.weight`; other: `system.weight` | `src/documents/item/item.svelte.ts:321-330` |
| `spellBook` | spell | `system.spellBook` | `src/documents/item/item.svelte.ts:337-343` |

Note on `maxHP`: the cap is the **character** level, not the class's own level (`src/documents/item/item.svelte.ts:664`).

`getRollData()` adds `actorTransfer = {level, hitDiceSize, hitDiceUsed}` for class items only (`src/documents/item/item.svelte.ts:1553-1591`); full roll-data shape in [08](08-getrolldata.md).

### 4.4 Lifecycle hooks that change stored data

| Hook | Effect | Cite |
|---|---|---|
| `_preCreate` (all) | Tries to stamp `migrationData`, but the update key is written as `'this.system.migrationData'` (with a stray `this.`), so it does not hit `system.migrationData`. Runs the import migration if the doc's version is older. Sets `system.source = 'homebrew'` when blank. | `src/documents/item/item.svelte.ts:1602-1634` |
| `_preCreateFeature` | Refuses `featureType: 'driverFeature'` on non-vehicle actors; on a character, `options.keepId = true` and applies grants | `src/documents/item/item.svelte.ts:1639-1659` |
| `_preCreateSpell` | Refuses creation on an actor when `system.spellBook` is empty | `src/documents/item/item.svelte.ts:1666-1674` |
| `_preCreateOrigin` | On an actor: `keepId`, applies initial grants | `src/documents/item/item.svelte.ts:1681-1702` |
| `_preCreateClass` | Forces `classLevels = 1`, `hp.hitDiceUsed = 0`, `hp.levels.2..20 = 0`; first class on the actor sets `system.classes.startingClass` and `hp.levels.1 = hitDiceSize`, otherwise `hp.levels.1 = 0`; a class whose slug already exists levels up the existing one instead (returns false) | `src/documents/item/item.svelte.ts:1709-1745` |
| `_preUpdateClass` | Changing `hp.hitDiceSize` on the starting class (or a sidebar class) also sets `hp.levels.1`; slug change updates `startingClass`; `hp.hitDiceUsed` clamped to `[0, totalHitDice]`; a `classLevels` change runs leveled grants and can veto the update | `src/documents/item/item.svelte.ts:1839-1874` |
| `_preUpdateObject` | Changing `objectType` away from container clears children's `containerId` and the `system.items` map | `src/documents/item/item.svelte.ts:1787-1814` |
| `_onCreate` | Sets each embedded effect's `origin` to the item UUID | `src/documents/item/item.svelte.ts:1881-1898` |
| `_onCreateObject` | Containers: on an actor either unpack (`contentsOnly`) or copy contents onto the actor; clears a `containerId` that no longer resolves; sets every `quality`/`quantity` consumer's `itemId` to this item's `_id` | `src/documents/item/item.svelte.ts:1905-1943` |
| `_onDelete*` | Feature/origin: removes the grants it applied; object: clears children's `containerId`, removes itself from its container; class: clears `startingClass`, deletes its archetype | `src/documents/item/item.svelte.ts:1973-2063` |

---

## 5. Per-type schemas

Every type also has the base fields of section 3. "Config" names the `CONFIG.A5E` table the sheet offers for that field; unless the cell says `choices`, the schema does **not** enforce it (any string is accepted). Table contents are in [10](10-config-tables.md).

### 5.1 `class` — `src/dataModels/item/ClassDataModel.ts`

| Field | Type | Default | Notes |
|---|---|---|---|
| `archetypeLevel` | Number 0–20 | `3` | Level at which the archetype is chosen. `src/dataModels/item/ClassDataModel.ts:9-15` |
| `classLevels` | Number 0–20 | `0` | Levels in this class (stored). Forced to 1 on create. `src/dataModels/item/ClassDataModel.ts:16-22` |
| `maxLevel` | Number 0–20 | `20` | `src/dataModels/item/ClassDataModel.ts:23-29` |
| `hp.hitDiceSize` | Number 4–20 | `6` | Die size (8 = d8). `src/dataModels/item/ClassDataModel.ts:31-37` |
| `hp.hitDiceUsed` | Number ≥0 | `0` | Spent hit dice. `src/dataModels/item/ClassDataModel.ts:38-43` |
| `hp.levels.1` … `hp.levels.20` | Number ≥0 | `0` each | HP gained at each **character** level (a fixed 20-key object, not an array). `src/dataModels/item/ClassDataModel.ts:44-54` |
| `grants` | GrantsField | 7 starter grants (armor, weapon, tool, save, skill proficiencies; 1st-level features; starting equipment) | `src/dataModels/item/ClassDataModel.ts:56-140`; see [05](05-grants-and-bonuses.md) |
| `resources[]` | Array of `{name, consumable, displayOnCore, reference, recovery, slug}` | `[]` | `name` default `'New Resource'`, `consumable` false, `displayOnCore` true, `reference.1..20` strings (per-level value), `recovery` `'longRest'`, `slug` `''`. `src/dataModels/item/ClassDataModel.ts:141-156`. How these become actor resources: [04](04-resources.md) |
| `spellcasting.ability.base` | String | `'none'` | Ability key. `src/dataModels/item/ClassDataModel.ts:158-159` |
| `spellcasting.ability.options` | String[] | `[]` | `src/dataModels/item/ClassDataModel.ts:160-163` |
| `spellcasting.ability.value` | String | `'none'` | `src/dataModels/item/ClassDataModel.ts:164` |
| `spellcasting.casterType` | String | `'none'` | Key of `CONFIG.A5E.casterProgression` (`src/config/registerClassesConfig.ts:253`): none, fullCaster, halfCaster, tertiaryCaster, quaternaryCaster, halfCasterWithFirstLevel, artificerA5e, elementalist, herald, psion, warlockA5e, warlock5e, wielder. `src/dataModels/item/ClassDataModel.ts:166` |
| `spellcasting.maxPreparedFormula` | String | `'0'` | Formula. `src/dataModels/item/ClassDataModel.ts:167` |
| `wealth` | String | `''` | Starting-wealth text/formula. `src/dataModels/item/ClassDataModel.ts:169` |

What feeds actor math: `classLevels` (character level and hit dice total), `hp.levels` (max HP), `hp.hitDiceSize`/`hitDiceUsed` (hit dice pools), `spellcasting.*` (casting), `resources` (class resources). The actor-side computation is in [06](06-derived-calculations.md).

### 5.2 `archetype` — `src/dataModels/item/ArchetypeDataModel.ts`

| Field | Type | Default | Notes |
|---|---|---|---|
| `class` | String | `''` | **Slug** of the parent class; joins via `item.class` getter. `src/dataModels/item/ArchetypeDataModel.ts:7` |
| `grants` | GrantsField | `{}` | `src/dataModels/item/ArchetypeDataModel.ts:8` |
| `resources[]` | same shape as class resources | `[]` | `src/dataModels/item/ArchetypeDataModel.ts:9-38` |
| `spellcasting.{ability.{base,options,value}, casterType, maxPreparedFormula}` | as class | `'none'`/`[]`/`'none'`/`'none'`/`'0'` | `src/dataModels/item/ArchetypeDataModel.ts:39-54` |

### 5.3 `background`, `culture`, `heritage`, `destiny`

| Type | Fields beyond base | Cite |
|---|---|---|
| `background` | `grants` (starter: Default ASI, Skill Proficiencies, Background Feature, Suggested Equipment (optional), Tool Proficiencies) | `src/dataModels/item/BackgroundDataModel.ts:8-45` |
| `culture` | `grants` (starter: Culture Features, Languages) | `src/dataModels/item/CultureDataModel.ts:8-25` |
| `heritage` | `heightFormula` String `''`, `weightFormula` String `''`, `grants` (starter: Base Movement walk 30 ft, Traits, Heritage Gifts, Paragon Gifts at level 10) | `src/dataModels/item/HeritageDataModel.ts:8-50` |
| `destiny` | `sourceOfInspiration`, `inspirationFeature`, `fulfillmentFeature`: String `''` each (no grants field) | `src/dataModels/item/DestinyDataModel.ts:5-9` |

Starter grants are created by `createInitialGrant`, which gives each one a random id key (`src/utils/createInitialGrant.ts:4-16`). So two freshly created backgrounds have different grant ids.

### 5.4 `feature` — `src/dataModels/item/FeatureDataModel.ts`

Includes `actions`, `ac` and `uses` (`src/dataModels/item/FeatureDataModel.ts:45-53`).

| Field | Type | Default | Config / notes |
|---|---|---|---|
| `asi` | String[] | `[]` | ability keys. `src/dataModels/item/FeatureDataModel.ts:9-12` |
| `class` | String | `''` | `src/dataModels/item/FeatureDataModel.ts:13` — the feature sheet does **not** write this field |
| `classes` | String | `''` | marked `@deprecated` (`src/dataModels/item/FeatureDataModel.ts:14-15`), yet the sheet's class picker writes `system.classes` from `CONFIG.A5E.classes` / `classes5e` (`src/view/sheets/components/item/FeatureConfiguration.svelte:60-100`) |
| `concentration` | Boolean | `false` | `src/dataModels/item/FeatureDataModel.ts:16` |
| `featClasses` | String[] | `[]` | The sheet reads `CONFIG.A5E.featClasses` (`src/view/sheets/components/item/FeatureConfiguration.svelte:28`), but no file in `src/config*` defines that key; option source not determinable from source. `src/dataModels/item/FeatureDataModel.ts:17-20` |
| `followerType` | String | `''` | `CONFIG.A5E.followerTypes` (`src/config.ts:713`). `src/dataModels/item/FeatureDataModel.ts:21` |
| `experienceType` | String | `'inexperienced'` | `CONFIG.A5E.followerExperienceTypes` (`src/config.ts:737`). `src/dataModels/item/FeatureDataModel.ts:22` |
| `featType` | String | `''` | `CONFIG.A5E.featTypes`: basic, first, second, third, fourth (`src/config.ts:654-660`). `src/dataModels/item/FeatureDataModel.ts:23` |
| `featureType` | String | `''` | `CONFIG.A5E.featureTypes`: background, boon, class, culture, destiny, driverFeature, feat, followerFeature, heritage, knack, legendaryAction, monster, naturalWeapon, paragon, other (`src/config.ts:662-678`). `src/dataModels/item/FeatureDataModel.ts:24` |
| `grants` | GrantsField | `{}` | `src/dataModels/item/FeatureDataModel.ts:25` |
| `hidden` | Boolean | `false` | `src/dataModels/item/FeatureDataModel.ts:27` |
| `prerequisite` | String | `''` | `src/dataModels/item/FeatureDataModel.ts:28` |
| `requiresBloodied` | Boolean | `false` | `src/dataModels/item/FeatureDataModel.ts:29` |
| `synergy` | String | `''` | Free text. `CONFIG.A5E.synergies` is built at runtime from the `synergy` values of compendium feats (`src/utils/db/indexCompendiaFields.ts:163-181`). `src/dataModels/item/FeatureDataModel.ts:30` |

### 5.5 `maneuver` — `src/dataModels/item/ManeuverDataModel.ts`

Includes `actions`, `uses` (`src/dataModels/item/ManeuverDataModel.ts:41-46`).

| Field | Type | Default | Notes |
|---|---|---|---|
| `concentration` | Boolean | `false` | `src/dataModels/item/ManeuverDataModel.ts:8` |
| `degree` | Integer ≥0 | `0` | `CONFIG.A5E.maneuverDegrees` 0–5 (`src/config.ts:880`). `src/dataModels/item/ManeuverDataModel.ts:9-15` |
| `exertionCost` | Integer ≥0 | `0` | Exertion points to use it. The consumer that actually spends exertion is a `resource` consumer with `resource: 'exertion'` (6.4). `src/dataModels/item/ManeuverDataModel.ts:16-21` |
| `isStance` | Boolean | `false` | `src/dataModels/item/ManeuverDataModel.ts:22` |
| `prerequisite` | String | `''` | `src/dataModels/item/ManeuverDataModel.ts:23` |
| `tradition` | String | `''` | `CONFIG.A5E.maneuverTraditions` (`src/config.ts:893`). `src/dataModels/item/ManeuverDataModel.ts:24` |

### 5.6 `spell` — `src/dataModels/item/SpellDataModel.ts`

Includes `actions`, `uses` (`src/dataModels/item/SpellDataModel.ts:59-64`).

| Field | Type | Default | Notes |
|---|---|---|---|
| `classes` | String[] | `[]` | `CONFIG.A5E.classSpellLists` (`src/config/registerCharacterClassesConfig.ts:2`). `src/dataModels/item/SpellDataModel.ts:8-11` |
| `components.vocalized` / `.seen` / `.material` | Boolean | `false` | `CONFIG.A5E.spellComponents` (`src/config.ts:1288`). `src/dataModels/item/SpellDataModel.ts:12-16` |
| `concentration` | Boolean | `false` | `src/dataModels/item/SpellDataModel.ts:17` |
| `disciplines` | String[] | `[]` | `CONFIG.A5E.psionicDisciplines` (`src/config.ts:1058`). `src/dataModels/item/SpellDataModel.ts:18-21` |
| `level` | Integer ≥0 | `0` | 0 = cantrip; `CONFIG.A5E.spellLevels` 0–9 (`src/config.ts:1304-1315`). `src/dataModels/item/SpellDataModel.ts:22-28` |
| `materials` | String | `''` | `src/dataModels/item/SpellDataModel.ts:29` |
| `materialsConsumed` | Boolean | `false` | `src/dataModels/item/SpellDataModel.ts:30` |
| `prepared` | Number | `0` | `CONFIG.A5E.PREPARED_STATES` `{UNPREPARED:0, PREPARED:1, ALWAYS_PREPARED:2}` (`src/config.ts:129-133`). `src/dataModels/item/SpellDataModel.ts:31` |
| `prerequisite` | String | `''` | `src/dataModels/item/SpellDataModel.ts:32` |
| `rare` | Boolean | `false` | `src/dataModels/item/SpellDataModel.ts:33` |
| `ritual` | Boolean | `false` | `src/dataModels/item/SpellDataModel.ts:34` |
| `schools.primary` | String | `''` | `CONFIG.A5E.spellSchools.primary` (`src/config.ts:1331`). `src/dataModels/item/SpellDataModel.ts:36` |
| `schools.secondary` | String[] | `[]` | `CONFIG.A5E.spellSchools.secondary` (`src/config.ts:1341`). `src/dataModels/item/SpellDataModel.ts:37-40` |
| `spellBook` | String | `''` | **id of a spell book on the owning actor** (`actor.spellBooks.get(item.system.spellBook)`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:301`). Required to create a spell on an actor (4.4). `src/dataModels/item/SpellDataModel.ts:42` |

The spell sheet also writes a `system.requiresBloodied` checkbox (`src/view/sheets/components/item/SpellConfiguration.svelte:214-222`), but the spell schema has no such field. Foundry cleaning would drop that write (Foundry core behavior, not in this source), and no sample spell stores it.

### 5.7 `object` — `src/dataModels/item/ObjectDataModel.ts`

Includes `actions`, `ac`, `uses` (`src/dataModels/item/ObjectDataModel.ts:187-194`). All fields are `required: true` with these defaults:

| Field | Type | Default | Config / notes |
|---|---|---|---|
| `ammunitionDamageMode` | String, **`choices`** `bonus`/`override` | `'bonus'` | `src/dataModels/item/ObjectDataModel.ts:10-15` |
| `ammunitionProperties` | String[] | `[]` | `CONFIG.A5E.ammunitionProperties`. `src/dataModels/item/ObjectDataModel.ts:16-19` |
| `armorCategory` | String | `''` | `CONFIG.A5E.armor` (light/medium/heavy/shield). `src/dataModels/item/ObjectDataModel.ts:20` |
| `armorMods`, `armorProperties` | String[] | `[]` | `CONFIG.A5E.armorMods`, `armorProperties`. `src/dataModels/item/ObjectDataModel.ts:21-28` |
| `attuned` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:29` |
| `attunementHint` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:30` |
| `bulky` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:31` |
| `breakerProperties` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:32-35` |
| `capacity.type` | String | `'weight'` | `CONFIG.A5E.capacityTypes` bulk/count/weight. `src/dataModels/item/ObjectDataModel.ts:37` |
| `capacity.value` | Number ≥0 | `0` | `src/dataModels/item/ObjectDataModel.ts:38` |
| `capacity.weightlessContents` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:39` |
| `containerId` | String | `''` | **UUID** of the containing object (8.2). `src/dataModels/item/ObjectDataModel.ts:41` |
| `containerSortDirection` | String | `'ascending'` | `src/dataModels/item/ObjectDataModel.ts:42` |
| `containerSortMethod` | String | `'none'` | `src/dataModels/item/ObjectDataModel.ts:43` |
| `craftingComponents` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:44` |
| `currency` | MappingField of Number | keys `cp, sp, ep, gp, pp, cr` = 0 | coins inside a container. `src/dataModels/item/ObjectDataModel.ts:45-48`; initial keys from `CONFIG.A5E.currencyDenominations` (`src/config.ts:479-486`) |
| `damagedState` | Integer 0–2 | `0` | `DAMAGED_STATES` INTACT/DAMAGED/BROKEN (`src/config.ts:83-87`). `src/dataModels/item/ObjectDataModel.ts:49-56` |
| `defensiveProperties` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:57` |
| `endemicLifeProperties.{biomes[], creatureType, properties[], regions[], size, type}` | | `[]`/`''` | `src/dataModels/item/ObjectDataModel.ts:58-74` |
| `energyProperties` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:75` |
| `equippedState` | Integer 0–2 | `0` | `EQUIPPED_STATES` NOT_CARRIED/CARRIED/EQUIPPED (`src/config.ts:116-120`). `src/dataModels/item/ObjectDataModel.ts:76-83` |
| `flaws` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:84-87` |
| `contentsOnly` | Boolean | `false` | container unpacks onto actor and deletes itself on drop (4.4). `src/dataModels/item/ObjectDataModel.ts:88` |
| `items` | TypedObjectField of `{_id, quantity (1), quantityOverride (0, @deprecated), uuid}` | `{}` | container's contents list (8.2). `src/dataModels/item/ObjectDataModel.ts:89-97` |
| `implant` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:98` |
| `materialProperties` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:99-102` |
| `modPorts` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:103` |
| `mounted` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:104-107` |
| `objectType` | String | `''` | `CONFIG.A5E.objectTypes`: armor, ammunition, clothing, consumable, container, endemicLife, helm, jewelry, miscellaneous, shield, tool, weapon (`src/config.ts:1019-1032`). `src/dataModels/item/ObjectDataModel.ts:108` |
| `plotItem` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:109` |
| `price.value` | Number | `0` | `src/dataModels/item/ObjectDataModel.ts:113` |
| `price.denomination` | String | `'gp'` | `src/dataModels/item/ObjectDataModel.ts:114` |
| `price.special` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:115` (a commented-out `migrateData` once converted string prices, `src/dataModels/item/ObjectDataModel.ts:197-222`) |
| `proficient` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:119` |
| `quantity` | Integer ≥0 | `1` | `src/dataModels/item/ObjectDataModel.ts:120-126` |
| `rarity` | String | `'mundane'` | `CONFIG.A5E.itemRarity` (`src/config.ts:768-776`). `src/dataModels/item/ObjectDataModel.ts:127` |
| `repairabilityDC` | Number ≥0 | `0` | `src/dataModels/item/ObjectDataModel.ts:128-133` |
| `repairTools` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:134-137` |
| `requiresAttunement` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:138` |
| `shieldCategory` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:139` |
| `shieldProperties` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:140-143` |
| `siege.size` / `.ac` / `.hp` | String `'lg'` / Integer / Integer | | `src/dataModels/item/ObjectDataModel.ts:144-148` |
| `supply` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:149` |
| `techLevel` | String | `'archaic'` | `CONFIG.A5E.itemTechLevels` archaic/standard/advanced (`src/config.ts:778-782`). `src/dataModels/item/ObjectDataModel.ts:150` |
| `unidentified` | Boolean | `false` | `src/dataModels/item/ObjectDataModel.ts:151` |
| `unidentifiedDescription` | HTMLField | `''` | `src/dataModels/item/ObjectDataModel.ts:152` |
| `unidentifiedName` | String | `''` | `src/dataModels/item/ObjectDataModel.ts:153` |
| `versatile` | String | `''` | `CONFIG.A5E.versatileOptions`. `src/dataModels/item/ObjectDataModel.ts:154` |
| `weaponAugments`, `weaponProperties` | String[] | `[]` | `src/dataModels/item/ObjectDataModel.ts:155-162` |
| `weight` | Number ≥0 | `0` | per unit; inventory weight multiplies by `quantity` (`src/utils/calculateInventoryWeight.ts:24-27`). `src/dataModels/item/ObjectDataModel.ts:163-168` |

### 5.8 `interaction` and `hacking`

| Type | Fields beyond base + `actions` + `uses` | Cite |
|---|---|---|
| `interaction` | `interactionType` String `''` (`CONFIG.A5E.interactionTypes`: basicAction, downtime, journey, other, `src/config.ts:757-762`); `journeyProperties.{criticalFailure, failure, success, criticalSuccess}` String `''` | `src/dataModels/item/InteractionDataModel.ts:7-15` |
| `hacking` | `diceCost` Integer ≥0, default `0` | `src/dataModels/item/HackingDataModel.ts:7-15` |

---

## 6. Actions: the shared activation structure

The six action types store `system.actions`, a map of random 16-character id → action. An *action* is one way to use the item, e.g. a weapon's "Attack" and "Throw". Each action holds four more id-keyed maps (`rolls`, `prompts`, `consumers`, `ranges`), and each roll, prompt or consumer picks its sub-schema by its `type` key.

```
system.actions.<actionId>
  ├─ activation / duration / target / area / uses / effects / macro …
  ├─ rolls.<rollId>         { type: 'attack' | 'damage' | … , … }
  ├─ prompts.<promptId>     { type: 'savingThrow' | … , … }
  ├─ consumers.<consumerId> { type: 'resource' | 'spell' | … , … }
  └─ ranges.<rangeId>       { range, unit, value }
```

`ActionField` is a `TypedObjectField` of `EmbeddedDataField(A5EActionData)`. Keys must pass `isValidId` (`src/dataModels/item/actions/ActionDataModel.ts:347-362`). Its `initialize` calls each action's `init()`, which runs `prepareBaseData()` (`src/dataModels/item/actions/ActionDataModel.ts:214-216`, `src/dataModels/item/actions/ActionDataModel.ts:364-374`). That happens while the system data is initialized, so it runs **before** the item's own `prepareBaseData` (4.1).

### 6.1 Action fields — `src/dataModels/item/actions/ActionDataModel.ts:12-198`

| Field | Type | Default | Notes |
|---|---|---|---|
| `id` | String | `''` | **Persisted**, unlike roll/prompt/consumer `id`. Stored data usually has `''`; `ActionsManager` sets it to the map key in memory (`src/managers/ActionsManager.ts:17-20`). Use the map key. `src/dataModels/item/actions/ActionDataModel.ts:13` |
| `name` | String | `'New Action'` | `src/dataModels/item/actions/ActionDataModel.ts:14-18` |
| `default` | Boolean | `false` | Marks the default action (4.1). `src/dataModels/item/actions/ActionDataModel.ts:19-23` |
| `description` | String (plain, not HTMLField) | `''` | `src/dataModels/item/actions/ActionDataModel.ts:24-28` |
| `descriptionOutputs` | String[], each `choices` `action`/`item` | `['item','action']` | Which descriptions the chat card shows. `src/dataModels/item/actions/ActionDataModel.ts:29-36` |
| `img` | String | `''` | `prepareBaseData` fills a blank one from the item image (`src/dataModels/item/actions/ActionDataModel.ts:299`), so the prepared value differs from storage. `src/dataModels/item/actions/ActionDataModel.ts:37` |
| `activation.cost` | Number | `1` | `src/dataModels/item/actions/ActionDataModel.ts:39-43` |
| `activation.type` | String, nullable | `''` | `CONFIG.A5E.abilityActivationTypes`: action, bonusAction, day, hour, lairAction, legendaryAction, minute, none, objectInteraction, reaction, special (`src/config.ts:178-190`; sheet `src/view/sheets/pages/action/ActionActivationPage.svelte:110`). `src/dataModels/item/actions/ActionDataModel.ts:44-48` |
| `activation.reactionTrigger` | String | `''` | `src/dataModels/item/actions/ActionDataModel.ts:49-53` |
| `area.quantity` | Number | `1` | `src/dataModels/item/actions/ActionDataModel.ts:63` |
| `area.shape` | String, **`choices`** | `'none'` | `none` + `CONFIG.A5E.areaTypes` keys: circle, cone, cube, cylinder, emanation, line, sphere, square, wall (`src/config.ts:278-288`). `src/dataModels/item/actions/ActionDataModel.ts:64-74` |
| `area.length` / `height` / `radius` / `width` | Number | `0` | Which ones a shape uses: `TemplatePreparationManager.getShapeProperties` (`src/managers/TemplatePreparationManager.js:386-406`). `src/dataModels/item/actions/ActionDataModel.ts:75-78` |
| `area.isAura` | Boolean | `false` | `src/dataModels/item/actions/ActionDataModel.ts:79` |
| `area.behaviors` | TypedObjectField of region-behavior configs | `{}` | Types come from `CONFIG.RegionBehavior.dataModels` plus `name`/`type` (`src/utils/getBehaviorModels.ts:1-35`). `src/dataModels/item/actions/ActionDataModel.ts:80` |
| `area.scaling` | **ObjectField (untyped)** | `{}` | Marked `// TODO: Update this` (`src/dataModels/item/actions/ActionDataModel.ts:82-83`); shape in 6.6. |
| `duration.unit` | String | `''` | `CONFIG.A5E.timePeriods`: instantaneous, round, turn, second, minute, hour, day, week, month, year, permanent, special (`src/config.ts:1740-1753`). `src/dataModels/item/actions/ActionDataModel.ts:87-91` |
| `duration.value` | String | `'0'` | A formula string. `src/dataModels/item/actions/ActionDataModel.ts:92-96` |
| `duration.concentration` | Boolean | `false` | Read by the `requiresConcentration` getter (`src/dataModels/item/actions/ActionDataModel.ts:247-249`). `src/dataModels/item/actions/ActionDataModel.ts:97` |
| `effects` | Set&lt;String&gt; | `[]` | Ids of ActiveEffects on the **same item**; `prepareDerivedData` resolves them into the in-memory `_effects` Map (`src/dataModels/item/actions/ActionDataModel.ts:332-338`, field `src/dataModels/item/actions/ActionDataModel.ts:219`). `selectedEffects` = those whose `system.default` is not false (`src/dataModels/item/actions/ActionDataModel.ts:240-245`). `src/dataModels/item/actions/ActionDataModel.ts:100-103` |
| `macro` | JavaScriptField (async) | `''` | `src/dataModels/item/actions/ActionDataModel.ts:105-110` |
| `consumers` | TypedObjectField of `ACTION_CONSUMER_DATA_TYPES` | `{}` | 6.4. `src/dataModels/item/actions/ActionDataModel.ts:112` |
| `prompts` | TypedObjectField of `ACTION_PROMPT_DATA_TYPES` | `{}` | 6.3. `src/dataModels/item/actions/ActionDataModel.ts:113` |
| `ranges` | TypedObjectField of `{range, unit, value}` | `{}` | 6.5. `src/dataModels/item/actions/ActionDataModel.ts:114-121` |
| `rolls` | TypedObjectField of `ACTION_ROLL_DATA_TYPES` | `{}` | 6.2. `src/dataModels/item/actions/ActionDataModel.ts:123` |
| `target.heard` / `target.seen` | Boolean | `false` | "that you can hear/see". `src/dataModels/item/actions/ActionDataModel.ts:126-130`, `src/dataModels/item/actions/ActionDataModel.ts:142-146` |
| `target.otherText` | String | `''` | `src/dataModels/item/actions/ActionDataModel.ts:131-135` |
| `target.quantity` | Number | `1` | `src/dataModels/item/actions/ActionDataModel.ts:136-140` |
| `target.scaling` | `scalingFieldBase()` | | 6.6. `src/dataModels/item/actions/ActionDataModel.ts:141` |
| `target.type` | String | `''` | `CONFIG.A5E.targetTypes`: self, creature, object, creatureObject, other (`src/config.ts:1694-1700`). `src/dataModels/item/actions/ActionDataModel.ts:147-151` |
| `uses.value` | Number | `0` | Action-level uses. No `min`/`integer`, unlike item `uses.value`. `src/dataModels/item/actions/ActionDataModel.ts:155-159` |
| `uses.max` / `uses.per` | String | `''` | Same meaning as item uses (3.1). `src/dataModels/item/actions/ActionDataModel.ts:160-169` |
| `uses.recharge.formula` | String, required, no `initial` | — | `src/dataModels/item/actions/ActionDataModel.ts:171` |
| `uses.recharge.threshold` | Number | `0` | `src/dataModels/item/actions/ActionDataModel.ts:172-176` |
| `uses.recharge.type` | String, **`choices`** `formula`/`recoverAll`/`loseAll` | `'recoverAll'` | Inline list, same keys as `usesRecoveryTypeOptions`. `src/dataModels/item/actions/ActionDataModel.ts:177-181` |
| `uses.countdown.size` / `.threshold` | Integer | `6` / `6` | `src/dataModels/item/actions/ActionDataModel.ts:183-196` |

Helper methods (in memory, used at activation, see [07](07-roll-time-math.md)):

- `getDefaultIds('rolls'|'prompts'|'consumers')` returns the ids with `default: true`, but **skips rolls and prompts whose `formulaInvalid` is true** (`src/dataModels/item/actions/ActionDataModel.ts:252-264`).
- `invalidRolls` / `invalidPrompts` list the ids flagged invalid (`src/dataModels/item/actions/ActionDataModel.ts:226-238`).
- `getConsumersByType()` returns only the **first** consumer of each type, except `resource`, which returns all of them (`src/dataModels/item/actions/ActionDataModel.ts:266-280`).
- `getRollsByType()` / `getPromptsByType()` group by `type` (`src/dataModels/item/actions/ActionDataModel.ts:282-290`).

### 6.2 Rolls — `src/dataModels/item/actions/ActionRollsDataModel.ts`

Common to every roll (`src/dataModels/item/actions/ActionRollsDataModel.ts:14-19`): `default` Boolean `true`, `label` String `''`, plus two **non-persisted** fields: `defaultLabel` (a localized label, set in `prepareBaseData` when `label` is blank) and `id` (the map key, set by the action, `src/dataModels/item/actions/ActionDataModel.ts:315-320`). Each roll class also has a plain class property `formulaInvalid` (not a schema field) that its `prepareBaseData` sets.

| `type` | Fields (default) | `formulaInvalid` becomes true when… | Cite |
|---|---|---|---|
| `abilityCheck` | `ability` (`'str'`), `bonus` (`''`) | `bonus` is **empty** or fails `Roll.validate` | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:21-31`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:196-210` |
| `attack` | `ability` (`'default'`: resolved by `getAttackAbility`, see 07), `attackType` (**`choices`** meleeWeaponAttack / rangedWeaponAttack / meleeSpellAttack / rangedSpellAttack, default `'meleeWeaponAttack'`; labels `CONFIG.A5E.attackTypes`, `src/config.ts:376-381`), `bonus` (`''`), `critThreshold` (`20`), `proficient` (`true`) | `bonus` is **empty** or fails validation | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:33-51`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:224-228` |
| `damage` | `canCrit` (`true`), `critBonus` (`''`), `damageType` (`''`; `CONFIG.A5E.damageTypes`, `src/config.ts:554`), `die.{number, denom}` (Number, no default, so absent until set), `die.modifiers` (Set&lt;String&gt;; `CONFIG.A5E.dieModifiers`, `src/config.ts:586`), `formula` (`''`), `scaling` (`scalingFieldRoll`) | no usable die **and** `formula` empty/invalid; or a non-empty `formula` is invalid; or a non-empty `critBonus` is invalid | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:53-71`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:269-285` |
| `generic` | `formula`, `scaling`, `die` (as damage) | same as damage, no `critBonus` | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:73-88`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:316-328` |
| `healing` | `die`, `formula`, `healingType` (`'healing'`; `CONFIG.A5E.healingTypes` healing / temporaryHealing, `src/config.ts:747-750`), `scaling` | same as generic | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:90-106`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:359-373` |
| `savingThrow` | `ability` (`'str'`), `bonus` (`''`) | a **non-empty** `bonus` is invalid | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:108-118`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:404-418` |
| `skillCheck` | `ability` (`''`), `skill` (`'acr'`; `CONFIG.A5E.skills`), `bonus` (`''`) | a non-empty `bonus` is invalid | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:120-131`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:432-447` |
| `toolCheck` | `ability` (`''`), `tool` (`'airVehicles'`; `CONFIG.A5E.toolsFlattened`), `bonus` (`''`) | a non-empty `bonus` is invalid | schema `src/dataModels/item/actions/ActionRollsDataModel.ts:133-144`, prep `src/dataModels/item/actions/ActionRollsDataModel.ts:461-475` |

Registry: `ACTION_ROLL_DATA_TYPES` (`src/dataModels/item/actions/ActionRollsDataModel.ts:478-487`).

**Formula assembly (damage/generic/healing `getFormula`)**, `src/dataModels/item/actions/ActionRollsDataModel.ts:287-302` / `src/dataModels/item/actions/ActionRollsDataModel.ts:330-345` / `src/dataModels/item/actions/ActionRollsDataModel.ts:375-390`: `"<number>d<denom><modifiers joined>"` when both die parts are set, then `" + <formula>"` if both exist (or just `formula`). Scaling, crits and bonuses are applied later, at roll time ([07](07-roll-time-math.md)). `AttackRollData.getFormula()` (`src/dataModels/item/actions/ActionRollsDataModel.ts:230-255`) delegates to `getRollFormula` and reads `outgoing.experiseDice`, a misspelling of the expertise-dice key (`src/dataModels/item/actions/ActionRollsDataModel.ts:248`).

Things to watch:

- The prepare methods use `??=` to fill defaults (`this.ability ??= 'dex'`, `src/dataModels/item/actions/ActionRollsDataModel.ts:434`). That only fills `null`/`undefined`, so a stored `''` stays `''`.
- An `abilityCheck` roll with an empty `bonus` is flagged invalid, and `RollPreparationManager` returns `null` for invalid ability-check, generic, saving-throw, skill and tool rolls (`src/managers/RollPreparationManager.ts:101`, `src/managers/RollPreparationManager.ts:313`, `src/managers/RollPreparationManager.ts:357`, `src/managers/RollPreparationManager.ts:388`, `src/managers/RollPreparationManager.ts:423`).
- Attack rolls with an empty `bonus` are flagged too. But the attack is configured through `RollStateManager#prepareAttackRollConfig`, which does not read the flag (`src/managers/RollStateManager.ts:155-185`). Whether this matters in play is for [07](07-roll-time-math.md).

### 6.3 Prompts — `src/dataModels/item/actions/ActionPromptsDataModel.ts`

A *prompt* asks the **targets** to roll; a roll is made by the user. Common fields are the same as rolls (`src/dataModels/item/actions/ActionPromptsDataModel.ts:9-14`).

| `type` | Fields (default) | `formulaInvalid` when… | Cite |
|---|---|---|---|
| `abilityCheck` | `ability` (`'str'`) | never | `src/dataModels/item/actions/ActionPromptsDataModel.ts:16-25`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:118-128` |
| `savingThrow` | `ability` (`'str'`), `dc` (Number, **`persisted: false`**, `0`), `saveDC.bonus` (`''`), `saveDC.type` (`'spellcasting'`; `CONFIG.A5E.saveDCOptions`: spellcasting, maneuver, str, dex, con, int, wis, cha, custom, `src/config.ts:1165-1170`), `onSave` (`''`, text describing the effect of a successful save) | a non-empty `saveDC.bonus` is invalid | `src/dataModels/item/actions/ActionPromptsDataModel.ts:27-42`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:196-210` |
| `generic` | `formula` (`''`) | `formula` empty or invalid | `src/dataModels/item/actions/ActionPromptsDataModel.ts:44-53`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:144-153` |
| `skillCheck` | `ability` (`''`), `skill` (`'acr'`) | never | `src/dataModels/item/actions/ActionPromptsDataModel.ts:55-65`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:169-180` |
| `effect` (`@deprecated`) | `effectId` (`''`) | **always** (`formulaInvalid = true`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:225`), so it is never a default | `src/dataModels/item/actions/ActionPromptsDataModel.ts:67-76`, `src/dataModels/item/actions/ActionPromptsDataModel.ts:215-230` |

Registry: `ACTION_PROMPT_DATA_TYPES` (`src/dataModels/item/actions/ActionPromptsDataModel.ts:232-239`).

**The save DC is not prepared data.** Every `prepareDerivedData` here is empty, so a prepared prompt has `dc: 0`. The number is computed only at activation: `p.dc = computeSaveDC(actor, item, prompt.saveDC)` (`src/managers/RollStateManager.ts:268-273`). `computeSaveDC` (`src/utils/computeSaveDC.ts:4-26`) builds a term list and evaluates it with `getDeterministicBonus` against `actor.getRollData(item)`:

| `saveDC.type` | Base term |
|---|---|
| `spellcasting` | `getSpellBookDC(actor, item)` |
| `maneuver` | `actor.system.attributes.maneuverDC` |
| an ability key | `8`, `actor.system.attributes.prof`, `actor.system.abilities[<key>].check.mod` |
| `custom` (or anything else) | none |

`saveDC.bonus` is appended when non-empty. `computeSaveDC` is a bundled module function, not exposed globally: `game.a5e.utils` holds only `getDeterministicBonus` (`src/hooks/init.ts:176-180`). A macro that wants the DC must reproduce these terms and evaluate them with `game.a5e.utils.getDeterministicBonus(terms, actor.getRollData(item))`; see [13](13-public-api.md).

### 6.4 Consumers — `src/dataModels/item/actions/ActionConsumersDataModel.ts`

A *consumer* is what activating the action spends. Common: `default` (`true`), `label` (`''`), `id` (non-persisted) (`src/dataModels/item/actions/ActionConsumersDataModel.ts:10-14`). Consumers have no `defaultLabel` and no `formulaInvalid`.

| `type` | Fields (default) | What it points at | Cite |
|---|---|---|---|
| `actionUses` | `quantity` (`1`) | the parent action's `uses` | schema `src/dataModels/item/actions/ActionConsumersDataModel.ts:16-20`; activation `src/dataModels/item/actions/ActionConsumersDataModel.ts:132-144` |
| `itemUses` | `quantity` (`1`) | the item's `system.uses` | `src/dataModels/item/actions/ActionConsumersDataModel.ts:16-20`; `src/dataModels/item/actions/ActionConsumersDataModel.ts:189-200` |
| `ammunition` | `itemId` (`''`), `quantity` (`0`), `deleteOnZero` (`false`) | another object on the actor, by `_id` | `src/dataModels/item/actions/ActionConsumersDataModel.ts:22-28`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:147-155` |
| `quantity` | `itemId`, `quantity` (`0`), `deleteOnZero` | an object's `system.quantity`; on create, `itemId` is set to the item's own `_id` (`src/documents/item/item.svelte.ts:1932-1940`) | `src/dataModels/item/actions/ActionConsumersDataModel.ts:22-28`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:203-211` |
| `quality` | `itemId`, `qualityModifier` (Number, **`choices`** `{0: Repair, 1: Damage, 2: Break}`, default `1`) | an object's `damagedState`; `itemId` also self-set on create | `src/dataModels/item/actions/ActionConsumersDataModel.ts:30-45`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:213-219` |
| `hitDice` | `quantity` (`0`) | the actor's hit dice pools; activation preselects the first available die size | `src/dataModels/item/actions/ActionConsumersDataModel.ts:47-56`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:166-177` |
| `resource` | `resource` (`''`), `resourceSlug` (`''`), `quantity` (`0`) | an actor attribute chosen by `resource` (next table) | `src/dataModels/item/actions/ActionConsumersDataModel.ts:58-69`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:228-284` |
| `spell` | `mode` (**`choices`** variable / chargesOnly / inventionsOnly / slotsOnly / pointsOnly, default `'variable'`), `charges` (`0`), `points` (`0`), `spellLevel` (`0`) | spell slots / spell points / artifact charges | `src/dataModels/item/actions/ActionConsumersDataModel.ts:71-83`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:298-355` |

`actionUses`/`itemUses`/`ammunition`/`quantity` declare `type` with `initial: ''` but `blank: false` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:18`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:26`), so the stored `type` must always be set explicitly. Registry: `ACTION_CONSUMER_DATA_TYPES` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:358-367`). The UI list `CONFIG.A5E.ACTION_CONSUMER_TYPES` leaves out `quality` (`src/config/registerActionsConfig.ts:19-27`).

**There is no `exertion` consumer type.** Spending exertion is a `resource` consumer with `resource: 'exertion'`.

`resource` keys come from `CONFIG.A5E.resourceConsumerConfig` (`src/config/registerActionsConfig.ts:47-66`). `path` is relative to `actor.system`:

| `resource` | `path` | Notes |
|---|---|---|
| `namedResource` | `resources` | Uses `resourceSlug` as the key into the actor's `system.resources` map (`src/dataModels/item/actions/ActionConsumersDataModel.ts:245-246`); dice-type resources read `size`/`denom` instead of `value` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:253-266`). Resource shapes: [04](04-resources.md) |
| `exertion` | `attributes.exertion.current` | |
| `favorPoints` | `attributes.favorPoints.current` | |
| `hp` | `attributes.hp.value` | |
| `momentum` | `momentum` | vehicles; `max` fixed at 1 (`src/dataModels/item/actions/ActionConsumersDataModel.ts:239-241`) |
| `supply` | `supply` | |
| `fatigue`, `strife` | `attributes.fatigue`, `attributes.strife` | `@deprecated` |

For non-named resources the code strips the last path segment and reads `.value ?? .current` and `.max` from the parent object (`src/dataModels/item/actions/ActionConsumersDataModel.ts:248`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:267-270`). An unknown `resource` key gives `current = max = null` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:229`, `src/dataModels/item/actions/ActionConsumersDataModel.ts:242`).

### 6.5 Ranges

`ranges.<id>` = `{ range: AnyField (initial 0), unit: String nullable, value: Number (0) }` (`src/dataModels/item/actions/ActionDataModel.ts:114-121`).

- `range` is one of three things:
  - a `CONFIG.A5E.rangeDescriptors` key: self, touch, fiveFeet, short, medium, long (`src/config.ts:1072-1080`; `other` is a UI-only choice, `src/utils/isStandardRange.ts:5-10`). short/medium/long/fiveFeet map to feet in `CONFIG.A5E.rangeValues` (30/60/120/5, `src/config.ts:1082-1089`).
  - a number. The sheet stores an integer when a unit is chosen (`src/view/sheets/components/action/TargetRangeIncrement.svelte:58`).
  - free text.
- `unit`: a `CONFIG.A5E.distanceUnits` key (feet, miles, meters, kilometers, `src/config.ts:996-1001`) or null/empty.
- `value`: no code outside the sheets reads it (`grep ranges` finds only `src/managers/ActionsManager.ts:70` and `src/utils/summaries/getRangeLabels.ts`).
- A new range is created as `{ range: '' }` (`src/view/sheets/pages/action/ActionTargetingPage.svelte:17-27`).
- Display rules: `src/utils/summaries/getRangeLabels.ts:3-23`.

### 6.6 Scaling fields — `src/dataModels/fields/ScalingField.ts`

Scaling makes a roll, target count or area grow with the cast level or uses spent.

| Helper | Fields | Used by |
|---|---|---|
| common | `formula` (AnyField, `@deprecated`), `mode` (String, nullable, `null`), `step` (Number, optional, nullable) — `src/dataModels/fields/ScalingField.ts:3-8` | all of the below |
| `scalingFieldBase()` | `config.value` (`''`) — `src/dataModels/fields/ScalingField.ts:10-15` | `action.target.scaling` |
| `scalingFieldRoll()` | `config.value` (`''`), `config.number` (`0`), `config.denom` (`0`), `config.cap` (`5`) — `src/dataModels/fields/ScalingField.ts:31-39` | `damage`, `generic`, `healing` rolls |
| `scalingFieldArea()` | `config.{height,width,length}` (`'1'`), `config.quantity` (`''`) — `src/dataModels/fields/ScalingField.ts:19-27` | **nothing**: `area.scaling` is an untyped ObjectField instead |

- `mode` keys: `CONFIG.A5E.scalingModes` (cantrip, spellLevel, spellPoints, artifactCharges, actionUses, itemUses, resourceUses; `src/config.ts:522-530`). The roll scaling dialog offers that list (`src/view/dialogs/action/RollScalingDialog.svelte:21-26`), and the target scaling page reuses that dialog (`src/view/sheets/pages/action/ActionTargetingPage.svelte:41`). The area dialog offers `targetScalingModes`, which omits resourceUses (`src/config.ts:541-548`; `src/view/dialogs/action/TemplateScalingDialog.svelte:14-19`).
- `config.cap` is an **index** into `CONFIG.A5E.DICE_SIDES_MAP` (`{0:0, 1:4, 2:6, 3:8, 4:10, 5:12, 6:20, 7:100}`, `src/config.ts:102-111`), so the default 5 means "die size grows to at most d12" (`src/view/dialogs/action/RollScalingDialog.svelte:133-150`).
- `area.scaling` as written by the area dialog is `{ mode, step, formula: { <property>: <formula> } }`, where the properties are `quantity` plus the shape's dimensions (`src/view/dialogs/action/TemplateScalingDialog.svelte:28-31`, `src/view/dialogs/action/TemplateScalingDialog.svelte:60`, `src/view/dialogs/action/TemplateScalingDialog.svelte:98`). It still uses the deprecated `formula` key. `TemplatePreparationManager` reads exactly that (`src/managers/TemplatePreparationManager.js:286-301`, `src/managers/TemplatePreparationManager.js:363-375`).
- How each mode is applied: [07](07-roll-time-math.md).

---

## 7. Other field helpers (`src/dataModels/fields/`)

| Helper | What it is | Item use | Cite |
|---|---|---|---|
| `src/dataModels/fields/ScalingField.ts` | schema fragments, not field classes | 6.6 | `src/dataModels/fields/ScalingField.ts:3-41` |
| `MappingField` | `TypedObjectField` with `initialKeys`: a fresh value gets every initial key (`getInitialValue`), and `initialize` fills a missing key with the element's initial value | `object.currency` (`src/dataModels/item/ObjectDataModel.ts:45-48`); actor `abilities`, `skills`, `resources` ([02](02-character-actor-schema.md)) | `src/dataModels/fields/MappingField.ts:84-120` |
| `GrantsField` | `TypedObjectField` of grant types keyed by id; dispatches on `type` or `grantType`; forces `options.clean = true` on initialize | `grants` on class, archetype, background, culture, heritage, feature | `src/dataModels/item/Grants/GrantsField.ts:11-118`; contents in [05](05-grants-and-bonuses.md) |
| `ActionField` | section 6 | `actions` | `src/dataModels/item/actions/ActionDataModel.ts:347-375` |
| `RecordField`, `ExpertiseDieField`, `RollModeField`, `ResourcesField` | actor-side only | none | imported by `src/dataModels/actor/common.ts:1-4` and `src/dataModels/common.ts:1-2`; see [02](02-character-actor-schema.md), [04](04-resources.md) |
| `SubFeatureField`, `SubObjectField` | legacy TypeDataModels | **not imported anywhere** (dead code; `SubFeatureField` even calls `fields.BooleanField(...)` without `new`) | `src/dataModels/fields/SubFeatureField.ts:1-12`, `src/dataModels/fields/SubObjectField.ts:1-19` |

---

## 8. Embedded (on an actor) vs compendium / sidebar items

The schema is identical everywhere. The differences come from lifecycle hooks and from getters that need `this.actor`.

### 8.1 General differences

- **Actor-dependent getters** (4.3) return empty values off-actor: `class`, `archetype` → `null`; `isStartingClass` → `false`; archetype `classLevels` → `0`; `maxHP` caps at level 20 instead of the character level (`src/documents/item/item.svelte.ts:664`).
- **Creating on an actor changes data** (4.4). A class is reset to level 1 with fresh `hp.levels`; a spell needs a `spellBook`; grants are applied with `keepId`; quantity/quality consumers point `itemId` at the new item.
- **Link back to the compendium:** `_stats.compendiumSource` (Foundry core field; getter `sourceId`, `src/documents/item/item.svelte.ts:158-160`). `revitalize()` re-copies `system` from that source but keeps these "play-state" fields (`src/documents/item/item.svelte.ts:1212-1297`):

| Kept | Type |
|---|---|
| `favorite`; `uses.value` (when `uses.max` set); `grants` | any |
| `spellcasting.ability.base` | archetype |
| `classLevels`, `hp`, `spellcasting.ability.base` | class |
| `containerId`, `items`, `damagedState`, `equippedState`, `unidentified`, `proficient`, `quantity` | object |
| `spellBook` | spell |
| per action: `uses.value` (when the compendium action has a non-zero `uses.value`) | action items |

  So these are the per-character fields. Note that spell `prepared` and object `attuned` are **not** kept: revitalize resets them to the compendium value.

### 8.2 Containers: two links that can disagree

An object can be inside a container. The schema has a link in each direction:

1. **Child → container:** the child's `system.containerId` holds the container's **UUID** (for an embedded item, `Actor.<actorId>.Item.<itemId>`), not a bare id. Every writer stores a UUID: `src/managers/ContainerManager.ts:343`, `src/managers/ContainerManager.ts:433`, `src/managers/ContainerManager.ts:484`; `src/documents/sheets/ActorSheet.svelte.ts:203`. The readers that compare it to `item.uuid`:
   - inventory weight: `src/utils/calculateInventoryWeight.ts:12-13`
   - the sheet's nested list: `src/view/sheets/components/ItemList.svelte:155`
   - top-level filtering: `src/view/sheets/pages/ActorInventoryPage.svelte:84`

   The `ItemA5E.container` getter instead does `actor.items.get(containerId)` (`src/documents/item/item.svelte.ts:290-299`). A collection keyed by id should not find a UUID (Foundry core behavior, not in this source), so treat that getter as unreliable.
2. **Container → children:** the container's `system.items` map `{ <key>: {_id, quantity, quantityOverride, uuid} }`. `ContainerManager` builds `items`, `allItems` (recursive), `count`, `bulkyCount`, `weight` and `capacity()` **only from this map** (`src/managers/ContainerManager.ts:54-212`).

Where the map points:

- **Compendium/sidebar container:** the map holds UUIDs of compendium or world items.
- **Dropped on an actor:** `createContainerOnActor` creates copies of the contents, sets each copy's `containerId` to the new container's UUID, then rebuilds the map with the copies' actor UUIDs (`src/managers/ContainerManager.ts:324-360`).
- **`contentsOnly` container dropped on an actor:** the contents are unpacked, the container's coins are added to the actor's currency, and the container deletes itself (`src/managers/ContainerManager.ts:363-405`).
- **Pack containers:** they return no `items` (`src/managers/ContainerManager.ts:58-59`) and skip the constructor's cleanup (`src/managers/ContainerManager.ts:22`, `src/managers/ContainerManager.ts:35`, `src/managers/ContainerManager.ts:43`).

**Weight consequence:** `calculateInventoryWeight` skips any item whose `containerId` resolves (`src/utils/calculateInventoryWeight.ts:12-22`). It counts the container through its `weight` getter, which adds the contents found in the container's map (`src/managers/ContainerManager.ts:150-184`; `capacity.weightlessContents` short-circuits to the container's own weight, `src/managers/ContainerManager.ts:151-152`). So a child linked only by `containerId`, and missing from the parent's map, adds **no weight at all**. The samples hit this case (section 10). Encumbrance math is [06](06-derived-calculations.md).

---

## 9. The enriched export's `derived.items[]`

The current export macro writes one entry per embedded item with exactly these keys: `_id`, `name`, `type`, `uuid`, `slug`, `hitDice`, `maxHP`, `system` (checked on all 868 sample items).

| Key | Mirrors | Notes |
|---|---|---|
| `_id`, `name`, `type` | the stored document fields | identical to `source.items[]` in every sample |
| `uuid` | the document's UUID (Foundry core) | `Actor.<id>.Item.<id>` form in every sample |
| `slug` | getter `ItemA5E.slug` (`src/documents/item/item.svelte.ts:163-165`) | `system.slug` is `''` on every sample item, so this is always the slugified name |
| `hitDice` | getter `ItemA5E.hitDice` (`src/documents/item/item.svelte.ts:247-261`) | `{current, total, size}`; `{0,0,0}` for non-class items |
| `maxHP` | getter `ItemA5E.maxHP` → `prepareMaxHitPoints()` (`src/documents/item/item.svelte.ts:274-277`, `src/documents/item/item.svelte.ts:660-670`) | `0` for non-class items |
| `system` | the **prepared** `item.system` | stored fields plus everything prep adds (below) |

Differences between `derived.items[].system` and `source.items[].system` found in the samples:

| Path | Why | Cite |
|---|---|---|
| `ac.formula` (1 feature, 9 objects) | `prepareArmorData` | 4.2 |
| `actions.<id>.id` | map key copied in | `src/managers/ActionsManager.ts:17-20` |
| `actions.<id>.img` | blank image filled from the item | `src/dataModels/item/actions/ActionDataModel.ts:299` |
| `actions.<id>._effects` | in-memory Map of resolved effects; a `Map` turns into `{}` when JSON-serialized (JavaScript behavior) | `src/dataModels/item/actions/ActionDataModel.ts:219`, `src/dataModels/item/actions/ActionDataModel.ts:332-338` |
| `rolls.<id>.{id, defaultLabel, formulaInvalid}`, `prompts.<id>.{id, defaultLabel, formulaInvalid}`, `consumers.<id>.id` | non-persisted fields and class properties | 6.2–6.4 |
| `prompts.<id>.dc` (savingThrow only) | non-persisted, always `0` when prepared | 6.3 |
| `grants.<id>._id`, `grants.<id>.grantedBy`, some `config.resistance.{expertiseDieSources, rollModeCounts}` | grant-model prep | [05](05-grants-and-bonuses.md) |

Prepared item state that the macro does **not** export today: `casting` (class/archetype, 4.1), `tags`, `weight`, container `capacity()`, `actions.default`, and the activation-time save DC. Each would need extra serialization in the macro.

---

## 10. Checked against samples

All five level-9 samples in `exports/2026-11-27-a5e-1.5.3/` (`meta.systemVersion` 1.5.3, matching the reference tag). Counts come from each raw export's `items`.

**Item types per sample** (no `hacking` item anywhere):

| type | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| archetype | 1 | 0 | 1 | 1 | 1 |
| background / class / culture / destiny / heritage | 1 each | 1 each | 1 each | 1 each | 1 each |
| feature | 31 | 34 | 34 | 36 | 40 |
| interaction | 59 | 59 | 59 | 60 | 61 |
| maneuver | 6 | 17 | 20 | 22 | 23 |
| object | 47 | 33 | 31 | 34 | 13 |
| spell | 81 | 27 | 12 | 0 | 0 |
| **items / actions** | 230 / 203 | 175 / 145 | 162 / 137 | 158 / 119 | 143 / 117 |

**Roll types:**

| roll | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| abilityCheck | 14 | 13 | 12 | 18 | 12 |
| attack | 12 | 13 | 7 | 10 | 5 |
| damage | 59 | 31 | 28 | 18 | 19 |
| generic | 2 | 3 | 3 | 2 | 3 |
| healing | 11 | 0 | 6 | 4 | 1 |
| savingThrow | 2 | 4 | 4 | 4 | 4 |
| skillCheck | 53 | 56 | 56 | 56 | 61 |
| toolCheck | 4 | 4 | 4 | 4 | 4 |

**Prompt types:**

| prompt | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| savingThrow | 47 | 20 | 22 | 11 | 20 |
| skillCheck | 2 | 2 | 0 | 0 | 3 |
| generic | 2 | 0 | 2 | 0 | 0 |
| abilityCheck | 1 | 0 | 0 | 0 | 0 |
| effect (deprecated) | 2 | 0 | 0 | 0 | 0 |

**Consumer types** (`quality` appears nowhere):

| consumer | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
|---|---|---|---|---|---|
| spell | 74 | 26 | 11 | 0 | 0 |
| resource | 4 | 16 | 22 | 6 | 9 |
| ↳ namedResource | 4 | 13 | 17 | 1 | 3 |
| ↳ exertion | 0 | 0 | 3 | 5 | 6 |
| ↳ primaryResource (stale) | 0 | 1 | 2 | 0 | 0 |
| ↳ inspiration (stale) | 0 | 2 | 0 | 0 | 0 |
| itemUses | 6 | 5 | 11 | 16 | 7 |
| actionUses | 1 | 3 | 0 | 2 | 4 |
| quantity | 11 | 2 | 2 | 1 | 1 |
| hitDice | 0 | 0 | 1 | 1 | 1 |
| ammunition | 0 | 2 | 0 | 1 | 0 |

**Stored keys with no schema field: none.** I walked every stored `system` key on all 868 items against the schemas in sections 3–6. That covered every action, every roll/prompt/consumer under its own `type` schema, ranges, class/archetype `resources[]` and container `items` entries; untyped `area.scaling` and `grants` were not walked. No stored key lacked a schema field, which fits Foundry cleaning unknown keys on load (Foundry core behavior, not in this source). The only schema keys missing from storage are ones with no `initial`: roll `die.number`/`die.denom` (188 of 190 die/formula rolls store no die), and `scaling.formula` and `scaling.step`.

**Stale values** (valid key, value outside the current tables):

- `resource` consumer values `primaryResource` (3) and `inspiration` (2) are not keys of `resourceConsumerConfig`. `getActivationData` falls back to `current = max = null` for them (6.4).
- `target.type` values `'none'` (7) and `'Area'` (1) are not `CONFIG.A5E.targetTypes` keys.

**Other value checks:**

| Checked | Result |
|---|---|
| `migrationData.version` | `0.027` on all 868 items, equal to `MigrationRunnerBase.LATEST_MIGRATION_VERSION` (`src/migration/runner/base.ts:22`) |
| stored action `id` | `''` on 677 actions, equal to the map key on 44; the prepared value always equals the key |
| feature `class` / `classes` | `class` is empty on all 175 features; 119 store the class in the deprecated `classes` (5.4). **ETL: read `classes`.** |
| spell `spellBook` | always a 16-char id (all 120 spells) |
| spell `prepared` | 0/1/2 = 59/51/10 |
| `ranges` | `range` mostly descriptor keys (176), 12 numeric, 9 free-text (one empty); `value` is 0 in all 197; `unit` is `''` (186) or `'feet'` (11) |
| roll `scaling.config.cap` | 5 (d12) on 189 of 190; `mode` spellLevel 35, cantrip 5, itemUses 2, `''` 146, `null` 2 |
| `area.scaling` | `{}` on 714 actions; `{formula, mode}` on 6; `{mode}` on 1 (the deprecated-`formula` shape of 6.6) |
| `saveDC.type` | spellcasting 51, maneuver 50, custom 16, one each str/dex/con |
| `uses.per` / action `uses.per` | item: '' 800, longRest 13, shortRest 12, week 11, day 3; action: '' 714, longRest 4, turn 3 |
| attack `bonus` | empty on 43 of 47 attack rolls; the prepared copies carry `formulaInvalid: true` (6.2) |
| abilityCheck roll `bonus` | empty on 3 of 69; prepared `formulaInvalid: true`, so these are skipped at roll time (6.2) |
| prepared savingThrow prompt `dc` | `0` on all 120 (6.3) |
| class items vs derived getters | All five: `hitDice.current = classLevels − hp.hitDiceUsed` (the Herald 9 has 1 used → 8/9); `hitDice.size = hp.hitDiceSize` (Druid 8, Sorcerer 6, Herald 10, Ranger 10, Berserker 12); `maxHP` = sum of `hp.levels` (58 / 38 / 58 / 60 / 82); `classLevels` 9. These match the actor-level `derived.hitDice` |
| class `spellcasting.casterType` | Druid and Sorcerer `fullCaster`, Herald `herald`, Ranger and Berserker `none` |
| derived `slug` | equals the slugified `name` on all 868 (`system.slug` always empty) |
| containers | All 56 non-empty `containerId`s are same-actor `Actor.*.Item.*` UUIDs that resolve to a `container` object. Of 19 containers, 7 have children by `containerId`, but only 1 has a non-empty `system.items` map (2 entries, while 10 children point at it). Under 8.2, most contained items in these samples add no inventory weight. |
| `_stats.compendiumSource` | set on 802 of 868 items; missing on 27 features, 30 maneuvers, 9 objects |
| `source` | 130 items store `''` despite the `_preCreate` homebrew default (probably created by paths that skip it; not determinable from source) |

---

## 11. Open questions / not determinable from source

- **Foundry core cleaning.** Whether unknown keys are always stripped on load, and how `TypedSchemaField` handles an unknown `type`, is Foundry core behavior, not in this source. The samples are consistent with stripping.
- **`container` getter with a UUID.** Whether `actor.items.get(<uuid>)` can ever succeed is Foundry core behavior; it is keyed by id, so the getter likely always returns null on actors.
- **Why most sample containers have an empty `system.items` map** while children point at them. The sheet's move path does add map entries (`ContainerManager.updateContainer`, `src/managers/ContainerManager.ts:454-486`). The ContainerManager constructor deletes entries whose UUID fails `fromUuidSync` (`src/managers/ContainerManager.ts:24-28`), which could empty maps after an id/UUID change. Not determinable from source.
- **Is the weight gap in 8.2 real in play?** It is inferred from code plus sample state; [06](06-derived-calculations.md) should confirm against `derived.system` encumbrance values.
- **`_preCreate` migration stamp.** The key `'this.system.migrationData'` (`src/documents/item/item.svelte.ts:1608-1614`) looks like a bug. Yet every sample item has `version: 0.027`, probably set by migrations ([12](12-migrations-and-prior-survey.md)).
- **`CONFIG.A5E.featClasses`** is read by the feature sheet but defined nowhere in `src/config*`.
- **`CONFIG.A5E.itemTypes` lacks `heritage`** (`src/config.ts:788-800`); the effect on labels and filters is not traced here.
- **`primaryResource` / `inspiration` resource consumers.** No current code handles them; whether a migration should have rewritten them is for [12](12-migrations-and-prior-survey.md).
- **Attack `formulaInvalid` with an empty bonus.** Whether this greys out or blocks anything in the activation dialog is for [07](07-roll-time-math.md).
