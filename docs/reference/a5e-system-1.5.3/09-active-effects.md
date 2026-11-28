# 09 — Active Effects

Scope: how A5E stores, filters, orders and applies Active Effect changes on actors, including conditions. Read at A5E tag `1.5.3` (commit `140fbef`).

**Concept: an Active Effect is a declarative patch.** An effect does not run code. It holds a list of *changes* (`key`, `type`, `value`, `phase`, `priority`). Each time the actor's data is prepared, the system walks every active effect and patches the in-memory (prepared) actor. Nothing is written to the database. Salesforce comparison: a formula field evaluated at read time, not a trigger that updates the record. Turn the effect off, prepare again, and the patch is gone.

Related notes: phase order of `prepareData` in [01](01-orientation.md); actor fields in [02](02-character-actor-schema.md); the bonuses that effects can inject in [05](05-grants-and-bonuses.md); derived numbers in [06](06-derived-calculations.md); `getRollData()` (the `@` replacement data) in [08](08-getrolldata.md); `CONFIG.A5E` tables in [10](10-config-tables.md); migrations that rewrote effect keys in [12](12-migrations-and-prior-survey.md).

---

## 1. Which code is live

| File | Status | Evidence |
|---|---|---|
| `src/documents/activeEffect/ae.svelte.ts` (`ActiveEffectA5E`) | **Registered.** This is the ActiveEffect document class. | `src/hooks/init.ts:31`, `src/hooks/init.ts:64` |
| `src/documents/activeEffect/activeEffect.svelte.js` (`ActiveEffectA5e`) | **Dead code.** The registration line is commented out. Nothing imports the file. Ignore its `apply()`, `PHASES` and numeric-mode logic. | `src/hooks/init.ts:63` |
| `src/config/registerConditionsConfigO.ts` | **Dead code.** It is an older condition table with numeric modes, and nothing imports it. | `grep` finds no importer |
| `src/documents/actor/actor.svelte.ts` `applyActiveEffects(phase)` | **Live.** A full override that does not call `super`. | `src/documents/actor/actor.svelte.ts:1846-1915` |
| `src/dataModels/effect/base.ts` (`A5EBaseActiveEffectData`) | **Live.** The effect `system` schema. It is registered as the only effect subtype, `base`. | `src/dataModels/effect/effectDataModels.ts:3-5`, `src/hooks/init.ts:93` |

Foundry v14 note: on this Foundry generation, changes live in `effect.system.changes` and carry a string `type`. There is no top-level `changes` array and no numeric `mode`. The sample effects confirm this: their top-level keys contain no `changes` (see §9).

---

## 2. Stored shape of an effect (`system`)

Schema: `src/dataModels/effect/base.ts:5-44`, plus `migrationData` (`src/dataModels/effect/base.ts:61`).

| Field | Type / initial | Meaning | Cite |
|---|---|---|---|
| `system.applyToSelf` | Boolean, `false` | For an `onUse` effect: copy it onto the user's own actor when the action is used | `src/dataModels/effect/base.ts:6-10`; read at `src/managers/RollStateManager.ts:335-337` |
| `system.changes[]` | Array of `{key, type, value, phase, priority}` | The patches | `src/dataModels/effect/base.ts:11-33` |
| `changes[].key` | String | Target path, e.g. `system.attributes.hp.max`, `flags.a5e.effects.…`, `@token.…` | `src/dataModels/effect/base.ts:13` |
| `changes[].type` | String, initial `'add'` | Change mode (see §4) | `src/dataModels/effect/base.ts:15-19` |
| `changes[].value` | Any, initial `''` | Number, string formula, array, or object (bonus / conditional payloads) | `src/dataModels/effect/base.ts:20-25` |
| `changes[].phase` | String, initial `'initial'` | Stored phase. **For most keys the registry in §3 overrides it.** | `src/dataModels/effect/base.ts:26-30` |
| `changes[].priority` | Number, no initial | Sort key within a phase | `src/dataModels/effect/base.ts:31` |
| `system.effectType` | String, initial `'passive'` | `passive` · `onUse` · `condition` (plus UI-only labels, below) | `src/dataModels/effect/base.ts:34-38` |
| `system.default` | Boolean, `true` | Not read by the effect pipeline (only `base.ts` defines it) | `src/dataModels/effect/base.ts:39-43` |

A private static `#validateType` (`src/dataModels/effect/base.ts:65-74`) accepts `custom.{number}` or dot-separated alphanumeric type names. It is never called in A5E source.

Effect types (`CONFIG.A5E.activeEffectTypes`, `src/config/registerActiveEffectConfig.ts:31-37`): `onUse`, `ongoing`, `inactive`, `passive`, `temporary`. Only three values are actually written to `system.effectType`:

| `effectType` | Set by | Behaviour |
|---|---|---|
| `passive` | Default; `createEffect` for item effects that are not `onUse` (`src/utils/createActiveEffect.ts:37-39`) | An item's passive effect applies to the owning actor (§5). On an `object` item it applies only while the item is equipped. |
| `onUse` | `createEffect(…,{effectType:'onUse', actionId})` (`src/utils/createActiveEffect.ts:27-36`) | **Never applies to the owner directly.** It is copied onto a target or self actor when the action is used (§5.3). |
| `condition` | `toggleStatusEffect` (`src/documents/actor/actor.svelte.ts:3691`, `src/documents/actor/actor.svelte.ts:3711`) and `src/documents/activeEffect/utils/automateMultiLevelConditions.js:38` | A status condition on an actor (§7) |

`inactive` is not a stored type. `createEffect(…,{effectType:'inactive'})` sets `disabled: true` (`src/utils/createActiveEffect.ts:42`).

---

## 3. Valid change keys: the effect-option registry

**Concept: a registry, or metadata table.** A5E does not hard-code which paths an effect may target. At `i18nInit` it builds a table per actor type: `game.a5e.activeEffects.options` (`src/hooks/init.ts:265-268`, built by `src/documents/activeEffect/utils/constructEffectOptions.ts:9-102`). Each entry is an `EffectOption` (`src/documents/activeEffect/EffectOption.ts:8-42`) with `sampleValue`, allowed `modes` (for the UI picker), `options` (choices), `type` (UI component) and **`phase`**. Salesforce comparison: a describe call on the schema plus field-level metadata.

How it is built (`constructEffectOptions.ts`):

