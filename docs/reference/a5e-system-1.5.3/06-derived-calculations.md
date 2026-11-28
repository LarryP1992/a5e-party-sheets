# 06 — Derived calculations

Scope: every number the A5E system computes while preparing a character actor: formula, inputs, method, prep step, rounding, and edge cases. Read at A5E tag `1.5.3` (commit `140fbef`).

## How to read this note

*Derived data* works like a Salesforce formula field: Foundry recomputes it from stored fields every time the document is prepared, and never saves it. A5E writes most derived numbers onto `actor.system` during `prepareData()`. In the schema these fields carry `persisted: false` (e.g. `src/dataModels/actor/common.ts:25-49`, `src/dataModels/actor/common.ts:117-123`, `src/dataModels/actor/common.ts:236`). The enriched export's `derived.system` is a snapshot of that prepared object, so every number below can be compared against it.

All paths in this note are relative to the A5E repo root. "Character" means an actor of type `character`. NPC differences are noted only where the code branches. Roll-time math (attack rolls, initiative rolls, damage, the d20 itself) belongs to [07](07-roll-time-math.md). Bonus and grant data shapes are in [05](05-grants-and-bonuses.md), and active-effect mechanics are in [09](09-active-effects.md). This note only says *when* those feed a number.

### Prep steps referenced below

The full lifecycle is in [01](01-orientation.md). These are the steps of `ActorA5E.prepareData()` (`src/documents/actor/actor.svelte.ts:537-589`) that this note refers to, in order. All lines in this table are in `src/documents/actor/actor.svelte.ts`.

| Step | Code (line ranges) | What it computes here | Needs already |
| --- | --- | --- | --- |
| **B** base | `prepareBaseData` 605-614 → `prepareCreatureBaseData` 627-641 → `prepareCharBaseData` 643-660 | `BonusesManager`; empty `ac.changes`; automation flags; `levels`; `prof` | stored data only |
| **E** embedded | call at 555; `prepareEmbeddedDocuments` 591-596 | every item is prepared (class `casting`, item AC `formula`). Foundry core also applies the `initial` active-effect phase in this window (Foundry core behavior, not in this source; see [09](09-active-effects.md)) | B |
| **G** grants | 558 | `this.grants = new ActorGrantsManager(this)` | E |
| **D1** creature derived | `prepareCreatureDerivedData` 865-961 | ability scores and mods, check/save totals, maneuver DC, spell DC, skills, movement, senses, AC components | B, E, G |
| **D2** character derived | `prepareCharDerivedData` 963-990 | hit dice, attunement, exertion, favor, HP max, spell slots/points, resources, roll modes, non-skill expertise dice | D1 |
| **S** spell books | 564-570 | `spellBooks.<id>.stats.dc` and `.mod` | D2 |
| **F** final effects | 573 | `final`-phase active-effect changes | S |
| **AC** | 574 → `prepareArmorClass` 1005-1085 | `ac.value` | F |