1. **Base options.** Every leaf path of `system` in the actor type's schema initial value is flattened (`src/documents/activeEffect/utils/constructEffectOptions.ts:19-23`). The modes are `DEFAULT_STRING_MODES` for strings and `DEFAULT_MODES` otherwise (`src/documents/activeEffect/utils/constructEffectOptions.ts:25-32`). `modifyBaseOptions` then edits the list (`src/documents/activeEffect/utils/constructEffectOptions.ts:34`). Every base option gets phase `'applyAEs'` unless the entry says otherwise (`src/documents/activeEffect/utils/constructEffectOptions.ts:41-46`).
2. **Derived options**, from `modifyDerivedOptions`. Phase `'afterDerived'` (`src/documents/activeEffect/utils/constructEffectOptions.ts:50-61`).
3. **Special options**, from `modifySpecialOptions`. Phase `'afterDerived'` (`src/documents/activeEffect/utils/constructEffectOptions.ts:64-75`).
4. `allOptions = {...baseOptions, ...derivedOptions}` (`src/documents/activeEffect/utils/constructEffectOptions.ts:78-81`). **When a key appears in both, the derived entry and its phase win.**
5. `options.all.allOptions` merges every actor type (`src/documents/activeEffect/utils/constructEffectOptions.ts:92-100`). Vehicles, followers and parties use it (`src/documents/actor/actor.svelte.ts:1854-1859`).

Phase names map to Foundry's phase names (`src/config/registerActiveEffectConfig.ts:24-29`): `applyAEs → 'initial'` and `afterDerived → 'final'`.

### 3.1 Base keys (phase `initial`)

These are all schema leaves of `system.*`, with the exclusions below. Explicit additions and overrides are in `src/documents/activeEffect/utils/modifyBaseOptions.ts`:

| Key(s) | Allowed modes (UI) | Cite |
|---|---|---|
| `system.attributes.inspiration`, `system.attributes.exertion.recoverOnRest`, `system.attributes.movement.traits.hover`, `system.attributes.senses.blindsight.otherwiseBlind`, `system.details.elite`, `system.details.isSwarm` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:6-59` |
| `system.abilities.<a>.save.proficient` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:68-76` |
| `system.abilities.<a>.check.rollMode` / `.check.minRoll` / `.check.maxRoll` / `.save.rollMode` | default modes | `src/documents/activeEffect/utils/modifyBaseOptions.ts:79-82` |
| `system.skills.<s>.proficient` (0/1/2), `system.skills.<s>.ability` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:86-102` |
| `system.skills.<s>.rollMode` / `.minRoll` / `.maxRoll` | default | `src/documents/activeEffect/utils/modifyBaseOptions.ts:105-107` |
| `system.attributes.initiative.ability` (override); `.rollMode`, `.expertiseDice`, `.minRoll`, `.maxRoll` | | `src/documents/activeEffect/utils/modifyBaseOptions.ts:111-123` |
| `system.details.creatureTypes`, `system.traits.alignment`, `system.traits.conditionImmunities`, `system.traits.damageImmunities` / `damageResistances` / `damageVulnerabilities` | tag group | `src/documents/activeEffect/utils/modifyBaseOptions.ts:126-163` |
| `system.traits.size` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:164-169` |
| `system.proficiencies.armor` / `languages` / `tools` / `traditions` / `weapons` | string modes | `src/documents/activeEffect/utils/modifyBaseOptions.ts:172-201` |
| `system.attributes.prof` | default. The comment says proficiency is computed in base data, so an initial-phase change to it holds | `src/documents/activeEffect/utils/modifyBaseOptions.ts:203-204` |
| `system.attributes.spellcasting` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:207-212` |
| `flags.a5e.effects.bonuses.abilities` / `attacks` / `damage` / `healing` / `initiative` / `skills` | **custom only** | `src/documents/activeEffect/utils/modifyBaseOptions.ts:215-225` |
| `flags.a5e.effects.conditionResistances` | custom only | `src/documents/activeEffect/utils/modifyBaseOptions.ts:228-233` |
| `flags.a5e.carryCapacityAbility` | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:235-240` |
| `@token.width`, `@token.height`, `@token.texture.src` / `scaleX` / `scaleY`, `@token.light.*` (alpha, angle, animation.intensity / reverse / speed / type, attenuation, bright, color, coloration, contrast, darkness.min / max, dim, luminosity, negative, saturation, shadows) | override | `src/documents/activeEffect/utils/modifyBaseOptions.ts:369-401` |

**Removed from the registry** (`src/documents/activeEffect/utils/modifyBaseOptions.ts:242-366`). Removal hides a key from the picker and drops its phase override. It does not block a hand-made change to that key, which then runs in its stored phase (§3.4):

- Ability `check.mod`, `check.bonus`, `save.mod`, `save.bonus`; skill `mod`, `bonus`, `bonuses.check`, `bonuses.passive` (`src/documents/activeEffect/utils/modifyBaseOptions.ts:246-256`, `src/documents/activeEffect/utils/modifyBaseOptions.ts:276-284`). These are recomputed in derived prep.
- `system.attributes.initiative.bonus`, `ac.baseFormula`, `ac.value` (re-added as derived), `keyKnowledge`, `projectName`, `projectTime`, `religiousFavors`, `system.classes.startingClass`, `system.resources.classResources`, `system.grants` (`src/documents/activeEffect/utils/modifyBaseOptions.ts:243`, `src/documents/activeEffect/utils/modifyBaseOptions.ts:258-273`).
- Text details (bio, age, notes, xp, level, …), `system.source.*`, resource `hideMax`, `system.bonuses.*` (the raw bonus maps), schema and migration data, every `system.spellBooks.*`, and every `system.spellResources.*.override` (`src/documents/activeEffect/utils/modifyBaseOptions.ts:287-366`).
- `system.attributes.movement.<m>.distance` and `system.attributes.senses.<s>.distance`. Both are re-added as derived (`src/documents/activeEffect/utils/modifyBaseOptions.ts:326-332`).

### 3.2 Derived keys (phase `final`). `src/documents/activeEffect/utils/modifyDerivedOptions.ts`