Step F matters for re-implementation. Active-effect keys registered as "derived options" are applied in the `final` phase, after the system has computed the number. The registered keys are `ac.baseFormula`, `ac.changes.bonuses.value`, `ac.value`, `hp.max`, `maneuverDC`, `spellDC`, and every `movement.*.distance` / `senses.*.distance` (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:5-45`). They default to phase `afterDerived` (`src/documents/activeEffect/utils/constructEffectOptions.ts:50-61`), which maps to `final` (`src/config/registerActiveEffectConfig.ts:24-29`). The registered phase wins over the phase stored on the change (`src/documents/actor/actor.svelte.ts:1866-1873`). So an effect that adds 60 ft of darkvision is added on top of the bonus-computed distance, whatever phase the change itself says.

## The formula evaluator: `getDeterministicBonus`

Almost every number below goes through `getDeterministicBonus(formula, rollData, {strict})` (`src/dice/getDeterministicBonus.ts:11-37`). Consumer 3 must reproduce it exactly:

| Input | Result | Cite |
| --- | --- | --- |
| `null` / `undefined` | `0` | `src/dice/getDeterministicBonus.ts:16` |
| string that is blank after trim | `0` | `src/dice/getDeterministicBonus.ts:17` |
| number `0` | `0` | `src/dice/getDeterministicBonus.ts:18` |
| other number | converted to a string and evaluated | `src/dice/getDeterministicBonus.ts:21` |
| formula that fails `new Roll()` or `Roll.validate()` | `null`, plus a UI error toast | `src/dice/getDeterministicBonus.ts:25-32` |
| anything else | `new Roll(formula, rollData).evaluateSync({ strict: false }).total ?? 0` | `src/dice/getDeterministicBonus.ts:26`, `src/dice/getDeterministicBonus.ts:35-36` |

What `Roll` does inside is Foundry core behavior, not in this source: parsing, `@path` substitution from `rollData`, flavor text in `[brackets]`, the functions `floor`/`ceil`/`round`/`min`/`max`/`sign`/`abs`, and how it treats doubled operators such as `"8 + 4 +  + 1"` or `"18 + +1"`. Two things are settled by evidence:

* **Dice contribute 0.** The source comment says the non-strict evaluation zeroes out terms (`src/dice/getDeterministicBonus.ts:34`). Elsewhere the same function is called with `strict: true` inside a `try/catch` because dice then throw (`src/dataModels/fields/ResourcesField.ts:294-303`). The Druid 9 sample confirms it: an Animal Handling bonus of `+1d4` adds 0 to both the skill bonus and the passive score (see [Checked against samples](#checked-against-samples)).
* **Doubled `+` operators are accepted.** Joined formulas such as `"18 + +1 + 1"` evaluate normally (Druid 9 Wisdom 18 → 20), and so does a maneuver DC with an empty bonus string.

Not determinable from source: what Foundry's `Roll` does with an `@path` missing from `rollData`. If it yields an invalid formula, the function returns `null`, and most callers then fall back (`?? 0` or `?? mod`).

### Roll data, and a side effect that sets `abilities.<k>.mod`

`getRollData()` (`src/documents/actor/actor.svelte.ts:2088-2095`) starts from `{ ...super.getRollData() }`. That is a *shallow* copy of what Foundry core returns (core's return value is Foundry core behavior, not in this source; the evidence below shows it is `actor.system`). It then adds the following; all lines are in `src/documents/actor/actor.svelte.ts`:

| Roll-data key | Value | Lines |
| --- | --- | --- |
| `@prof` | `system.attributes.prof` | 2110 |
| `@abilities.<k>`, `@<k>` | a copy of the ability with `mod = check.mod` | 2113-2119 |
| `@skills.<k>`, `@<k>` | the skill object itself | 2122-2128 |
| `@finesse.mod` | `max(dex.mod, str.mod)` | 2130-2132 |
| `@level` | `levels.character` for characters (first set to `details.level` at 2134, then overwritten) | 2196 |
| `@maneuverDC` | `system.attributes.maneuverDC` | 2136 |
| `@spell.mod`, `@spellcasting.mod`, `@spellDC` | the spell book's stats when an item is a spell; otherwise the `attributes.spellcasting` ability's `check.mod` and `attributes.spellDC` | 2143-2157, 2179-2184 |
| `@resource.<slug>` | the resource's `getRollData()` (see [04](04-resources.md)) | 2160-2163 |
| `@classes.<slug>` | each class item's `getRollData().actorTransfer` (see [08](08-getrolldata.md)) | 2198-2203 |

**Side effect.** Because the copy is shallow, `data.abilities` *is* `actor.system.abilities`. The line `acc.abilities[key] = { ...ability, mod: ability.check.mod }` (`src/documents/actor/actor.svelte.ts:2115`) therefore replaces each `system.abilities.<k>` with a new object that has a `mod` field. Nothing else in character prep sets `abilities.<k>.mod`. The only other assignment is the vehicle path (`src/documents/actor/actor.svelte.ts:735-741`), and the schema initial is `0` (`src/dataModels/actor/common.ts:25-31`). Yet every sample's `derived.system.abilities.<k>.mod` equals `check.mod`. So `abilities.<k>.mod` is "check.mod as of the last `getRollData()` call". The first such call is in D1 (`src/documents/actor/actor.svelte.ts:907`), after `check.mod` is set. Favor points depend on this (see [Favor points](#favor-points-herald-and-every-other-character)). The nested `check`/`save` objects are shared by reference, so later writes to them still land on the live data.

## Levels

Step B, `prepareLevelData` (`src/documents/actor/actor.svelte.ts:678-703`).

```
if automateClasses is off:
    levels = { character: system.details.level, classes: {} }
else:
    for each class item with classLevels > 0:
        levels.classes[system.slug || slugify(name)] = classLevels
        levels.character += classLevels
```

* `automateClasses` = actor flag `a5e.automateClasses` ?? "the actor has at least one class item" (`src/documents/actor/actor.svelte.ts:646-653`). The other three automation flags (`automateHitDice`, `automateHitPoints`, `automateSpellResources`) default the same way.
* `details.level` (stored, initial 1) is ignored when automation is on. All five samples store `details.level = 1` and still prepare as level 9.
* Edge cases: a class with `classLevels` 0 is skipped (`src/documents/actor/actor.svelte.ts:692`). Two class items with the same slug add both levels to `character` but leave only the last one in `classes`, and `actor.classes` is keyed by `item.slug` the same way (`src/documents/actor/actor.svelte.ts:371-380`).

## Proficiency bonus

Step B (`src/documents/actor/actor.svelte.ts:659`): `prof = max(2, floor((levels.character + 7) / 4))`.

This gives 2 at levels 1–4, 3 at 5–8, 4 at 9–12, 5 at 13–16 and 6 at 17–20. There is no upper cap. It is read as `@prof` everywhere else.

## Ability scores and modifiers

Step D1 (`src/documents/actor/actor.svelte.ts:868-915`). The scores are computed in three passes, and the order matters:

1. **Score.** `value = getDeterministicBonus(storedValue + " + " + baseBonuses)` with **no roll data** (`src/documents/actor/actor.svelte.ts:869-877`), so `@` references in base bonuses have nothing to resolve against. A `null` result keeps the stored value. `baseBonuses` is `BonusesManager.getAbilityBonusesFormula(k, 'base')` (`src/managers/BonusesManager.ts:121-131`): every `system.bonuses.abilities` entry with a formula, `context.abilities` containing `k`, and `context.types` containing `'base'`. When `context.requiresProficiency` is set, the ability's *save* proficiency is also required (`src/managers/BonusesManager.ts:305-328`). The first `@original` in each formula is replaced by the stored score (String `replace` with a string pattern, so only the first occurrence; `src/managers/BonusesManager.ts:124-125`). Ability-score improvements from grants live here as `base` bonuses (all five samples).
2. **Modifier.** `check.mod = floor((value - 10) / 2)`, and `save.mod = check.mod + (save.proficient ? prof : 0)` (`src/documents/actor/actor.svelte.ts:880-886`). `Math.floor` rounds toward negative infinity, so score 5 gives −3.
3. **Totals with bonuses.** For `key` in `check` and `save`: `deterministicBonus = getDeterministicBonus(key.mod + " + " + bonuses(k, key), rollData) ?? key.mod` (`src/documents/actor/actor.svelte.ts:894-915`). This uses full roll data. It runs as a separate loop so that a bonus on one ability can reference another ability's modifier (comment at `src/documents/actor/actor.svelte.ts:888-893`). The `.filter(Boolean)` drops a zero `mod` from the join.

The sheet shows `check.deterministicBonus` and `save.deterministicBonus` (`src/view/sheets/components/AbilityScore.svelte:89`, `src/view/sheets/components/AbilityScore.svelte:104`).

| Field | Formula | Persisted |
| --- | --- | --- |
| `abilities.<k>.value` | stored + `base` bonuses | stored field, overwritten in memory |
| `abilities.<k>.check.mod` | `floor((value − 10) / 2)` | no |
| `abilities.<k>.save.mod` | `check.mod + prof·[save.proficient]` | no |
| `abilities.<k>.check.deterministicBonus` | `check.mod` + `check` bonuses, dice = 0 | not in schema |
| `abilities.<k>.save.deterministicBonus` | `save.mod` + `save` bonuses, dice = 0 | not in schema |
| `abilities.<k>.mod` | = `check.mod`, via the roll-data side effect above | no |

Edge cases. A `requiresProficiency` ability bonus checks **save** proficiency even when the bonus is a check bonus (`src/managers/BonusesManager.ts:312`, `src/managers/BonusesManager.ts:325`). Changes to an ability score made in phase F come after every number in this note, so they reach only AC and spell-book values that read roll data later.

## Saving throws and ability checks

Nothing else is derived during prep. The numbers are `save.deterministicBonus` and `check.deterministicBonus` above. The d20, expertise die, and roll-time bonus selection belong to [07](07-roll-time-math.md). Roll modes and non-skill expertise dice are under [Roll modes and expertise dice](#roll-modes-and-expertise-dice-other-than-skills).

## Maneuver DC

Step D1 (`src/documents/actor/actor.svelte.ts:917-932`):

```
maneuverDC = getDeterministicBonus(
  "8 + prof + <system.bonuses.maneuverDC> + max(str.check.mod, dex.check.mod)", rollData)
```

* `system.bonuses.maneuverDC` is a stored *string* formula (initial `''`, `src/dataModels/actor/common.ts:292`), joined raw into the expression. It may reference roll data.
* It uses the raw `check.mod` values, not `deterministicBonus`, so ability check bonuses do not count.
* If evaluation throws, the result is `null` (`src/documents/actor/actor.svelte.ts:927-932`).
* Phase F effects on `system.attributes.maneuverDC` are applied after this.

## Spell save DC and spell attack modifier

**Actor-level spell DC**, step D1 (`src/documents/actor/actor.svelte.ts:934-949`):

```
spellDC = getDeterministicBonus(
  "8 + prof + (system.bonuses.spellDC || 0) + abilities[attributes.spellcasting || 'int'].check.mod", rollData)
```

`attributes.spellcasting` is a stored ability key (initial `'int'`, `src/dataModels/actor/common.ts:261`). The system does not derive it from the class. Phase F effects on `system.attributes.spellDC` apply afterwards.

**Per-spell-book DC and modifier**, step S (`src/dataModels/actor/SpellBook.ts:108-138`):

```
ability = book.config.ability; if 'default' → attributes.spellcasting; if falsy → 'int'
stats.dc  = getDeterministicBonus("8 + prof + (bonuses.spellDC || 0) + abilities[ability].check.mod", rollData) || 10
stats.mod = abilities[ability].check.mod
```

* Note the `|| 10`: a result of `0` or `null` becomes 10 (`src/dataModels/actor/SpellBook.ts:126`).
* `stats.mod` is the bare ability modifier. **The system derives no spell attack bonus during prep.** The attack total (d20 + prof + spell mod + attack bonuses) is assembled at roll time ([07](07-roll-time-math.md)). Roll data exposes the book's `stats.mod` as `@spell.mod` / `@spellcasting.mod` for spells (`src/documents/actor/actor.svelte.ts:2143-2150`).
* The sheet footer shows `attributes.spellDC` and puts the per-book DCs in a tooltip (`src/view/sheets/components/actor/ActorSidebarFooter.svelte:20-24`, `src/managers/SpellBookManager.ts:85-97`).
* `SpellBookManager` replaces each `system.spellBooks.<id>` with the `SpellBook` instance (`src/managers/SpellBookManager.ts:28`). That is why `derived.system.spellBooks` carries `stats` and `slug` (slug = `slugify("spellbook-" + name)`, `src/dataModels/actor/SpellBook.ts:103`). Phase F effects can target `system.spellBooks.<id>.stats.dc` (`src/documents/activeEffect/utils/generateExpandedChanges.ts:184`).

## Skills

Step D1, `prepareSkills` (`src/documents/actor/actor.svelte.ts:1176-1248`). There are three loops, in this order.

**1. Proficiency part and ability** (`src/documents/actor/actor.svelte.ts:1181-1195`):

```
skill.mod = proficient == 2 ? 2·prof
          : proficient      ? prof
          : flags.a5e.jackOfAllTrades ? floor(prof / 2)
          : 0
if skill.ability starts with '@attributes.spellcasting': skill.ability = attributes.spellcasting
if skill.ability is empty: skill.ability = CONFIG.A5E.skillDefaultAbilities[key]
```

* `skill.mod` holds **only the proficiency contribution**, not the ability modifier.
* `proficient` is a stored integer 0–2 (`src/dataModels/actor/common.ts:400-406`). The sheet only cycles to 2 when the `5eStyleExpertise` setting is on (`src/view/sheets/components/Skill.svelte:41-55`).
* Jack of all trades is the actor flag `flags.a5e.jackOfAllTrades`, which a grant can set (`src/config/registerGrantsConfig.ts:119`). It applies only to non-proficient skills and rounds down.
* The default abilities are listed in `src/config.ts:1481-1503`. Skills are seeded from that table at creation (`src/dataModels/actor/common.ts:391-394`).

**2. Expertise dice** (`src/documents/actor/actor.svelte.ts:1197-1216`). See [Expertise dice](#expertise-dice) below.

**3. Skill bonus and passive score** (`src/documents/actor/actor.svelte.ts:1218-1247`):

```
skill.deterministicBonus = getDeterministicBonus(
    skill.mod + " + " + getSkillBonusesFormula(key, skill.ability, 'check', includeAbilityBonuses=true),
    rollData) ?? skill.mod
skill.passive = _calculatePassiveScore(key, skill)      // null if it throws
```

`getSkillBonusesFormula(..., 'check', true)` (`src/managers/BonusesManager.ts:257-288`, `src/managers/BonusesManager.ts:690-737`) joins two groups of bonuses:

* The ability's `check`-type bonuses for `skill.ability`, using the same filter as ability checks (`src/managers/BonusesManager.ts:730-736`).
* Every `system.bonuses.skills` entry with a formula whose `context.skills` contains `key`. Entries with `passiveOnly` are left out, and `requiresProficiency` entries need `skill.proficient > 0` (`src/managers/BonusesManager.ts:703-712`). `@original` is replaced by `"0"`, because skills have no stored `value` (`src/managers/BonusesManager.ts:265-266`).

So **`skill.deterministicBonus` = proficiency part + ability-check bonuses + skill check bonuses. It excludes the ability modifier.** The number printed on the sheet is (`src/view/sheets/components/Skill.svelte:57-68`, `src/view/sheets/components/Skill.svelte:81-83`, `src/view/sheets/components/Skill.svelte:136`):

```
if flags.a5e.includeAbilityModifiersForSkills (default true):
    shown = skill.deterministicBonus + abilities[skill.ability].check.mod
else:
    shown = skill.deterministicBonus − getDeterministicBonus(abilityCheckBonuses(skill.ability))
```

The stored `skills.<k>.bonuses.check` (string) and `.bonuses.passive` (number) are **not read** by prep. They survive only as active-effect target keys (`src/config/registerEffectGroupConfig.ts:340-341`).

### Passive scores

`_calculatePassiveScore` (`src/documents/actor/actor.svelte.ts:1251-1266`):

```
passive = getDeterministicBonus(
    "10 + skill.mod + rollData.abilities[skill.ability].check.deterministicBonus + " +
    getSkillBonusesFormula(key, skill.ability, 'passive', includeAbilityBonuses=false),
    rollData)
```

* The ability part is `check.deterministicBonus`, which already holds the modifier plus the ability's check bonuses. That is why the ability bonuses are not added a second time.
* `'passive'` lets `passiveOnly` skill bonuses through and keeps all others, still subject to `requiresProficiency` (`src/managers/BonusesManager.ts:707-709`).
* **Expertise addend** (`src/managers/BonusesManager.ts:271-285`): when `skill.expertiseDice > 0`, a character adds a flat `3`. With the world setting `useNPCExpertisePassiveRulesForCharacters` on, or for NPCs, it adds `expertiseDiceSidesMap[n] / 2` instead (die faces / 2: 2, 3, 4, 5, 6, 10). The map is at `src/config.ts:634-642`.
* Dice in skill bonuses count as 0 here too.

## Expertise dice

An expertise die is stored and derived as a **count** `n` (0–5). The count becomes a die size only for display or rolling: `getExpertiseDieSize(n)` gives 1→d4, 2→d6, 3→d8, 4→d10, 5→d12, ≥6→d20, and anything else → `null` (`src/utils/getExpertiseDieSize.ts:6-21`). The count map is in `src/config.ts:634-642`.

* **Stored base:** the `expertiseDice` field on each skill, ability check/save, attack type, initiative, concentration and death save (`src/dataModels/common.ts:44`). Its field type clamps it to 0–5 (`src/dataModels/fields/ExpertiseDieField.ts:17-29`), and `initial`-phase active effects can raise it.
* **Grants:** every applied `expertiseDice` grant whose `applied.expertiseType` matches, and whose `applied.selected` contains the key (concentration and death ignore `selected`), adds `applied.expertiseCount`. After each addition the running total is clamped to 0–5 with `Math.clamp(acc + count, 0, 5)`. So several sources stack by stepping the die up, and the result caps at d12.

All lines in this table are in `src/documents/actor/actor.svelte.ts`:

| Target | Step | Lines |
| --- | --- | --- |
| skills | D1 | 1197-1216 (clamp at 1212) |
| ability checks / saves | D2 | 1663-1673, 1693-1703 |
| attacks (`meleeWeaponAttack`, ...) | D2 | 1750-1760 |
| concentration | D2 | 1788-1797 |
| death saves | D2 | 1821-1830 |

* The D2 block returns early when the actor has no `rollOverride` and no `expertiseDice` grants at all (`src/documents/actor/actor.svelte.ts:1641`).
* **Initiative** has no grant pass. Its `expertiseDice` is the stored value plus active effects.

## Roll modes and expertise dice other than skills

`prepareRollOverrides`, step D2 (`src/documents/actor/actor.svelte.ts:1621-1831`). Each `rollOverride` grant adds a source to `rollModeCounts.advantages` (`rollMode` 1) or `.disadvantages` (`rollMode` −1). The final mode is (`src/documents/actor/actor.svelte.ts:1624-1639`):

```
if override.value != null: rollMode = override.value
adv = suppressed ? 0 : max(0, advantages.count + [storedRollMode == 1])
dis = suppressed ? 0 : max(0, disadvantages.count + [storedRollMode == -1])
rollMode = sign(adv) − sign(dis)        // 1 advantage, 0 normal, −1 disadvantage
```

Edge case: for ability checks, ability saves, skills and attacks, the code filters roll-override grants only by `applied.overrideType`. It never reads `applied.selected` (`src/documents/actor/actor.svelte.ts:1646-1659`, `src/documents/actor/actor.svelte.ts:1676-1689`, `src/documents/actor/actor.svelte.ts:1708-1723`, `src/documents/actor/actor.svelte.ts:1729-1747`), so one such grant affects every ability, every skill, or every attack type. The Druid 9 sample has a concentration-advantage grant, and its derived `attributes.concentration.rollMode` is 1. How the mode is used is roll-time ([07](07-roll-time-math.md)).

## Armor class

AC is computed in two places: the components in D1 and the total after phase F.

### Item formulas (step E)

`prepareArmorData` on each `object` and `feature` item (`src/documents/item/item.svelte.ts:683`, `src/documents/item/item.svelte.ts:689-713`) rebuilds `system.ac.formula` from the stored `system.ac.baseFormula`:

1. If `maxDex > 0`, every `@dex.mod` and `@abilities.dex.mod` becomes `min(@dex.mod, maxDex)` (`src/documents/item/item.svelte.ts:697-702`).
2. A broken object (`damagedState === 2`, `src/config.ts:83-86`) becomes `10 + max(floor((F − 10) / 2), 1)` for armor, or `max(floor((F) / 2), 1)` otherwise (`src/documents/item/item.svelte.ts:704-710`).
3. If `baseFormula` is empty, the method returns early (`src/documents/item/item.svelte.ts:694`) and the stored `ac.formula` is used as it is.

Item `ac` fields: `baseFormula`, `formula`, `maxDex`, `minStr`, `mode` (initial 2 = OVERRIDE), `requiresNoShield`, `requiresUnarmored`, `grantsDisadvantage` (`src/dataModels/item/common.ts:18-29`). The modes are `ARMOR_MODES = { ADD: 1, OVERRIDE: 2 }` (`src/config.ts:26-29`). The equipped states are `NOT_CARRIED 0, CARRIED 1, EQUIPPED 2` (`src/config.ts:116-120`).

### Components (step D1)

`prepareArmorChanges` (`src/documents/actor/actor.svelte.ts:1105-1161`) is stored as `system.attributes.ac.changes` (`src/documents/actor/actor.svelte.ts:956`):

1. `hasArmor` / `hasShield`: some **equipped** item with a non-empty `ac.formula` has `objectType` `armor` / `shield` (`src/documents/actor/actor.svelte.ts:1087-1103`).
2. Walk the items in collection order and skip an item when any of these holds (`src/documents/actor/actor.svelte.ts:1112-1127`):
   * its `ac.formula` is empty;
   * it is a `feature` in OVERRIDE mode and `hasArmor` (unarmored defenses switch off under armor);
   * `requiresUnarmored && hasArmor`, or `requiresNoShield && hasShield`;
   * it is an `object` that is not equipped (carried does not count);
   * it is `armor` with the `underarmor` material property and an override has already been found.
3. `value = getDeterministicBonus(formula, rollData) ?? 0` (`src/documents/actor/actor.svelte.ts:1129`), then:
   * OVERRIDE mode → `override = change`. A later override replaces an earlier one, so the **last in item order wins** (`src/documents/actor/actor.svelte.ts:1138`).
   * a `shield` whose value is greater than the current best shield → it becomes the shield (`src/documents/actor/actor.svelte.ts:1140-1142`).
   * otherwise → pushed onto `bonuses` (`src/documents/actor/actor.svelte.ts:1144`).
4. The shield, if any, is put at the front of `bonuses`, and `bonuses.value = Σ values` (`src/documents/actor/actor.svelte.ts:1151-1158`).

Shield edge case: with two equipped shields, a later shield with a *higher* value replaces the earlier one and the earlier value is dropped. A later shield with an equal or lower value falls through to `bonuses`, so both add. The result depends on item order.

### Total (step AC, after phase F)

`prepareArmorClass` (`src/documents/actor/actor.svelte.ts:1005-1085`):

```
baseAC = getDeterministicBonus(`${ac.baseFormula}` || '10 + @dex.mod', rollData)
if an active effect overrides ac.value:       // getProperty(actor.overrides, 'system.attributes.ac.value') is not null
    the change is re-applied on top of (override?.value ?? baseAC) + bonuses.value
    override = { name: effect name, mode: OVERRIDE, value: that result }; bonuses = 0
else if an active effect overrides ac.baseFormula:
    override = { name: effect name, mode: OVERRIDE, value: baseAC }  // replaces worn armor
override ??= { name: 'Natural Armor', mode: OVERRIDE, formula: ac.baseFormula, value: baseAC }
ac.value = parseInt((override.value ?? baseAC) + bonuses.value) || 10
```

* With no armor and no effects: `ac.value = baseFormula (default "10 + @dex.mod") + shield + ADD-mode bonuses`.
* With armor: the armor's formula **replaces** the base formula, it is not added to it.
* An AC of 0 becomes 10, because of the `|| 10` (`src/documents/actor/actor.svelte.ts:1083`).
* The value-override path first writes `(override?.value ?? baseAC) + bonuses.value` into `ac.value` (`src/documents/actor/actor.svelte.ts:1025-1029`). It then calls `ActiveEffectA5E.applyChange` with `modifyTarget: true` (`src/documents/actor/actor.svelte.ts:1031-1035`). So an ADD-mode effect on `ac.value` lands on top of the computed AC, and an OVERRIDE-mode effect replaces it. Change semantics are in [09](09-active-effects.md).
* An effect that touches `ac.baseFormula` makes the effect's base formula the override, which **supersedes worn armor** (`src/documents/actor/actor.svelte.ts:1052-1069`).
* The `final` phase can also write `ac.changes.bonuses.value` directly (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:6`).