| Key | Modes | Cite |
|---|---|---|
| `system.attributes.ac.baseFormula` | override | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:5` |
| `system.attributes.ac.changes.bonuses.value` | default | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:6` |
| `system.attributes.ac.value` | override, conditional | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:7` |
| `system.attributes.hp.max` | default | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:8` |
| `system.attributes.maneuverDC`, `system.attributes.spellDC` | default | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:9-10` |
| `system.attributes.movement.<m>.distance` / `.unit` | default / override | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:13-20` |
| `flags.a5e.effects.movement.allDistances` / `.allUnits` | default / override | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:21-27` |
| `system.attributes.senses.<s>.distance` / `.unit` | default / override | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:30-37` |
| `flags.a5e.effects.senses.allDistances` / `.allUnits` | default / override | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:38-44` |
| `flags.a5e.deathSaveThreshold`, `flags.a5e.criticalHitThresholdSpell`, `flags.a5e.criticalHitThresholdWeapon` | default | `src/documents/activeEffect/utils/modifyDerivedOptions.ts:47-49` |

### 3.3 Special keys (phase `final`). `src/documents/activeEffect/utils/modifySpecialOptions.ts`

| Key | Modes | Cite |
|---|---|---|
| `flags.a5e.effects.rollMode.attack.all` | default | `src/documents/activeEffect/utils/modifySpecialOptions.ts:11` |
| `flags.a5e.effects.grants.rollMode.attack.all` | override | `src/documents/activeEffect/utils/modifySpecialOptions.ts:12-17` |
| `system.rolls.<attackType>.incoming.rollMode`, `.outgoing.rollMode` / `.expertiseDice` / `.minRoll` / `.maxRoll` | default | `src/documents/activeEffect/utils/modifySpecialOptions.ts:19-37` (**path mismatch, see §8**) |
| `flags.a5e.effects.rollMode.abilityCheck.all` / `abilitySave.all` / `skillCheck.all` / `concentration` | override | `src/documents/activeEffect/utils/modifySpecialOptions.ts:39-62` |
| `system.rolls.death.rollMode` / `expertiseDice` / `minRoll` / `maxRoll` | default | `src/documents/activeEffect/utils/modifySpecialOptions.ts:63-66` |
| `flags.a5e.effects.expertiseDice.all` / `allChecks` / `allSaves` / `attack.all` | default | `src/documents/activeEffect/utils/modifySpecialOptions.ts:68-71` |
| `flags.a5e.effects.damageImmunities.all` / `damageResistances.all` / `damageVulnerabilities.all` / `conditionImmunities.all` | custom only | `src/documents/activeEffect/utils/modifySpecialOptions.ts:74-77` |
| `flags.a5e.effects.statusConditions` | custom only (checkbox list of condition ids) | `src/documents/activeEffect/utils/modifySpecialOptions.ts:79-85` |

### 3.4 Keys outside the registry

`applyActiveEffects` looks up `effectOptions[change.key]`. On a miss it uses the change's own stored `phase` (`src/documents/actor/actor.svelte.ts:1867-1871`). The default is `'initial'` (`src/dataModels/effect/base.ts:26-30`), and the effect UI has no phase control (no `phase` input under `src/view`). So **a key not in the registry applies in the initial phase.** If the key matches no schema field, the value is written unguided onto the prepared actor as a stray property (§4.3). Nothing reads it, but no error is raised either.

### 3.5 "Expanded" shorthand keys

`CONFIG.A5E.EXPANDED_EFFECTS` (`src/config/registerActiveEffectConfig.ts:106-123`) lists shorthand keys that `generateExpandedChanges` (`src/documents/activeEffect/utils/generateExpandedChanges.ts`) rewrites into one change per concrete target. Expansion happens **after** the phase filter, so the copies keep the shorthand key's phase (`final`).

| Shorthand | Expands to | Original removed? | Cite |
|---|---|---|---|
| `flags.a5e.effects.expertiseDice.all` | `system.abilities.<a>.check.expertiseDice` and `.save.expertiseDice` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:11-31` |
| `…expertiseDice.allChecks` / `.allSaves` | `.check.expertiseDice` / `.save.expertiseDice` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:33-57` |
| `…expertiseDice.attack.all` | `system.rolls.attack.<type>.outgoing.expertiseDice` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:59-70` |
| `flags.a5e.effects.movement.allDistances` | `system.attributes.movement.<m>.distance` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:75-85` |
| `flags.a5e.effects.movement.allUnits` | **none** (the code checks the misspelt `movements.allUnits`) | no | `src/documents/activeEffect/utils/generateExpandedChanges.ts:87-97` vs `src/config/registerActiveEffectConfig.ts:109` |
| `flags.a5e.effects.senses.allSenses` | `system.attributes.senses.<s>.value` (**no such field**; the schema uses `distance`) | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:102-112` |
| `flags.a5e.effects.senses.allUnits` | `system.attributes.senses.<s>.unit` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:114-124` |
| `flags.a5e.effects.rollMode.attack.all` | `system.rolls.attack.<type>.outgoing.rollMode` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:129-139` |
| `…rollMode.abilityCheck.all` / `abilitySave.all` | `system.abilities.<a>.check.rollMode` / `.save.rollMode` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:141-163` |
| `…rollMode.skillCheck.all` | `system.skills.<s>.rollMode` | yes | `src/documents/activeEffect/utils/generateExpandedChanges.ts:165-175` |
| `system.attributes.spellDC` | **adds** `system.spellBooks.<id>.stats.dc` per spellbook | **no** (both apply) | `src/documents/activeEffect/utils/generateExpandedChanges.ts:180-188` |
| `flags.a5e.effects.grants.rollMode.attack.all` | listed as expanded, but **no branch handles it**. It passes through unchanged as a flag that nothing reads | no | `src/config/registerActiveEffectConfig.ts:115` |

Expanded copies are appended to the end of the change list (`src/documents/activeEffect/utils/generateExpandedChanges.ts:196`). The sort that follows (§6) decides their final position.

---

## 4. Change types (modes)

**Concept: strategy dispatch.** Each `type` names a strategy for combining the current value with the delta.

### 4.1 The tables

| type | `CHANGE_TYPES.defaultPriority` (`src/documents/activeEffect/ae.svelte.ts:46-180`) | `CONFIG.ActiveEffect.changeTypes` (`src/hooks/init.ts:107-116`) | Handler in A5E |
|---|---|---|---|
| `custom` | 0 | 0 | yes (`src/documents/activeEffect/ae.svelte.ts:88-149`) |
| `multiply` | 10 | 10 | no (field or core) |
| `add` | 20 | 20 | no |
| `subtract` | 20 | 20 | no |
| `downgrade` | 30 | 30 | no |
| `upgrade` | 40 | 40 | no |
| `override` | **60** | **50** | no |
| `conditional` | **50** | **60** | yes (`src/documents/activeEffect/ae.svelte.ts:53-87`) |

The two tables disagree on `override` and `conditional`. Neither number is read by A5E's own sort: `applyActiveEffects` sorts on `change.priority` only (§6). Whether Foundry core uses either table to fill an empty `priority` is Foundry core behavior, not in this source.

The legacy numeric modes (`CONFIG.A5E.ACTIVE_EFFECT_TYPES`, `src/config/registerActiveEffectConfig.ts:2-11`) are CUSTOM 0, MULTIPLY 1, ADD 2, SUBTRACT 3, DOWNGRADE 4, UPGRADE 5, OVERRIDE 6, CONDITIONAL 7. Migration 021 converts them to strings with exactly this mapping, defaulting to `add` when `mode` is missing (`src/migration/migrations/021-migrate-effects.ts:3-12`, `src/migration/migrations/021-migrate-effects.ts:24`). These numbers are **not** Foundry's core `CONST.ACTIVE_EFFECT_MODES`. A5E inserted SUBTRACT at 3, so A5E's modes 3-7 do not line up with core's.

### 4.2 Dispatch: `ActiveEffectA5E.applyChange` (`src/documents/activeEffect/ae.svelte.ts:242-283`)

1. `replacementData.original` is set to the current value at `change.key` (`src/documents/activeEffect/ae.svelte.ts:246-251`). The guard tests `change.mode !== 'custom'`, but changes carry `type`, not `mode`, so the guard is always true. Note that `replacementData` is a single object shared by every change in the phase (`src/documents/actor/actor.svelte.ts:1901`), and it is mutated for each change.
2. Field lookup: for `system.*` keys, `targetDoc.system.getFieldForProperty(key.slice(7))`; otherwise `targetDoc.getFieldForProperty(key)` (`src/documents/activeEffect/ae.svelte.ts:253-259`). What `getFieldForProperty` returns for paths under `flags.*` is Foundry core behavior, not in this source.
3. If `CHANGE_TYPES[type].handler` is a function (only `custom` and `conditional`), call it (`src/documents/activeEffect/ae.svelte.ts:261-268`).
4. Otherwise, if a field was found, call `applyChangeField` (`src/documents/activeEffect/ae.svelte.ts:269-274`).
5. Otherwise, call `_applyChangeUnguided` (`src/documents/activeEffect/ae.svelte.ts:275-280`).

### 4.3 What each path does

| Path | Behaviour | Cite |
|---|---|---|
| `custom` handler | Acts **only** on keys starting `flags.a5e.effects` and returns otherwise (`src/documents/activeEffect/ae.svelte.ts:98`). `conditionResistances`: each entry with a `condition` is written to `system.traits.conditionResistances.<randomID>` (`src/documents/activeEffect/ae.svelte.ts:104-119`). `damageResistances.all` / `damageVulnerabilities.all` / `damageImmunities.all`: **replaces** `system.traits.<x>` with every key of `CONFIG.A5E.damageTypes` (`src/documents/activeEffect/ae.svelte.ts:120-125`). `conditionImmunities.all`: replaces with every key of `CONFIG.A5E.conditions` (`src/documents/activeEffect/ae.svelte.ts:126-129`). `bonuses.<type>`: writes `value` to `system.bonuses.<type>.<randomID>` (`src/documents/activeEffect/ae.svelte.ts:131-138`), so it becomes a normal bonus that BonusesManager reads ([05](05-grants-and-bonuses.md)). Any other `flags.a5e.effects.*` key (for example `statusConditions`) writes nothing useful. | `src/documents/activeEffect/ae.svelte.ts:88-149` |
| `conditional` handler | `value` must be a plain object `{comparisonOperator, comparisonValue, positiveValue, negativeValue}` (`src/documents/activeEffect/ae.svelte.ts:63-64`). It reads the current value, resolves the three operands with `getDeterministicBonus(…, replacementData)` ([07](07-roll-time-math.md)), and compares with `== != >= <= > <` (`src/documents/activeEffect/utils/evaluateConditional.ts:1-8`). It sets positive or negative. If the current value is falsy and not 0, the value is left as it is (`src/documents/activeEffect/utils/evaluateConditional.ts:17`). | `src/documents/activeEffect/ae.svelte.ts:53-87` |
| `applyChangeField`, array field | `override` returns the new array. `add` pushes each value, so duplicates are possible. `subtract` calls `findSplice(v => v === 'value')`, which compares against the literal string `'value'`, so **subtract on arrays removes nothing**. | `src/documents/activeEffect/ae.svelte.ts:302-311` |
| `applyChangeField`, set field | `add` and `subtract` add or delete each value. `override` returns a Set. The guard `['Array, Set'.includes(changeType)]` is a one-element array literal and so always truthy. | `src/documents/activeEffect/ae.svelte.ts:313-327` |
| `applyChangeField`, any other field | `field.applyChange(current, targetDoc, change, {replacementData})`, then `setProperty` the result. The per-mode math (multiply, add, upgrade, …), casting, and `@` replacement inside this call are Foundry core `DataField` behavior, not in this source, except for the two A5E fields below. | `src/documents/activeEffect/ae.svelte.ts:329-337` |
| `ExpertiseDieField` (all `*.expertiseDice`) | Before core math, `addSource` logs `"<effect name> - d<N>[<Type>]"` into the sibling `expertiseDieSources.sources`, or `.override` for override, and clamps the value 0-5. Initial 0, max 5. | `src/dataModels/fields/ExpertiseDieField.ts:17-29`, `src/dataModels/fields/ExpertiseDieField.ts:35-121` |
| `RollModeField` (all `*.rollMode`; choices −1/0/1) | `add` of ±1 increments advantage/disadvantage counts in the sibling `rollModeCounts` and resolves to `sign(adv) − sign(dis)`, counting the source value too. `upgrade` suppresses disadvantage; `downgrade` suppresses advantage; `override` records a forced value; `multiply` is a no-op. | `src/dataModels/fields/RollModeField.ts:32-179` |
| `_applyChangeUnguided` (no field) | The current value comes from the prepared document, or else from `game.model` defaults (`src/documents/activeEffect/ae.svelte.ts:348-354`). The delta is cast to the target's type: `@refs` are replaced via core `_replaceDataRefs`, then a number is cast with `Number(raw) \|\| 0` (`src/documents/activeEffect/ae.svelte.ts:413-423`), so **a formula string becomes 0**. The mode is dispatched to core `_applyChangeAdd/Subtract/Multiply/Override/Upgrade` (`src/documents/activeEffect/ae.svelte.ts:384-407`); `downgrade` is routed to `_applyChangeUpgrade` (`src/documents/activeEffect/ae.svelte.ts:397-399`). An unknown type goes to `_applyChangeCustom`, which is empty (`src/documents/activeEffect/ae.svelte.ts:430`). Finally `mergeObject(targetDoc, changes)` (`src/documents/activeEffect/ae.svelte.ts:410`). | `src/documents/activeEffect/ae.svelte.ts:340-411` |

Two bugs with real effect: in the `catch` at `src/documents/activeEffect/ae.svelte.ts:375-380` the code references `error`, but the variable is `err`. And `RollModeField.resolveRollMode` returns the `override` *object*, not `.value`, when an override already exists (`src/dataModels/fields/RollModeField.ts:167`), which affects any add, upgrade or downgrade applied after an override on the same roll.

---

## 5. Which effects are candidates

### 5.1 `allApplicableEffects()` (`src/documents/actor/actor.svelte.ts:503-511`)

- Every effect embedded on the actor.
- From each owned item: effects with `transfer === true` **or** `system.effectType === 'passive'`.

### 5.2 `active` getter (`src/documents/activeEffect/ae.svelte.ts:185-198`)

An effect is skipped (`src/documents/actor/actor.svelte.ts:1862`) unless it is active:

1. `disabled` → inactive.
2. `isSuppressed` → inactive. A5E does not override `isSuppressed` in the live class; it is Foundry core behavior, not in this source.
3. Not `passive` → active. This covers `onUse` copies and `condition` effects on the actor.
4. Passive, with a parent item of type `object` → active only if `equippedState === EQUIPPED` (2). Values are `NOT_CARRIED 0`, `CARRIED 1`, `EQUIPPED 2` (`src/config.ts:116-120`).
5. Otherwise active. Passive effects on features, spells and so on are always on.

### 5.3 `onUse` effects: application by copy

**Concept: copy-on-use.** An `onUse` effect stays on the item and never patches the owner. When the action is used, `transferEffect(actor)` (`src/documents/activeEffect/ae.svelte.ts:514-545`) deep-clones the effect, sets `origin` to the item's UUID, and calls `createEmbeddedDocuments('ActiveEffect', …)` on the target actor. If an equal effect already exists there (`equals`, `src/documents/activeEffect/ae.svelte.ts:547-570`, which ignores `_id`, `disabled`, `duration`, sort, actionId and priorities), it re-enables that one instead. For a party actor, a copy goes to each member. Triggers:

- Self: `RollStateManager.handleEffects` when `system.applyToSelf` is true (`src/managers/RollStateManager.ts:331-338`).
- Targets: the chat-card button (`src/view/chat/ItemCard.svelte:165-176`) and the sheet button (`src/view/sheets/components/effect/EffectList.svelte:148`).

The copy is an actor effect whose `effectType` is still `onUse`, so step 3 of §5.2 makes it active. **For a read-only site, an item's `onUse` effects are inert data. Only effects already sitting on the actor, plus passive and transfer item effects, change the numbers.**

There are no item-targeted effects. A5E applies effects only to actors: `ItemA5E` has no `applyActiveEffects` override, and its effect handling is limited to UI hooks and compendium refresh (`src/documents/item/item.svelte.ts:82-103`, `src/documents/item/item.svelte.ts:1298-1320`). No effect change writes item data.

---

## 6. Application order vs derivation (the exact rule)

`ActorA5E.prepareData()` is fully overridden and does not call `super.prepareData()` (`src/documents/actor/actor.svelte.ts:537-589`). The order:

| # | Step | Cite | Effects? |
|---|---|---|---|
| 1 | `system.prepareBaseData()` (TypeDataModel) | `src/documents/actor/actor.svelte.ts:549-552` | |
| 2 | `this.prepareBaseData()`: core `super.prepareBaseData()`, core `_clearData()`, BonusesManager, `ac.changes` reset, class levels, **`attributes.prof` computed** | `src/documents/actor/actor.svelte.ts:605-614`, `src/documents/actor/actor.svelte.ts:627-660` | |
| 3 | `this.prepareEmbeddedDocuments()`: core `super.prepareEmbeddedDocuments()`, then `ActorInventory` | `src/documents/actor/actor.svelte.ts:591-596` | **`applyActiveEffects('initial')` runs here, called by Foundry core** (see the note below) |
| 4 | `ActorGrantsManager` built (characters) | `src/documents/actor/actor.svelte.ts:558` | |
| 5 | `system.prepareDerivedData()`, then `this.prepareDerivedData()`: ability base bonuses, then `check.mod` and `save.mod`, then deterministic bonuses, then maneuver and spell DC, then HP bonuses, then skills, then movement and senses bonuses, then `ac.changes` from items; for characters, hit dice, attunement, exertion max, favor max, HP max, spell resources, resources, roll overrides | `src/documents/actor/actor.svelte.ts:561-562`, `src/documents/actor/actor.svelte.ts:712-717`, `src/documents/actor/actor.svelte.ts:865-990` | |
| 6 | SpellBookManager plus `spellBook.prepareBaseData()` | `src/documents/actor/actor.svelte.ts:565-570` | |
| 7 | **`this.applyActiveEffects('final')`** | `src/documents/actor/actor.svelte.ts:573` | **final phase** |
| 8 | `prepareArmorClass()`: final AC from `ac.changes`; re-applies an `ac.value` override | `src/documents/actor/actor.svelte.ts:574`, `src/documents/actor/actor.svelte.ts:1005-1085` | second pass, AC only |
| 9 | Special status token refresh | `src/documents/actor/actor.svelte.ts:576-588` | |

Note on the initial phase: A5E source calls `applyActiveEffects` only with `'final'` (`grep` finds a single call site, `src/documents/actor/actor.svelte.ts:573`). The `'initial'` call is Foundry core behavior, not in this source. The evidence that it runs, and runs before derivation: (a) the override handles `phase === 'initial'` itself and fills statuses there (`src/documents/actor/actor.svelte.ts:1888-1892`); (b) the phase map has `applyAEs → initial` (`src/config/registerActiveEffectConfig.ts:25`); (c) initial-phase base-key effects show up in the samples' derived data (§9). The exact core call site, presumably inside `super.prepareEmbeddedDocuments()`, is not determinable from source. `this._completedActiveEffectPhases` (`src/documents/actor/actor.svelte.ts:1849`) and `this.tokenActiveEffectChanges` (`src/documents/actor/actor.svelte.ts:1897`) are core-owned structures.

### 6.1 Inside `applyActiveEffects(phase)` (`src/documents/actor/actor.svelte.ts:1846-1915`)

1. Pick the option table by actor type (`src/documents/actor/actor.svelte.ts:1854-1859`).
2. For each active effect in `allApplicableEffects()` order (actor effects first, then items in collection order, each effect's changes in array order):
   - Skip `key === ''` (`src/documents/actor/actor.svelte.ts:1865`).
   - **Phase = the registry's phase for the key if the key is registered, else `change.phase`** (`src/documents/actor/actor.svelte.ts:1867-1871`). Keep only changes whose phase matches (`src/documents/actor/actor.svelte.ts:1873`).
   - Deep-clone the change and attach `effect` (`src/documents/actor/actor.svelte.ts:1875-1877`).
   - Keys starting `@token.` have the prefix stripped and go to `tokenChanges` (`src/documents/actor/actor.svelte.ts:1880-1882`), which are stored at `this.tokenActiveEffectChanges[phase]` (`src/documents/actor/actor.svelte.ts:1897`). Applying them to the token is Foundry core behavior, not in this source (A5E's only token hook is `_onOverrideSize`, `src/scene/token/tokenDocument.ts:121-124`).
   - In the `initial` phase only, add `effect.getStatuses()` to `actor.statuses` (`src/documents/actor/actor.svelte.ts:1888-1892`); see §7.1.
3. `generateExpandedChanges(changes)` (`src/documents/actor/actor.svelte.ts:1895`).
4. **`changes.sort((a, b) => a.priority - b.priority)`** (`src/documents/actor/actor.svelte.ts:1896`). Stored priorities are `null` unless a user typed one (new changes are created with `priority: null`, `src/view/sheets/pages/effect/EffectChangesPage.svelte:8-14`). `null - null` is `0`, and `undefined - undefined` is `NaN`, which the sort treats as 0. JavaScript's sort is stable, so **with empty priorities the order is the collection order from step 2, with expanded copies at the end.** Whether core fills `priority` from `defaultPriority` before this point is Foundry core behavior, not in this source. Among the samples' changes, 215 have `null` and 2 have `0` (§9).
5. `replacementData = this.getRollData()` is captured **once, before any change in the phase is applied** (`src/documents/actor/actor.svelte.ts:1901`). So an `@` reference in a value sees the roll data from the start of the phase, not values patched earlier in the same phase ([08](08-getrolldata.md)).
6. Apply each change via `ActiveEffect.applyChange(this, change, {replacementData})` (`src/documents/actor/actor.svelte.ts:1906-1912`), which writes into the prepared actor (`modifyTarget` defaults to true), and collect the results into `this.overrides` (`src/documents/actor/actor.svelte.ts:1914`).

### 6.2 The rule for re-implementation (consumer 3)

> For each actor: (1) build base data; (2) apply **initial-phase** changes: every active change whose key is a *base* registry key, or an unregistered key with stored phase `initial`; (3) run all derived calculations ([06](06-derived-calculations.md)); (4) apply **final-phase** changes: every active change whose key is a *derived* or *special* registry key, plus shorthand expansions; (5) recompute AC from `ac.changes`, honouring an `ac.value` override. Within a phase, apply changes in actor-effects-then-item-effects collection order (stable sort by `priority`, null treated as 0). Resolve `@` references against roll data captured at the start of that phase.

What that means for each derived number:

| Number | Can an effect change it? | How |
|---|---|---|
| Ability score `abilities.<a>.value` | Yes, initial | Feeds `check.mod` / `save.mod` in step 5 |
| `abilities.<a>.check.mod`, `.save.mod`, `.deterministicBonus` | **No** | Recomputed in step 5 (`src/documents/actor/actor.svelte.ts:880-915`); removed from the registry |
| Save proficiency, skill proficiency, skill ability, `attributes.prof`, `attributes.spellcasting` | Yes, initial | Inputs to step 5 |
| `skills.<s>.mod`, `.deterministicBonus`, `.passive` | **No** | Recomputed in `prepareSkills` (`src/documents/actor/actor.svelte.ts:1176-1248`) |
| Skill and ability `expertiseDice`, `rollMode` (direct key) | Yes, initial | `prepareSkills` then adds grant dice on top (`src/documents/actor/actor.svelte.ts:1198-1216`) |
| Same, via an `….all` shorthand | Yes, **final** | Applied after `prepareRollOverrides` |
| `attributes.hp.max` | Yes, final | After `prepareHitPoints` (`src/documents/actor/actor.svelte.ts:1371-1386`) |
| `hp.baseMax`, `hp.bonus` | Yes, initial | Inputs to HP max |
| `attributes.maneuverDC`, `attributes.spellDC` | Yes, final | `spellDC` also patches each `spellBooks.<id>.stats.dc` |
| Movement and senses `distance` / `unit` | Yes, final | After the bonus addition in `prepareMovement` / `prepareSenses` (`src/documents/actor/actor.svelte.ts:1269-1338`) |
| `ac.changes.bonuses.value` | Yes, final | Summed into AC in step 8 |
| `ac.value` | Yes, final; override or conditional | Re-applied in step 8 (`src/documents/actor/actor.svelte.ts:1016-1049`) |
| `ac.baseFormula` | Yes, final, override | Step 8 evaluates it (`src/documents/actor/actor.svelte.ts:1011-1014`, `src/documents/actor/actor.svelte.ts:1051-1069`) |
| `traits.*`, `proficiencies.*` arrays | Yes, initial | Array add / override (§4.3) |
| `attunement.current`, `exertion.max`, `favorPoints.max`, hit dice | **No** registry entry; unregistered keys run initial and are then overwritten | `src/documents/actor/actor.svelte.ts:968-984` |
| Bonuses (attack, damage, skill, …) | Yes, via `flags.a5e.effects.bonuses.*` (custom) in the initial phase | Become `system.bonuses.<type>.<id>` before BonusesManager evaluates them in step 5. BonusesManager keeps a *reference* to `system.bonuses`, not a copy (`src/managers/BonusesManager.ts:37`), so it sees entries added after it was built. |

A single target can be reached in two phases. For example, `system.abilities.dex.check.rollMode` applies in the initial phase when targeted directly, but in the final phase when it arrives via `flags.a5e.effects.rollMode.abilityCheck.all`.

---

## 7. Conditions as effects

**Concept: status effects.** Foundry keeps a global list, `CONFIG.statusEffects`, of toggleable statuses. A token-HUD click creates an ActiveEffect carrying `statuses: [id]`. `actor.statuses` (a Set) is what other code tests, e.g. `actor.statuses.has('concentration')`.

### 7.1 Setup

- `CONFIG.A5E.conditions`: 30 named conditions plus `generic1`-`generic10` (`src/config/registerConditionsConfig.ts:5-42`). Linked sub-conditions: paralyzed, petrified, stunned and unconscious each imply `incapacitated` (`src/config/registerConditionsConfig.ts:112-117`). Stackable: corruption, fatigue, strife (and `"exhaustion "` with a trailing space, which never matches) (`src/config/registerConditionsConfig.ts:119-124`).
- `ConditionManager` is created in `setup` (`src/hooks/setup.ts:23-25`). It builds one record per condition with a static `_id` (`getStaticId`), name, icon (setting `customConditionIcons` or a default), description, `statuses` (linked), and `changes` from `CONFIG.A5E.conditionChanges` (`src/managers/ConditionManager.ts:31-81`). With setting `replaceFatigueAndStrife`, `strife` is removed and `fatigue` is relabelled as exhaustion with no changes (`src/managers/ConditionManager.ts:84-95`). `configureStatusEffects()` replaces `CONFIG.statusEffects` with these records (`src/managers/ConditionManager.ts:100-112`).
- Statuses also come from changes: `getStatuses()` returns the effect's own `statuses` united with the condition ids listed in any `flags.a5e.effects.statusConditions` change value (`src/documents/activeEffect/ae.svelte.ts:221-237`). That union is added to `actor.statuses` during the initial phase (`src/documents/actor/actor.svelte.ts:1888-1892`). So a passive item effect can impose, for example, `blinded`.
- Clearing `actor.statuses` between preparations is not in A5E source. Since A5E's `applyActiveEffects` only ever adds, the reset is Foundry core behavior (presumably `_clearData`), not in this source.

### 7.2 Toggling (`ActorA5E.toggleStatusEffect`, `src/documents/actor/actor.svelte.ts:3599-3718`)

- A simple condition creates the effect from `ActiveEffect.fromStatusEffect(statusId)` (a core function), sets `system.effectType = 'condition'`, and creates it with `keepId` (`src/documents/actor/actor.svelte.ts:3708-3717`); or it deletes the existing one (`src/documents/actor/actor.svelte.ts:3701-3706`). **This path does not copy `conditionChanges` into `system.changes`.** Whether core `fromStatusEffect` carries the record's top-level `changes` into `system.changes` is Foundry core behavior, not in this source.
- On create or delete, `#handleSubConditions` toggles the linked statuses and tags each with `flags.a5e.source` (`src/documents/activeEffect/ae.svelte.ts:447-484`). `subConditions.add(...array)` adds only the first element (`src/documents/activeEffect/ae.svelte.ts:468`), which is harmless today because every linked list has one entry.
- **Multi-level conditions** (`corruption`, `fatigue`, `exhaustion`, `inebriated`, `strife`, `src/documents/actor/actor.svelte.ts:3639`):
  - The level is stored as a number at `system.attributes.<id>`, with max levels corruption 7, fatigue 7, exhaustion 6, inebriated 5, strife 7 (`src/config/registerMultiLevelConditions.ts:2-8`). The method writes the new level with `{fromCondition: true}` (`src/documents/actor/actor.svelte.ts:3662-3670`).
  - The effect's `system.changes` is replaced with **the union of every level's changes up to the new level** from `CONFIG.A5E.multiLevelConditions` (`src/documents/actor/actor.svelte.ts:3651-3659`, `src/documents/actor/actor.svelte.ts:3679-3698`). With `replaceFatigueAndStrife`, fatigue uses the `exhaustion` table (`src/documents/actor/actor.svelte.ts:3646-3649`).
  - Level tables: `src/config/registerMultiLevelConditions.ts:14-212`. Examples: fatigue 2 gives disadvantage on Str/Dex/Con checks; fatigue 3 halves movement; exhaustion 4 halves `hp.max` (multiply `"0.5"`).
- `automateMultiLevelConditions` (`src/documents/activeEffect/utils/automateMultiLevelConditions.js`) is meant to rebuild the effect whenever `system.attributes.<level>` is edited directly. It **never runs**: the guard tests `['character','npc'].includes('this.type')`, a string literal (`src/documents/actor/actor.svelte.ts:3945`).
- HP automation: `automateHpConditions` toggles `bloodied` (0 < hp ≤ max/2) and `unconscious` (NPCs: `dead`, with `prone`) on update, when settings `automateBloodiedApplication` / `automateUnconsciousApplication` allow (`src/documents/activeEffect/utils/automateHpConditions.js:10-49`; call sites `src/documents/actor/actor.svelte.ts:4156-4178`). It fires the hook `a5e.<conditionId>` ([13](13-public-api.md)).

### 7.3 Condition change tables are partly stale

Many keys in `conditionChanges` (`src/config/registerConditionChanges.ts`) and `multiLevelConditions` are **pre-migration-023 keys that no migration rewrites**, because they live in config, not in documents. Examples: `flags.a5e.effects.rollMode.abilityCheck.con` (`src/config/registerMultiLevelConditions.ts:71`), `…abilitySave.dex` (`src/config/registerConditionChanges.ts:109`), `…rollMode.attack.meleeWeapon` (`src/config/registerConditionChanges.ts:85`), `…savingThrow.all` (`src/config/registerMultiLevelConditions.ts:187`), `flags.a5e.damageResistances.all` (missing `.effects`, `src/config/registerConditionChanges.ts:67`), `flags.a5e.effects.expertiseDice` (`src/config/registerConditionChanges.ts:92`). `poisoned` uses `mode:` instead of `type:` (`src/config/registerConditionChanges.ts:75`, `src/config/registerConditionChanges.ts:80`), so its changes default to `add`. None of these keys is in the registry or handled by an A5E handler, so they fall through to §3.4 and patch nothing meaningful. Keys that do work include `flags.a5e.effects.movement.allDistances`, `flags.a5e.effects.rollMode.attack.all` / `abilityCheck.all`, `system.attributes.ac.changes.bonuses.value`, `system.abilities.<a>.value` and `system.attributes.hp.max`. Whether these condition changes reach the actor at all for non-multi-level conditions depends on core `fromStatusEffect` (§7.2).