## Hit points (max)

**Characters**, step D2, `prepareHitPoints` (`src/documents/actor/actor.svelte.ts:1371-1386`):

```
if automateHitPoints is off:
    hp.max = hp.baseMax + hp.bonus + HPbonus
else:
    hp.max = Σ_classes cls.maxHP + con.check.mod × levels.character + hp.bonus + HPbonus

cls.maxHP = Σ hp.levels[L] for every L ≤ levels.character with a truthy value
HPbonus   = getDeterministicBonus(join(each hitPoint bonus formula,
            wrapped as "(f) * @level" when context.perLevel), rollData)
```

* `cls.maxHP` is `prepareMaxHitPoints` (`src/documents/item/item.svelte.ts:660-670`). `HPbonus` is `prepareHitPointBonuses` (`src/documents/actor/actor.svelte.ts:1164-1173`), which uses `src/managers/BonusesManager.ts:176-187` and `src/managers/BonusesManager.ts:418-428`.
* `hp.levels` is a per-class record keyed `"1"`…`"20"` holding the HP gained at that class level (average, rolled, or custom; [03](03-item-schemas.md)). The comparison `level > maxLevel` coerces the string key to a number (`src/documents/item/item.svelte.ts:667`).
* The cut-off is the **character** level, not the class level (`src/documents/item/item.svelte.ts:664`). Stale non-zero entries above a class's current level still count, as long as they are at or below the character level.
* The Constitution part uses `check.mod`, not `deterministicBonus`, multiplied by the total character level (`src/documents/actor/actor.svelte.ts:1382`).
* `@level` in a per-level bonus is `levels.character` (`src/documents/actor/actor.svelte.ts:2196`).
* `prepareHitPointBonuses` also runs in D1 (`src/documents/actor/actor.svelte.ts:951`). For characters its result is overwritten by `prepareHitPoints`, which recomputes `hp.max` and adds the bonuses once more (`src/documents/actor/actor.svelte.ts:1384-1385`). Net effect: the bonuses are counted once.
* Phase F effects on `hp.max` apply afterwards. Prep never clamps `hp.value`.
* **NPCs** (`src/documents/actor/actor.svelte.ts:992-999`): `hp.max = baseMax + bonus + HPbonus`.
* `isBloodied` is `value / max × 100 ≤ 50` (`src/documents/actor/actor.svelte.ts:270-275`).