---

## 8. Known path mismatches (accepted, but hit no schema field)

| Key | Where it comes from | Real schema path | Cite |
|---|---|---|---|
| `system.rolls.<attackType>.incoming.rollMode` (and the `outgoing.*` variants) | registry UI | `system.rolls.attack.<attackType>.incoming.rollMode` | `src/documents/activeEffect/utils/modifySpecialOptions.ts:19-37` vs `src/dataModels/actor/common.ts:365-382` |
| `system.rolls.attack.outgoing.<attackType>.rollMode` | migration 023 | as above | `src/migration/migrations/023-migrate-roll.ts:11-21` |
| `system.skills.<s>.check.rollMode` | migration 023 | `system.skills.<s>.rollMode` | `src/migration/migrations/023-migrate-roll.ts:37` vs `src/dataModels/actor/common.ts:396-441` |
| `system.attributes.concentration.roll.rollMode` | migration 023 | `system.attributes.concentration.rollMode` | `src/migration/migrations/023-migrate-roll.ts:44` vs `src/dataModels/actor/common.ts:68-76` |
| `system.attributes.senses.<s>.value` | `senses.allSenses` expansion | `…senses.<s>.distance` | `src/documents/activeEffect/utils/generateExpandedChanges.ts:106` vs `src/dataModels/actor/common.ts:192-200` |
| `flags.a5e.effects.movement.allUnits` | registry | expansion checks `movements.allUnits` | `src/documents/activeEffect/utils/generateExpandedChanges.ts:87` |