`averageHP` = `floor(hitDieSize / 2) + 1` (`src/documents/item/item.svelte.ts:238-244`) is used when HP is chosen as "average" at level-up. It is not used in prep.

## Hit dice

Step D2. `HitDiceManager` is built at `src/documents/actor/actor.svelte.ts:964`, and `attributes.hitDice` is merged at `src/documents/actor/actor.svelte.ts:974-977`.

```
per class: hitDice = { current: classLevels − hp.hitDiceUsed, total: classLevels, size: hp.hitDiceSize }
bySize["d"+size] = Σ over classes of that size of { current, total }
system.attributes.hitDice = mergeObject(stored hitDice, bySize)
```

* The per-class values come from `src/documents/item/item.svelte.ts:247-261` and `src/documents/item/item.svelte.ts:280-283`. `bySize` is `src/managers/HitDiceManager.ts:65-80`.
* With `automateHitDice` off (or for NPCs), `bySize` is just the stored `attributes.hitDice` (`src/managers/HitDiceManager.ts:82-88`).
* The merge only overwrites the sizes some class uses. A die size no class uses keeps its stored `{current, total}`.
* `HitDiceManager.value` adds `total − current` per class or per size (`src/managers/HitDiceManager.ts:21-25`, `src/managers/HitDiceManager.ts:30-37`). So despite its name it counts **spent** dice, not available ones. `max` is the sum of totals. The sheet's "available" figure is `computeTotalAvailableHitDice`, which sums `current` over all sizes (`src/utils/computeTotalAvailableHitDice.ts:3-8`).
* Spending dice and recovering them on rest are not prep math ([07](07-roll-time-math.md) and [04](04-resources.md)). For reference, rest recovery restores up to `max(floor(max / 2), 1)` dice, largest first (`src/managers/HitDiceManager.ts:284`, `src/managers/HitDiceManager.ts:291-307`).

## Initiative

No initiative number is derived during prep. `attributes.initiative` stores the `ability` key (default `dex`) and the d20 fields (`src/dataModels/actor/common.ts:125-130`). The formula is built when initiative is rolled (`src/combat/getInitiativeFormula.js:10`, `src/managers/BonusesManager.ts:207-217`, `src/managers/BonusesManager.ts:606-638`); see [07](07-roll-time-math.md). The sheet shows a roll button, not a number (`src/view/sheets/components/actor/ActorInitiative.svelte:22-57`).

## Movement

Step D1, `prepareMovement` (`src/documents/actor/actor.svelte.ts:1269-1300`). The modes are `burrow`, `climb`, `fly`, `swim` and `walk`. Each has a stored `distance` (integer ≥ 0, initial 0) and a `unit` (initial `feet`). The block also has `traits.hover` (`src/dataModels/actor/common.ts:137-191`).

```
for each mode t:
    f = join(movement bonuses whose context.movementTypes contains t,
             first '@original' → stored distance of t)
    if f mentions any movement key as a substring ('walk', 'fly', ..., 'traits'): defer t
    else: b = getDeterministicBonus(f, rollData); if b: distance += b
for each deferred t (object-key order): distance += getDeterministicBonus(f, rollData), unless 0
```

* The bonus formula comes from `src/managers/BonusesManager.ts:219-229` and `src/managers/BonusesManager.ts:640-663`. The deferral test is at `src/documents/actor/actor.svelte.ts:1280`.
* The base is the prepared distance: stored value plus `initial`-phase effects. A character's walk speed normally comes entirely from a heritage movement grant (a bonus with `formula: '30'`) on a stored distance of 0, as in all five samples.
* Deferral lets one mode reference another. The Berserker 9 sample uses it: a swim bonus of `@attributes.movement.walk.distance`. The deferred pass reads the distances as already modified. A deferred mode that references *another deferred* mode depends on key order. The substring test is crude: any formula containing the text "walk" is deferred.
* Units are never converted, and a bonus's own `unit` field is ignored in the arithmetic.
* Phase F effects on `movement.<t>.distance` apply afterwards. The `encumbered` condition is an active effect, not prep math ([09](09-active-effects.md)).