`system.rolls` is `persisted: false` (`src/dataModels/actor/CharacterDataModel.ts:118`), so it exists only on the prepared actor. The incoming attack roll mode is read from the *target* at roll time (`src/managers/RollStateManager.ts:168`).

---

## 9. Checked against samples

Data: `exports/2026-11-27-a5e-1.5.3/`, five level-9 characters (Foundry core 14.371, A5E 1.5.3). Counts are effects and changes in the raw stored documents.

**Actor-level effects:** Druid 9 has 1 (passive, disabled, carries a `bloodied` status); Sorcerer 9 has 2 (1 passive disabled, 1 `condition` holding `concentration` with 0 changes); Herald 9 has 1 (passive); Ranger 9 has 0; Berserker 9 has 1 (passive). Every item effect has `transfer: false`. Item effects are overwhelmingly `onUse`, and each sample carries 26 such effects on `interaction` items. Passive item effects: Druid 9 has 1 (spell), Sorcerer 9 has 2 (objects, equipped), Herald 9 has 1 (object, not carried), Ranger 9 has 1 (object, equipped), Berserker 9 has 1 (feature, empty key).

**Stored fields:** every change has `phase: 'initial'` (217 of 217), including derived keys such as `hp.max` and movement or senses `distance`. This confirms that the registry, not the stored phase, decides the phase (§3, §6.1). `priority` is `null` on 215 changes and `0` on 2. No effect has a top-level `changes` array.