## Senses

Step D1, `prepareSenses` (`src/documents/actor/actor.svelte.ts:1303-1340`). The senses are `blindsight` (plus an `otherwiseBlind` flag), `darkvision`, `tremorsense` and `truesight`, each a `distance` and a `unit` (`src/dataModels/actor/common.ts:192-234`).

* **Same algorithm as movement**, including deferral (`src/documents/actor/actor.svelte.ts:1319`), with one addition. If any matching bonus has `unit: 'unlimited'`, the sense becomes `distance 0, unit 'unlimited'` and its formulas are skipped (`src/documents/actor/actor.svelte.ts:1313-1317`, `src/managers/BonusesManager.ts:231-246`, `src/managers/BonusesManager.ts:665-688`).
* **Phase F effects** on `senses.<s>.distance` are applied **after** the bonus math.
* **In the samples:** the Sorcerer 9, Herald 9 and Berserker 9 samples get their sense from such effects, and the Ranger 9 sample gets darkvision from a senses bonus.

## Exertion (max)

Step D2, `prepareMaxExertion` (`src/documents/actor/actor.svelte.ts:1345-1368`):

```
if the actor has no class item: return stored exertion.max          // automationAvailable, not a flag
pools = applied exertion grants with applied.exertionType == 'pool' → grant.config.poolType
max = 'doubleProf' in pools ? 2·prof : 'prof' in pools ? prof : stored exertion.max
max += getDeterministicBonus(join(system.bonuses.exertion formulas), rollData) ?? 0
```

`doubleProf` beats `prof` whatever the order (`src/documents/actor/actor.svelte.ts:1357-1359`). Exertion bonuses come from `exertionType: 'bonus'` grants, which write into `system.bonuses.exertion` (`src/dataModels/item/Grants/ExertionGrant.ts:89-116`; formula join at `src/managers/BonusesManager.ts:163-174`). The bonuses are skipped entirely when the actor has no class (`src/documents/actor/actor.svelte.ts:1347`). Phase F effects can then modify `attributes.exertion.max`.

## Favor points (Herald, and every other character)

Step D2 (`src/documents/actor/actor.svelte.ts:980-984`): `attributes.favorPoints.max = system.abilities.cha.mod`.

* It is set for **every** character, not only Heralds. A Charisma 5 character gets −3, and nothing clamps it at 0.
* `abilities.cha.mod` exists only because of the `getRollData()` side effect described above, so its value is Charisma `check.mod` as of the last roll-data call in D1/D2. It is never the Charisma check total with bonuses.
* Phase F effects can modify `favorPoints.max` (`src/config/registerEffectGroupConfig.ts:238-239`).