**Keys and modes present, all samples combined, with acceptance status:**

| Key | Modes seen | Classes | Status |
|---|---|---|---|
| `flags.a5e.effects.statusConditions` | custom | all | Accepted (special); statuses via `getStatuses` |
| `flags.a5e.effects.bonuses.skills` / `.attacks` / `.abilities` / `.damage` | custom | all | Accepted (base); custom handler |
| `flags.a5e.effects.damageResistances.all` | custom | Druid | Accepted (special); custom handler |
| `flags.a5e.effects.rollMode.attack.all` | override; **`custom.6`** (1, Herald) | all | Accepted (special, expanded). `custom.6` matches no `CHANGE_TYPES` entry, so its result is decided by core field code (not determinable from source). It is consistent with a legacy A5E numeric mode 6 (= override) converted by something other than migration 021. |
| `flags.a5e.effects.rollMode.abilityCheck.all` / `.skillCheck.all` | override | all / Ranger, Berserker | Accepted (special, expanded) |
| `system.abilities.<a>.check.expertiseDice` | add | all | Accepted (base); ExpertiseDieField |
| `system.abilities.<a>.check.rollMode`, `.save.rollMode` | override | Druid, Berserker; all (dex save) | Accepted (base); RollModeField |
| `system.attributes.initiative.rollMode` | override | Berserker | Accepted (base) |
| `system.attributes.fatigue`, `system.attributes.strife` | add | all | Accepted (base schema leaf) |
| `system.attributes.hp.max` | add | Herald | Accepted (derived) |
| `system.attributes.ac.changes.bonuses.value` | add | Sorcerer, Herald | Accepted (derived) |
| `system.attributes.movement.<walk/burrow/climb/fly/swim>.distance` | add, multiply, override (string `@attributes.movement.walk.distance` used as a value) | all | Accepted (derived) |
| `system.attributes.senses.<darkvision/tremorsense>.distance` | add, override | all but Ranger | Accepted (derived) |
| `system.traits.damageResistances`, `.conditionImmunities` | add (array) | Druid, Ranger, Berserker; Herald | Accepted (base) |
| `system.proficiencies.languages` | add (array) | Ranger | Accepted (base) |
| `system.skills.ste.expertiseDice` | add | Druid | Accepted (base) |
| `@token.light.bright` / `.dim` / `.animation.type` | override | Druid, Sorcerer, Herald | Accepted (token); core applies |
| `system.skills.ste.check.rollMode` | override | Druid | **Not a schema field** (§8). Unguided, initial, no effect |
| `system.attributes.concentration.roll.rollMode` | override | Druid | **Not a schema field** (§8). Unguided, initial, no effect |
| `''` (empty) | add | Berserker | Skipped (`src/documents/actor/actor.svelte.ts:1865`) |

**Application checks (source vs derived):**

- Sorcerer 9: two equipped objects, each adding 60 to darkvision. Source 0, derived 120. Confirms that equipped passive item effects apply, and that two adds stack.
- Herald 9: an actor passive adds 60 to tremorsense. Source 0, derived 60. The same sample has a not-carried object with a `bonuses.skills` custom change: source `bonuses.skills` count 0, derived 0. Confirms the equipped gate in `active` (§5.2).
- Berserker 9: an actor passive overrides darkvision to 60. Derived 60.
- Ranger 9: an equipped object adds `['lightning']` to `traits.damageResistances`. Source `[]`, derived `['lightning']`. Confirms that the initial-phase array add runs.
- The Sorcerer 9 disabled actor passive (darkvision +60) contributes nothing: derived 120 is fully explained by the two objects.

---

## 10. Open questions / not determinable from source

- The exact Foundry core call site of `applyActiveEffects('initial')`. Inferred to run before derived prep (§6 note).
- Whether core fills `change.priority` from `CHANGE_TYPES.defaultPriority` or `CONFIG.ActiveEffect.changeTypes` before A5E's sort, and therefore whether the two disagreeing tables (§4.1) matter.
- Core `DataField.applyChange` semantics: mode math, casting, `@` replacement, formula evaluation in a field-guided change, and behaviour for an unknown type such as `custom.6`.
- Whether core `ActiveEffect.fromStatusEffect` copies a status record's top-level `changes` into `system.changes`. This decides whether simple conditions (blinded, slowed, …) apply their configured changes at all.
- What clears `actor.statuses` and `actor.overrides` between preparations (core `_clearData` is presumed).
- How core applies `tokenActiveEffectChanges` to tokens.
- `getFieldForProperty` results for `flags.*` paths (field-guided vs unguided).
- Where the `custom.6` change type in the Herald 9 sample came from.