No other class pool is derived in actor prep. Psionic points, Herald dice pools and other class resources are `resource` grants (next section). Spell points are under [Spell slots, spell points, inventions, artifact charges](#spell-slots-spell-points-inventions-artifact-charges).

## Class resources

Step D2, `prepareResources` (`src/documents/actor/actor.svelte.ts:1543-1618`). This note covers only the level lookup; resource types, `max` evaluation and recharge are in [04](04-resources.md).

* Every `resource` grant is included **even when it is not applied** (`src/managers/ActorGrantsManager.ts:40-45`).
* Grants are sorted class → archetype → feature (`src/documents/actor/actor.svelte.ts:1546-1555`).
* Level used: `levels.character` when the granting item is a `feature`. For any other item type it is `levels.classes[item.slug] ?? 1` (`src/documents/actor/actor.svelte.ts:1562-1568`). For an archetype, `item.slug` is the archetype's own slug, so unless it equals the class slug the lookup falls back to level **1**. Background, culture and heritage resources also resolve to 1.
* The reference row chosen is the highest `reference[].level ≤ level` (`src/documents/actor/actor.svelte.ts:1573-1576`, `src/documents/actor/actor.svelte.ts:1594-1597`). It supplies `max` (a formula string evaluated later), `per`, and for dice resources `size`/`denom`.

## Spell slots, spell points, inventions, artifact charges

### Per class (step E)

`prepareCasterData` runs on each class and archetype item (`src/documents/item/item.svelte.ts:594`, `src/documents/item/item.svelte.ts:603`, `src/documents/item/item.svelte.ts:607-657`) and produces `item.casting`:

* If `casterType` is empty or `'none'`, or the class has 0 levels, it uses the archetype's `casting` (`src/documents/item/item.svelte.ts:609-611`). Whether the archetype has been prepared yet in this cycle depends on item order; not determinable from source.
* Otherwise it reads `CONFIG.A5E.casterProgression[casterType]` (`src/config/registerClassesConfig.ts:253-328`). The full tables are in [10](10-config-tables.md).

**Multiplier casters** (`type: 'multiplier'`, always `resource: 'slots'`; `src/documents/item/item.svelte.ts:625-637`):

```
row = SPELL_SLOT_TABLE[ceil(classLevels × multiplier)] ?? []          // single class always rounds UP
skip = round(1 / multiplier) > classLevels
slots[i+1] = (multiplier < 1 && skip && !roundUp) ? 0 : row[i]
```

| casterType | multiplier | roundUp | roundUpMulti | first level with slots (single class) |
| --- | --- | --- | --- | --- |
| `fullCaster` | 1 | – | – | 1 |
| `halfCaster` | 0.5 | – | – | 2 |
| `halfCasterWithFirstLevel` | 0.5 | true | true | 1 |
| `herald` | 0.5 | true | false | 1 |
| `tertiaryCaster` | 0.33 | – | – | 3 |
| `quaternaryCaster` | 0.25 | – | – | 4 |

Source lines: `src/config/registerClassesConfig.ts:255-286`, `src/config/registerClassesConfig.ts:298-305`. The multiplier for the "third caster" is the literal `0.33`, **not** 1/3.

**Reference casters** (`type: 'reference'`) read `config[classLevels]` (`src/documents/item/item.svelte.ts:639-654`):

| casterType | resource | gives |
| --- | --- | --- |
| `warlock5e` | slots | `slots = { [row.level]: row.slots }` (pact slots) |
| `elementalist`, `psion`, `warlockA5e` | points | `points`, `maxLevel`, `multiclassMode: 'ADD'` |
| `artificerA5e` | inventions | `inventions`, `maxLevel` |
| `wielder` | artifactCharges | `charges`, `maxLevel` |

### Combining classes (step D2)

`prepareSpellResources` (`src/documents/actor/actor.svelte.ts:1389-1540`). Line numbers in the comments are in that file.

```
if automateSpellResources is off:                                             // 1395-1408
    every slots[L].max, points.max, inventions.max, artifactCharges.max = its override || 0
    return
reset all of those max values to 0                                            // 1411-1418
group classes by casting: multiplier → slots;                                 // 1428-1437
    else by resource → artifactCharges | inventions | points | additionalSlots

exactly 1 multiplier class:                                                   // 1440-1448
    slots[L].max = override || slotsFromItemCasting[L]     (only for the L the class lists)
more than 1 multiplier class:                                                 // 1478-1494
    total = Σ round(classLevels × multiplier), round = ceil only if roundUp && roundUpMulti, else floor
    slots[L].max = override || SPELL_SLOT_TABLE[total][L−1]
exactly 1 points class:        points.max = override || points                // 1450-1456
more than 1 points class:                                                     // 1497-1509
    points.max = Σ points over classes with multiclassMode 'ADD', each step "override || ..."
exactly 1 inventions / charges class: max = override || value                 // 1458-1475
each additionalSlots class (warlock5e):                                       // 1512-1519
    slots[L].max = override || (slots[L].max + pactSlots)
maxSpellLevel = { [cls.slug]: casting.maxLevel } for classes that have one   // 1533-1539
```

* `override` is a stored per-pool number. Any non-zero override replaces the computed value. With automation on, an override only matters for a slot level the class's casting lists.
* `max` is reset before use, so a stored `max` is ignored while automation is on.
* Two or more classes with inventions, or with charges, get **no** pool at all, because only the `length === 1` case is handled.
* **Crash case:** in the multi-class slot path, `total = 0` makes `SPELL_SLOT_TABLE[0]` undefined, so `.forEach` throws (`src/documents/actor/actor.svelte.ts:1490`). That happens with two half-casters at class level 1 each (`floor(0.5) + floor(0.5) = 0`).
* Multiclass rounding is **floor** (except `halfCasterWithFirstLevel`), while the single-class path rounds **up**. For example, Herald 3 plus Wizard 1 gives `floor(1.5) + floor(1) = 2`, so `SPELL_SLOT_TABLE[2] = [3]`. Rounding up would have given total 3 and `[4, 2]`.
* The Ranger 9 sample's class item has `casterType: 'none'`, so it derives no slots. That comes from the A5E data, not from a code path.
* `spellResources.maxPrepared` is a stored number. `getMaxPreparedSpells` returns it when non-zero. Its formula fallback can never run, because the guard `item.type !== 'class' || item.type !== 'archetype'` is always true (`src/utils/getMaxPreparedSpells.ts:12`), so the fallback is always 0.

## Attunement

Step D2 (`src/documents/actor/actor.svelte.ts:968-971`): `attributes.attunement.current` counts the items with `system.requiresAttunement && system.attuned`, whether or not they are equipped. `attunement.max` is a stored number (initial 3, `src/dataModels/actor/CharacterDataModel.ts:22-25`) that only active effects change. Nothing in prep compares current against max.

## Carrying capacity and encumbrance

Neither value is stored on the actor. The sheet computes both from the prepared actor (`src/view/sheets/components/actor/ActorItemWeightTrack.svelte:9-13`).

```
capacity = abilities[flags.a5e.carryCapacityAbility || 'str'].value
           × sizeMult[traits.size || 'med'] × (flags.a5e.doubleCarryCapacity ? 2 : 1) × 15
           sizeMult: tiny 0.5, sm 1, med 1, lg 2, huge 4, grg 8, titan 16

weight   = Σ over items with no containerId, equippedState CARRIED or EQUIPPED: item.weight × (quantity || 1)
         + 2 × |min(abilityScore − system.supply, 0)|                       // supply beyond the score weighs 2 lb each
         + (trackCurrencyWeight ? Σ all currency counts × 0.02 : 0)

encumbered (display only) when min(weight / capacity × 100, 100) == 100
```

* Capacity is `src/utils/calculateCarryCapacity.ts:3-15`, with the size table at `src/config.ts:418-426`. Weight is `src/utils/calculateInventoryWeight.ts:1-45`.
* The score is the prepared `value`, so `base` bonuses count. `trackCurrencyWeight` is the actor flag `a5e.trackCurrencyWeight`, falling back to the world setting `currencyWeight`.
* A container's `item.weight` is its own weight plus `ContainerManager.weight` (`src/documents/item/item.svelte.ts:321-330`, `src/managers/ContainerManager.ts:150-185`). Items inside containers are skipped at the top level (`src/utils/calculateInventoryWeight.ts:12-22`).
* Two quirks. With `weightlessContents`, `ContainerManager.weight` returns the container's own weight, so `item.weight` counts it twice. And `allItems` flattens nested containers while each nested container also adds its own full weight, so nested contents are counted twice.
* Nothing applies the `encumbered` condition automatically in prep.

## NPC differences (brief)

* **Proficiency:** set from challenge rating in the data model's base prep, `prof = max(2, floor((details.cr + 7) / 4))` (`src/dataModels/actor/NPCDataModel.ts:177-181`).
* **D1:** runs unchanged.
* **HP and hit dice:** `prepareNPCDerivedData` (`src/documents/actor/actor.svelte.ts:992-999`) sets `hp.max = baseMax + bonus + HPbonus` and builds `HitDiceManager` without automation.
* **No D2 steps:** no automated exertion, favor, slots, resources or roll-override grants.

## Checked against samples

**Method.** A throwaway Python script (kept outside the repo) recomputed each quantity from the stored document, `source` in `exports/2026-11-27-a5e-1.5.3/` (the newest set). It used only the formulas in this note and compared each result with the export's `derived.system`, `derived.levels`, `derived.hitDice` and `derived.spellBooks`. The script's model of `getDeterministicBonus` substitutes `@paths`, strips `[flavor]` text, replaces each dice term with 0, and evaluates `+ − × ÷ floor ceil round min max sign abs`. For senses it also applied the samples' `add`/`override` active-effect changes on `senses.*.distance`, counting a passive effect on an object only when the object is equipped (`src/documents/activeEffect/ae.svelte.ts:185-198`). All samples are single-class level 9 at A5E 1.5.3 on Foundry 14.371.

**Result: 780 comparisons (156 per sample), 0 mismatches.**

| Quantity | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 |
| --- | --- | --- | --- | --- | --- |
| `levels` (character, classes) | match | match | match | match | match |
| `prof` | match (4) | match (4) | match (4) | match (4) | match (4) |
| ability `value`, `check.mod`, `mod`, `save.mod`, `check.deterministicBonus`, `save.deterministicBonus` (6 abilities × 6) | match | match | match | match | match |
| `maneuverDC` | match | match | match | match | match |
| `spellDC` | match | match | match | match | match |
| skill `ability`, `mod`, `deterministicBonus`, `passive`, `expertiseDice` (21 skills × 5) | match | match | match | match | match |
| `hp.max` | match | match | match | match | match |
| hit dice by size (`derived.hitDice`) | match | match | match (1 die spent) | match | match |
| movement distances | match | match | match | match | match (deferred swim) |
| senses distances (bonuses + effects) | match | match (effects) | match (effect) | match (bonus) | match (effect) |
| `exertion.max` | match (0, no pool) | match (0) | match (0) | match (`doubleProf` → 8) | match (`doubleProf` → 8) |
| `favorPoints.max` | match (−3) | match | match | match | match |
| `attunement.current` | match | match | match | match | match |
| spell slot `max` (levels 1–9) | match (full) | match (full) | match (herald) | match (none) | match (none) |
| spell book `stats.dc`, `stats.mod` | match | match | match | match | match |
| `ac.value` | match (armor with `maxDex`) | match (underarmor) | match (natural armor) | match (armor; unarmored feature skipped) | match (armor) |

Specific behaviors these samples exercise:

* **Dice → 0.** The Druid 9 sample has a `requiresProficiency` Animal Handling bonus of `+1d4`. `deterministicBonus` stays at the proficiency part, and the passive score is `10 + 4 + 5 = 19`, so the die added nothing. If the formula had been invalid, the passive would be `null`. If dice evaluated to their minimum, it would be 20.
* **Expertise passive +3.** The Druid 9 (Nature), Sorcerer 9 (Performance, Persuasion) and Herald 9 (Insight, Investigation) samples each have a skill expertise grant. Each passive includes the flat +3, including a non-proficient skill (Herald 9 Investigation: `10 + 0 + 0 + 3 = 13`).
* **Deferred formulas.** The Berserker 9 swim bonus references walk, and its derived swim equals walk (30). The Ranger 9 blindsight bonus references blindsight itself and evaluates to 0, so the distance is unchanged.
* **AC.** The Herald 9 sample owns armor and shields but has none equipped, so AC = `10 + dex.mod`. The Ranger 9 sample has a `requiresUnarmored` OVERRIDE feature, skipped because armor is equipped.
* **Effects on unequipped items are inactive.** The Herald 9 sample owns an unequipped helm whose passive effect adds a `passiveOnly` −5 Perception bonus. The derived passive Perception excludes it.
* **Attunement counts unequipped items.** The Herald 9 sample's count of 2 includes an attuned item that is not carried.
* **Concentration roll mode.** The Druid 9 sample's concentration-advantage grant yields `rollMode` 1.
* **Resource reference rows** (spot check, not scripted). In the Herald 9 sample, class resource grants with rows at levels 2/5/9 and 4/8 resolve to the level-9 and level-8 rows.

Not checked, because no sample exercises it or the export does not contain it:

* multiclass slot or point math, spell points, inventions and artifact charges;
* hit-point bonuses and `perLevel`;
* jack of all trades and `proficient: 2`;
* AC active-effect overrides and the shield-ordering cases;
* exertion bonuses;
* roll-override grants other than concentration;
* carrying capacity and encumbrance (not exported);
* NPC prep.

Initiative has no derived number to check.

## Open questions / not determinable from source

* **`Roll` internals (Foundry core behavior, not in this source).** Three behaviors are not determinable from source: how a missing `@path` is substituted, the exact parse of doubled operators, and what happens to dice *inside* function terms (the source TODO says function terms get zeroed, `src/dice/getDeterministicBonus.ts:34`). The samples show only that bare dice terms contribute 0 and that `"+ +"` parses.
* **`super.getRollData()` returning `actor.system`.** This is inferred from the `abilities.<k>.mod` side effect visible in every sample. Foundry core's code is not in this source.
* **Where Foundry v14 applies the `initial` active-effect phase.** A5E only calls `applyActiveEffects('final')` itself (`src/documents/actor/actor.svelte.ts:573`). The `initial` call is Foundry core behavior, not in this source ([09](09-active-effects.md)).
* **Item preparation order.** `prepareArmorChanges` takes the last OVERRIDE and depends on shield order, and the class `casting` fallback to `archetype.casting` depends on whether the archetype has been prepared yet. Both follow the order of the item collection. That order is Foundry core behavior; not determinable from source.
* **Intent of several apparent bugs.** Not determinable from source whether these are intended:
  * roll-override grants ignore `applied.selected` (`src/documents/actor/actor.svelte.ts:1646-1747`);
  * the always-true guard in `getMaxPreparedSpells` (`src/utils/getMaxPreparedSpells.ts:12`);
  * the `SPELL_SLOT_TABLE[0]` crash for multiclass totals of 0 (`src/documents/actor/actor.svelte.ts:1490`);
  * archetype resources resolving to level 1 (`src/documents/actor/actor.svelte.ts:1568`);
  * the container weight double counts (`src/documents/item/item.svelte.ts:321-330`, `src/managers/ContainerManager.ts:150-185`).

  Consumer 3 should reproduce the shipped behavior, not the intent, as long as Foundry's numbers are the source of truth.
* **`persisted: false`.** That fields with this option are not written to the database is Foundry core behavior, not in this source. It is consistent with the samples: the raw stored documents have no `check.mod`, `save.mod` or `hp.max`.
