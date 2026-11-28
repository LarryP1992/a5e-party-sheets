# 07 — Roll-time math

Scope: how A5E builds and evaluates roll formulas when something is rolled (attacks, damage, healing, d20 checks and saves, prompt DCs, crits, roll modes, expertise dice), plus every no-roll helper a macro can call. Read at A5E tag `1.5.3` (commit `140fbef`).

Related notes: rollData keys and `@`-term resolution are in [08](08-getrolldata.md); bonus types and context matching in [05](05-grants-and-bonuses.md); prep-time numbers (ability mods, skill mods, spell DC) in [06](06-derived-calculations.md); the action/roll/prompt schemas in [03](03-item-schemas.md); active-effect change modes in [09](09-active-effects.md); `CONFIG.A5E` tables in [10](10-config-tables.md).

## 1. The big picture: prep time vs roll time

Concept: **derived data vs. evaluated-on-demand data.** Foundry recomputes an actor's derived data (ability mods, skill mods, spell DC) every time the actor loads, a bit like a Salesforce formula field: never saved, always recomputed. Roll formulas are one step further out. They are not stored on the actor at all. They are *assembled* from those derived values plus the action's settings at the moment the user clicks, then handed to Foundry's `Roll` class, which parses the string into "terms" (dice, numbers, operators) and rolls it.

So the enriched export's `derived.system` holds the *ingredients* (`abilities.*.check.mod`, `attributes.prof`, `rolls.attack.*.outgoing`, `bonuses.*`), but no finished to-hit bonus or damage formula. To get those, the macro has to call the same assembly functions the system calls (section 9).

Roll classes the system registers (`src/hooks/init.ts:76-87`):

| `CONFIG.Dice` key | Class | Notes |
|---|---|---|
| `BaseRoll` | `src/dice/rolls/BaseRoll.ts` | adds min/max handling, operator cleanup, `invert`, `simplify` |
| `D20Roll` | `src/dice/rolls/D20Roll.ts` | first term must be a d20; applies roll mode, min/max range, expertise die |
| `DamageRoll` | `src/dice/rolls/DamageRoll.ts` | applies critical configuration |
| `terms.d` | `BaseDie` (`src/dice/terms/BaseDie.ts`) | replaces core `Die` for every `XdY` term; adds `adv`/`dis` modifiers |
| `D20Die`, `termTypes.ExpertiseDie` | `src/dice/terms/D20Die.ts`, `src/dice/terms/ExpertiseDie.ts` | |

Roll mode enum (`src/config.ts:138-142`): `NORMAL: 0`, `ADVANTAGE: 1`, `DISADVANTAGE: -1`.

## 2. The d20 formula builder (`getRollFormula` → `ModifierManager` → `constructD20RollFormula`)

Every d20 roll except tool checks goes through `getRollFormula(actor, rollData, options)` (`src/utils/getRollFormula.ts:16-35`):

1. `new ModifierManager(actor, rollData).getModifiers()` returns an ordered list of `{label, value}` parts (`src/managers/ModifierManager.ts:13-28`).
2. `constructD20RollFormula({actor, rollMode, expertiseDie, minRoll, maxRoll, item, modifiers})` (`src/dice/constructD20RollFormula.ts:24-64`) joins them into a string and parses it through `CONFIG.Dice.D20Roll`.
3. Returns the formula string, or `{rollFormula, terms}` with `{terms: true}` (`src/utils/getRollFormula.ts:33-34`).

Defaults when a field is absent: `rollMode` NORMAL, `expertiseDie` 0, `minRoll` −Infinity, `maxRoll` +Infinity, `item` null (`src/utils/getRollFormula.ts:25-29`).

### 2.1 What `constructD20RollFormula` does

- Gets rollData with `actor.getRollData(options.item)` (`src/dice/constructD20RollFormula.ts:26`). If no item is passed, item-scoped keys (`@item.*`, spellbook-specific `@spell.mod`) are missing (see [08](08-getrolldata.md)).
- Starts with `1d20`, or `1d20r1` when the actor flag `flags.a5e.halflingLuck` is set (`src/dice/constructD20RollFormula.ts:29-30`).
- For each modifier: skips null/falsy/`0` values (`src/dice/constructD20RollFormula.ts:35-37`); parses the value with `new Roll(value.toString(), rollData)` (`src/dice/constructD20RollFormula.ts:42`) so `@`-terms are substituted with numbers at this point; silently drops a part whose parse throws (`src/dice/constructD20RollFormula.ts:43-45`); stamps the part's label as flavor on non-operator terms (`src/dice/constructD20RollFormula.ts:47-49`); keeps `modifier.formula`.
- Joins non-empty, non-`'0'` parts with ` + ` (`src/dice/constructD20RollFormula.ts:55`), builds `new CONFIG.Dice.D20Roll(formula, rollData, {rollMode, expertise, min, max})` (`src/dice/constructD20RollFormula.ts:57`), runs `simplifyOperatorTerms` (`src/dice/constructD20RollFormula.ts:58`), and returns `Roll.getFormula(terms)` plus the terms (`src/dice/constructD20RollFormula.ts:60-63`).

### 2.2 What the `D20Roll` constructor adds

`D20Roll` (`src/dice/rolls/D20Roll.ts:13-20`) converts term 0 into a `D20Die`, then:

- `preprocessFormula()` (`src/dice/rolls/D20Roll.ts:127-141`): any term whose flavor equals the localized "Expertise Die" title is turned back into an `ExpertiseDie`, and `options.expertise` is set from its faces via `expertiseDiceSidesMapInverted` (`src/dice/rolls/D20Roll.ts:130-135`). This is how a formula string round-trips: the expertise die survives as `1dN[Expertise Die]`.
- `configureModifiers()` (`src/dice/rolls/D20Roll.ts:96-125`):
  - `rollMode` defaults to NORMAL (`src/dice/rolls/D20Roll.ts:100`).
  - `min` is raised to at least 10 if `options.specialModes.reliableTalent` (`src/dice/rolls/D20Roll.ts:103`). Nothing in the source sets `reliableTalent` or `elvenAccuracy`; grep finds them only in `src/dice/`. They are unused hooks.
  - `D20Die.applyRollMode` (`src/dice/terms/D20Die.ts:51-63`) sets the die to `1d20` and appends modifier `adv` (or `adv2` with elvenAccuracy) or `dis`. It does **not** write `2d20kh`.
  - `D20Die.applyRange` (`src/dice/terms/D20Die.ts:40-49`) appends `min<N>` / `max<N>` when the value is finite and truthy.
  - When `options.expertise` is non-zero, inserts `+ ExpertiseDie` right after the d20 (`src/dice/rolls/D20Roll.ts:113-121`).

The `adv`/`dis` modifiers are A5E's own (`src/dice/terms/BaseDie.ts:8-12`). At evaluation, `expandRollMode` multiplies the dice count by `count + 1` (`src/dice/terms/BaseDie.ts:40-60`), rerolls (`r`) run first (`src/dice/terms/BaseDie.ts:90-98`), then `rollMode` keeps the highest (adv) or lowest (dis) set and discards the rest (`src/dice/terms/BaseDie.ts:14-38`). So `1d20adv` means "roll 2d20, keep the best", and `1d20r1adv` (halfling luck plus advantage) rerolls 1s before choosing.

`ExpertiseDie` (`src/dice/terms/ExpertiseDie.ts:10-34`): one die; faces come from `A5E.expertiseDiceSidesMap[expertise]` (`src/config.ts:634-642`: 1→d4, 2→d6, 3→d8, 4→d10, 5→d12, 6→d20); expertise is clamped to 1..5 with a UI warning (`src/dice/terms/ExpertiseDie.ts:26-29`). Its `flavor` is always the localized "Expertise Die" title (`src/dice/terms/ExpertiseDie.ts:48-50`).

Resulting formula shape (illustrative): `1d20adv + 1d6[Expertise Die] + 4[Proficiency Bonus] + 3[...]`. Labels become `[flavor]` annotations in the string.

### 2.3 Modifier order per roll type (`ModifierManager`)

| Roll type | Parts in order (null parts dropped) | Source |
|---|---|---|
| `attack` | proficiency (only if `rollData.proficient`) → ability `mod` → action's attack `bonus` → global attack bonuses (only if `rollData.item` is set) → situational | `src/managers/ModifierManager.ts:39-47` |
| `abilityCheck` | ability `mod` → 5e-style Jack of All Trades half-prof (world setting `a5e.5eStyleJackOfAllTrades` AND actor flag) → ability-check bonuses → situational | `src/managers/ModifierManager.ts:30-37`, `src/managers/ModifierManager.ts:112-128` |
| `savingThrow` | save proficiency (ability save, or concentration/death proficiency) → ability `mod` → ability-save bonuses → concentration bonus (only `saveType === 'concentration'`) → situational | `src/managers/ModifierManager.ts:57-65`, `src/managers/ModifierManager.ts:152-171`, `src/managers/ModifierManager.ts:180-187` |
| `skillCheck` | skill `mod` → ability `mod` → skill bonuses → ability-check bonuses → situational | `src/managers/ModifierManager.ts:67-75` |
| `initiative` | initiative bonus → then the skillCheck list, or the abilityCheck list when world setting `a5e.simpleInitiative` is on | `src/managers/ModifierManager.ts:49-55` |

Details:

- Ability part value is `actor.system.abilities[ability].mod` (`src/managers/ModifierManager.ts:108`). Skill part value is `actor.system.skills[skill].mod` (`src/managers/ModifierManager.ts:262`). What those prepared numbers contain is in [06](06-derived-calculations.md).
- Proficiency value is `actor.system.attributes.prof` (`src/managers/ModifierManager.ts:243`).
- Bonus parts call `BonusesManager.getSelectedBonusesFormula(type, ids)` when the caller passed selected ids, otherwise the matching `get…BonusesFormula` (`src/managers/ModifierManager.ts:82-89`, `src/managers/ModifierManager.ts:135-142`, `src/managers/ModifierManager.ts:196-200`, `src/managers/ModifierManager.ts:220-230`, `src/managers/ModifierManager.ts:271-275`). These return formula strings joined with ` + ` (`src/managers/BonusesManager.ts:104-161`). Context matching is in [05](05-grants-and-bonuses.md).
- The global attack bonus label depends on attack type; an unknown type returns null (`src/managers/ModifierManager.ts:202-213`).

## 3. Attack rolls (to-hit)

### 3.1 Attack ability selection (`getAttackAbility`)

`src/utils/getAttackAbility.ts:8-54`, with the action's attack roll `ability` field (schema default `'default'`, `src/dataModels/item/actions/ActionRollsDataModel.ts:34`):

| `ability` | `attackType` | Item property | Result |
|---|---|---|---|
| `spellcasting` | any | — | spellbook ability (`getSpellBookAbility`) |
| `default` | melee/ranged spell | — | spellbook ability |
| `default` | `meleeWeaponAttack` | `finesse` | `dex` if dex mod > str mod, else `str` (ties go to str) |
| `default` | `meleeWeaponAttack` | no finesse | `str` |
| `default` | `rangedWeaponAttack` | `thrown` | `dex` if dex mod > str mod, else `str` |
| `default` | `rangedWeaponAttack` | no thrown | `dex` |
| any explicit key | any | — | that key, unchanged |
| (no attack data) | | | `str` |

Mods compared are `actor.system.abilities.{dex,str}.mod` (`src/utils/getAttackAbility.ts:18-19`). A finesse weapon set to *ranged* attack type falls into the ranged branch (thrown check), not the finesse check.

`getSpellBookAbility` (`src/utils/getSpellBookAbility.ts:3-15`): the item's spellbook (`item.system.spellBook` → `actor.spellBooks.get(id)`) `stats.ability`; if no spellbook or the spellbook ability is `'default'`, falls back to `actor.system.attributes.spellcasting ?? 'int'`.

### 3.2 Proficiency

Proficiency is the attack roll's own boolean `proficient` (schema initial `true`, `src/dataModels/item/actions/ActionRollsDataModel.ts:43`), passed as `attackRoll.proficient ?? true` (`src/managers/RollStateManager.ts:197`, `src/view/components/activationDialog/AttackRollSection.svelte:53`). The object item's `system.proficient` (`src/dataModels/item/ObjectDataModel.ts:119`) is not read by the formula builder; it is only shown as a property tag (`src/utils/view/item/getProperties.ts:18`). Concept: **the action owns its roll settings**; the item-level flag is display data.

### 3.3 Expertise die and roll mode for attacks

`RollStateManager.#prepareAttackRollConfig` (`src/managers/RollStateManager.ts:156-216`) reads `actor.system.rolls.attack[attackType].outgoing` (`src/managers/RollStateManager.ts:161`) and, when exactly one token is targeted, that target's `rolls.attack[attackType].incoming` (`src/managers/RollStateManager.ts:165-168`). Then:

- `RollOverrideManager.resolveExpertiseDie(src, {targetSrc})` (`src/managers/RollOverrideManager.ts:12-60`): **sums** `src.expertiseDice`, the target's `expertiseDice`, and any `others`, clamps to 0..5 (`src/managers/RollOverrideManager.ts:49-53`). Returns `{value, source}` where `source` is an HTML tooltip string.
- `RollOverrideManager.resolveRollMode(src, baseRollMode, {targetSrc})` (`src/managers/RollOverrideManager.ts:66-121`): collects `src.rollMode`, the requested base mode (`options.rollMode ?? NORMAL`, `src/managers/RollStateManager.ts:178`), target and other modes; any advantage plus any disadvantage → NORMAL, otherwise whichever is present (`src/managers/RollOverrideManager.ts:106-113`). This is the 5e "they cancel, no stacking" rule.

The prepared `outgoing.rollMode` / `expertiseDice` already include grants and active effects resolved at prep time (`src/documents/actor/actor.svelte.ts:1726-1761`; effect side: `src/dataModels/fields/RollModeField.ts:32-134`, `src/dataModels/fields/ExpertiseDieField.ts:35-121`). See section 7.

### 3.4 The assembled formula

The dialog's attack section recomputes the formula live with `getRollFormula(actor, {ability, attackBonus: attackRoll.bonus, attackType, expertiseDie, item, proficient, situationalMods, rollMode, selectedAttackBonuses, type: 'attack'}, {terms: true})` (`src/view/components/activationDialog/AttackRollSection.svelte:44-66`). Note it passes `item`.

So to-hit = `1d20` (+`r1` halfling luck) (+`adv`/`dis`) + expertise die + prof (if `proficient`) + attack ability mod + action `bonus` + selected global attack bonuses (+ situational).

Global attack bonuses are filtered by `BonusesManager.prepareAttackBonuses(item, type)` (`src/managers/BonusesManager.ts:379-416`): needs a formula, `context.attackTypes` must include the attack type, and for spells a non-empty `context.spellLevels` must include the spell's level. `getDefaultSelections('attacks', …)` keeps those with a formula whose `default ?? true` (`src/managers/BonusesManager.ts:60-89`).

**Skip-dialog difference (as written).** With `options.skipRollDialog`, the attack data comes from `RollStateManager`'s own `getRollFormula` call (`src/documents/item/item.svelte.ts:1077-1095`), which does **not** pass `item` (`src/managers/RollStateManager.ts:190-204`). `ModifierManager.#getGlobalAttackBonus` returns null without an item (`src/managers/ModifierManager.ts:192`), so actor-level attack bonuses are left out of a skip-dialog attack, and `getRollData(null)` is used for `@`-terms. The dialog path includes them.

### 3.5 Crit threshold

`RollPreparationManager.#prepareAttackRoll` (`src/managers/RollPreparationManager.ts:124-160`):

- Global threshold = actor flag `criticalHitThresholdWeapon` if the attack type contains `Weapon`, else `criticalHitThresholdSpell`; default 20 (`src/managers/RollPreparationManager.ts:136-138`). Both flags are settable by grants/effects (`src/config/registerGrantsConfig.ts:114-115`).
- `critThreshold = min(global, attackRoll.critThreshold ?? 20)` (`src/managers/RollPreparationManager.ts:140`). The lower (better) of the two wins.
- Rolls `CONFIG.Dice.D20Roll.fromTerms(terms)` (`src/managers/RollPreparationManager.ts:142-144`) and sets `isCrit = roll.dice[0].total >= critThreshold` (`src/managers/RollPreparationManager.ts:147`): the kept d20 result only, so expertise dice and bonuses never cause a crit. There is no automatic miss on a natural 1 in this code.

`D20Die.isCritSuccess`/`isCritFail` (`src/dice/terms/D20Die.ts:16-26`) exist but the attack workflow does not use them. `isCritFail` checks `options.critSuccess` for numeric-ness (`src/dice/terms/D20Die.ts:24`), which looks like a copy-paste slip.

### 3.6 Where `abilities.<key>.mod` comes from (affects every d20 builder)

`ModifierManager` and `getAttackAbility` read `actor.system.abilities[key].mod`. That field is declared `persisted: false, initial: 0` (`src/dataModels/actor/common.ts:25-31`), and for creatures **no prep code assigns it** (the only `ability.mod =` is vehicle prep, `src/documents/actor/actor.svelte.ts:735-742`; creature prep sets only `check.mod` and `save.mod`, `src/documents/actor/actor.svelte.ts:881-886`). Yet the Herald 9 and other samples show non-zero `mod` equal to `check.mod`.

The likely mechanism is **shallow-copy aliasing** in `getCreatureRollData`: `const data = { ...super.getRollData() }` (`src/documents/actor/actor.svelte.ts:2089`) copies only the top level, so `data.abilities` is still the actor's own `system.abilities` object (that `Actor#getRollData()` returns `this.system` is Foundry core behavior, not in this source). The reducer then does `acc.abilities[key] = { ...ability, mod: ability.check.mod }` (`src/documents/actor/actor.svelte.ts:2113-2119`), which **replaces each entry of the real `system.abilities`** with a copy whose `mod` is `check.mod`. Prep calls `this.getRollData()` right after setting `check.mod` (`src/documents/actor/actor.svelte.ts:907`), so from then on `abilities.<key>.mod === abilities.<key>.check.mod === floor((value − 10) / 2)`. Concept: in JavaScript, `{...obj}` copies references to nested objects, so writing into a nested object of the "copy" writes into the original.

Practical rule: for the d20 builders, the ability part is the plain ability modifier (ability-check bonuses are added separately as their own part). `@str.mod` in a formula also resolves to `check.mod` (`src/documents/actor/actor.svelte.ts:2115-2116`). Details belong to [08](08-getrolldata.md) and [06](06-derived-calculations.md).

## 4. Damage, healing and generic rolls

### 4.1 The base formula is literal: ability mods are written into it

A damage, healing or generic roll's base formula is `getFormula()` (`src/dataModels/item/actions/ActionRollsDataModel.ts:287-302`, healing `src/dataModels/item/actions/ActionRollsDataModel.ts:375-390`, generic `src/dataModels/item/actions/ActionRollsDataModel.ts:330-345`):

1. If `die.number` and `die.denom` are both set: `"<number>d<denom>"` plus `die.modifiers` joined with no separator (`src/dataModels/item/actions/ActionRollsDataModel.ts:290-295`).
2. Then the `formula` string, joined with ` + ` if there was a die part (`src/dataModels/item/actions/ActionRollsDataModel.ts:298-299`).

There is **no automatic ability modifier on damage**. Compendium items write it into `formula`: across all pack damage/healing rolls, the most common `@`-terms are `@str.mod` (869 uses), `@finesse.mod` (505), `@dex.mod` (193), `@spellcasting.mod` (47), `@prof` (36), `@level` (32), `@classes.<slug>.level` (24), counted from `packs/*/*.json`. `@finesse.mod` is `max(dex.mod, str.mod)` (`src/documents/actor/actor.svelte.ts:2130-2132`), which is how finesse weapons pick the better mod for damage. The packs also contain a few terms that do not exist in A5E rollData (for example `@scale.*`, `@classes.<slug>.levels`, misspelled `@finnese.mod`, `@Mod`), mostly in the `dnd5e-*` packs; how missing terms behave is in [08](08-getrolldata.md).

Character-level and class-level scaling are therefore formula terms (`@level`, `@classes.<slug>.level`, from `getCharRollData`, `src/documents/actor/actor.svelte.ts:2196-2203`), not a scaling mode.

**Versatile** is display-only at roll time: `system.versatile` is a string (`src/dataModels/item/ObjectDataModel.ts:154`) used for the property label (`src/utils/summaries/getVersatileProperties.ts:1-12`) and a tag (`src/documents/item/item.svelte.ts:522-523`). A two-handed versatile damage roll has to be its own action or roll on the item; nothing swaps the die automatically.

Validity (`prepareBaseData`, `src/dataModels/item/actions/ActionRollsDataModel.ts:269-285`): a damage roll is `formulaInvalid` when it has no die and an empty or invalid `formula`, or a non-empty `formula` that fails `Roll.validate`, or an invalid `critBonus`. Invalid rolls are never default-selected (`src/dataModels/item/actions/ActionDataModel.ts:252-264`) and generic/ability rolls with `formulaInvalid` return null at roll time (`src/managers/RollPreparationManager.ts:101`, `src/managers/RollPreparationManager.ts:313`).

### 4.2 `#prepareDamageRoll` step by step

`src/managers/RollPreparationManager.ts:220-293`:

1. **Untyped ("generic") damage bonuses**: those whose `damageType` is empty or `'null'` (`src/managers/RollPreparationManager.ts:299-310`). Each with `context.isCritBonus` goes into the crit-only bonus; the rest become modifiers (`src/managers/RollPreparationManager.ts:233-242`). The crit-only formula is `critBonus` of the roll plus ` + ` the crit-only bonuses (`src/managers/RollPreparationManager.ts:243`).
2. `constructRollFormula({actor, formula: #applyScaling(roll), item, modifiers})` (`src/dice/constructRollFormula.ts:18-47`): same pattern as the d20 builder (parse each modifier with `actor.getRollData(item)`, stamp the label as flavor on terms other than operators and strings, drop parts that throw or are `0`, join with ` + `, parse, `simplifyOperatorTerms`). Returns `{rollFormula}` only.
3. Normal roll: `new DamageRoll(rollFormula, actor.getRollData(item)).evaluate(...)` (`src/managers/RollPreparationManager.ts:261-263`).
4. Crit roll, **always built** whether or not the attack crit: `new DamageRoll(rollFormula, rollData, {isCrit: canCrit ?? true, critical: {...constructCriticalConfig(), baseTerms: roll.terms.map(t => t.results), bonusDamage: critBonusFormula}})` (`src/managers/RollPreparationManager.ts:266-275`). `baseTerms` lets the crit roll reuse the normal roll's dice results so the two rolls agree.
5. Returns `{canCrit, critRoll, damageType, label, userLabel, roll, type: 'damage'}` (`src/managers/RollPreparationManager.ts:283-292`).

**Generic bonuses go into every damage roll.** `prepareRolls` calls `#prepareDamageRoll(roll, {applyGenericBonus: true})` for each damage roll of the action (`src/managers/RollPreparationManager.ts:50-53`), although the doc comment says "folded into the first damage roll" (`src/managers/RollPreparationManager.ts:296-298`). An action with two damage rolls gets each untyped bonus twice.

**Typed damage bonuses** (`damageType` set and not `'null'`) become their own damage rolls with `canCrit: true`, no crit bonus, and no scaling (`src/managers/RollPreparationManager.ts:162-184`); they are added only if the action has at least one damage roll (`src/managers/RollPreparationManager.ts:68-70`).

**Which bonuses are even candidates** (`BonusesManager._prepareGlobalDamageBonuses`, `src/managers/BonusesManager.ts:477-521`, called from `src/managers/RollStateManager.ts:106`; full context rules in [05](05-grants-and-bonuses.md)):

- Only actions **with an attack roll** get global damage bonuses (`src/managers/BonusesManager.ts:485-486`). Save-only spells get none.
- As written, the attack type is read as `attackRoll[0][1]` (`src/managers/BonusesManager.ts:488`), a tuple access copied from the older `prepareGlobalDamageBonuses` (`src/managers/BonusesManager.ts:442`). But `getRollsByType()` returns plain arrays of roll objects (`src/dataModels/item/actions/ActionDataModel.ts:287-290`, `src/utils/groupBy.ts:5-7`), so `[1]` is undefined and the attack type falls back to `'meleeWeaponAttack'` (`src/managers/BonusesManager.ts:498`). A damage bonus whose `context.attackTypes` is non-empty therefore matches as if every attack were a melee weapon attack. Not verified in a live world.
- Default selection: bonuses of type generic/healing/damage with an empty formula are skipped; others are selected if `default ?? true` (`src/managers/BonusesManager.ts:91-102`).

### 4.3 Scaling modes (`#applyScaling`)

`src/managers/RollPreparationManager.ts:486-500`. A damage, healing or generic roll's `scaling.mode` picks the handler; no mode means plain `getFormula()`. The scaling config schema is `{value, number, denom, cap}` plus `mode` and `step` (`src/dataModels/fields/ScalingField.ts:31-39`; `cap` initial 5).

| Mode | Delta used | Source |
|---|---|---|
| `cantrip` | character level tiers (below) | `src/managers/RollPreparationManager.ts:502-549` |
| `spellLevel` | `consumer.level − (consumer.baseLevel ?? item.system.level ?? 1)` | `src/managers/RollPreparationManager.ts:551-560` |
| `spellPoints` | `consumer.points − (consumer.basePoints \|\| 1)`, only if greater | `src/managers/RollPreparationManager.ts:562-571` |
| `artifactCharges` | `consumer.charges − (consumer.baseCharges \|\| 1)`, only if greater | `src/managers/RollPreparationManager.ts:573-582` |
| `actionUses` / `itemUses` | `quantity − baseUses` from that consumer | `src/managers/RollPreparationManager.ts:584-604` |
| `resourceUses` | `quantity − baseUses` of the **first** resource consumer only | `src/managers/RollPreparationManager.ts:606-619` |

The consumer data comes from the activation dialog's `consumptionData` (`src/managers/RollStateManager.ts:295`); with no matching consumer selected, the base formula is used unchanged.

**Resource-based formula** (`#applyResourceBasedScaling`, `src/managers/RollPreparationManager.ts:621-660`): `multiplier = floor(delta / (scaling.step || 1))` (`src/managers/RollPreparationManager.ts:634-635`); if 0, unchanged. Otherwise the result is three parts joined with `+` (no spaces):

1. Scaled die: `number = die.number + multiplier × config.number`; faces = `DICE_SIDES_MAP[clamp(multiplier × config.denom + DICE_SIDES.indexOf(die.denom), 1, config.cap ?? 5)]`, keeping `die.modifiers` (`src/managers/RollPreparationManager.ts:640-648`). `DICE_SIDES = [0,4,6,8,10,12,20,100]`, `DICE_SIDES_MAP` = index → faces (`src/config.ts:100-111`). So `config.denom` is a **step up the die ladder**, not a die size: `1d6` with `denom: 1` becomes d8 after one step. Omitted if it renders as `0d0`/`0d` (`src/managers/RollPreparationManager.ts:651`).
2. The roll's `formula` string, unchanged (`src/managers/RollPreparationManager.ts:652`). Note it is `roll.formula`, not `getFormula()`: the die and the flat part are handled separately.
3. `config.value` parsed as a Roll and `.alter(multiplier, 0, {multiplyNumeric: true})` (`src/managers/RollPreparationManager.ts:653-655`): the extra per-step formula times the multiplier (`alter` is Foundry core; it multiplies dice counts and, with `multiplyNumeric`, numbers).

**Cantrip** (`src/managers/RollPreparationManager.ts:502-549`): `casterLevel = actor.levels.character ?? system.details.level ?? system.attributes.casterLevel` (`src/managers/RollPreparationManager.ts:505-510`). Below 5, unchanged. Multiplier 1 at 5–10, 2 at 11–16, 3 at 17+ (`src/managers/RollPreparationManager.ts:524-527`). Same three-part build, except the face clamp always uses cap 5 because the cantrip path builds `scalingDie` without `cap` (`src/managers/RollPreparationManager.ts:520`, vs `src/managers/RollPreparationManager.ts:630`). Example by these rules: a `1d10` cantrip with `config.number: 1` at character level 9 becomes `2d10`. Compendium cantrips use the `config.value` form instead (die empty, `value: '1d10'`, `number: 0`); see the Druid 9 and Sorcerer 9 rows under "Checked against samples".

The `console.log(result)` at `src/managers/RollPreparationManager.ts:657` prints every scaled formula to the browser console.

### 4.4 Healing and temporary HP

`#prepareHealingRoll` (`src/managers/RollPreparationManager.ts:333-354`): `constructRollFormula` with scaling, no modifiers, evaluated as `CONFIG.Dice.BaseRoll`. `healingType` is `'healing'` or `'temporaryHealing'` (labels from `CONFIG.A5E.healingTypes`, `src/managers/RollPreparationManager.ts:344`). Healing never crits. Healing bonuses are separate rolls, not folded in: those with type `healing` or blank are added if the action has a regular healing roll, `temporaryHealing` bonuses if it has a temp-HP roll (`src/managers/RollPreparationManager.ts:55-60`, `src/managers/RollPreparationManager.ts:72-78`, `src/managers/RollPreparationManager.ts:186-218`). Candidate filtering is `_prepareGlobalHealingBonuses` (`src/managers/BonusesManager.ts:563-604`): healing-type and spell-level context only; for spells the level is `item.system.level || 1` (`src/managers/BonusesManager.ts:571`).

### 4.5 Generic ("other") rolls and tool checks

Generic: `constructRollFormula` with scaling, evaluated as `BaseRoll` (`src/managers/RollPreparationManager.ts:312-331`).

Tool checks do not use `ModifierManager` (`src/managers/RollPreparationManager.ts:422-481`): parts are the ability's `check.mod` (if ability is not `'none'`), proficiency if `system.proficiencies.tools` includes the tool, `BonusesManager.getGlobalAbilityBonusesFormula('check')`, then the roll's `bonus`, built by `constructD20RollFormula` with no roll mode or expertise. Tool proficiency is all-or-nothing here; no tool expertise die is applied.

## 5. Critical hits

### 5.1 Which mode applies

World setting `a5e.critCalculationMode`, default `doubleAllDamage` (`src/settings/settings.ts:454-473`). `constructCriticalConfig()` maps it to a `DamageRoll.CritConfiguration` (`src/dice/damage/constructCriticalConfig.ts:3-47`; unknown → `{}`):

| Setting (English label, `public/lang/en.json:2532-2537`) | Config | Effect (as implemented in `DamageRoll`) |
|---|---|---|
| `doubleAllDamage` ("Double all damage") | `multiplier 2, multiplyDiceTotal, multiplyNumeric` | plain dice reuse the normal roll's results; numeric terms ×2; after evaluation adds one `NumericTerm` = sum of all dice totals × 1, flavor "Crit Damage" |
| `doubleDiceDamage` ("Double dice damage") | `multiplier 2, multiplyDiceTotal` | same, numbers not doubled |
| `doubleDiceQuantity` ("Double dice quantity") | `multiplier 2, multiplyDice` | plain dice `alter(2, 0)`: 2d6 → 4d6, rolled fresh |
| `doubleDiceQuantityAndMods` | `multiplier 2, multiplyDice, multiplyNumeric` | dice count ×2 and numbers ×2 |
| `maxDamage` ("Maximize dice damage") | `maximizeDice` | plain dice evaluated with `maximize: true` |
| `maxDamagePlusRoll` ("Maximize dice damage and roll a second set") | `powerfulCritical` | every non-numeric term keeps its normal result and gains a maximized clone |

### 5.2 The term-by-term rules (`DamageRoll.#applyCriticalTerm`)

`src/dice/rolls/DamageRoll.ts:112-185`, applied in `configure()` when `options.isCrit` (`src/dice/rolls/DamageRoll.ts:29-53`):

1. A dice term whose count is itself a formula (`(@prof)d6`): if deterministic, the count is resolved; if not and the die has modifiers, it is left untouched (`src/dice/rolls/DamageRoll.ts:113-116`).
2. `multiplier = critical.multiplier ?? 1`; `bonusDice` only for term index 0 (`src/dice/rolls/DamageRoll.ts:121-122`; no mode sets `bonusDice`).
3. `NumericTerm`: multiplied only with `multiplyNumeric` (`src/dice/rolls/DamageRoll.ts:124-128`).
4. `powerfulCritical`: clone, evaluate the clone maximized, flavor = the term's flavor lowercased or `'Powerful Critical'`; original gets `baseTerms` results; placed as `term + clone` (`src/dice/rolls/DamageRoll.ts:130-147`).
5. Dice **without modifiers**: `multiplyDice`/`bonusDice` → `alter` (`src/dice/rolls/DamageRoll.ts:150-153`); `maximizeDice` → maximized (`src/dice/rolls/DamageRoll.ts:156`); otherwise reuse `baseTerms` results (`src/dice/rolls/DamageRoll.ts:159-165`).
6. Anything else (dice **with** modifiers such as `2d6r<3`, pools, parenthetical or function terms): if not deterministic and `multiplier − 1 + bonusDice > 0`, add that many clones (`src/dice/rolls/DamageRoll.ts:168-182`). Deterministic non-numeric terms (for example `floor(@level/2)`) are returned unchanged, so they are **not** doubled even in `doubleAllDamage`.
7. `#placeCritical` (`src/dice/rolls/DamageRoll.ts:190-215`) wraps term + clones in parentheses if a neighbour operator is `*`, `/` or `%`, otherwise repeats the preceding sign.
8. After the loop, `critical.bonusDamage` (the roll's `critBonus` plus crit-only generic bonuses) is appended as its own terms (`src/dice/rolls/DamageRoll.ts:41-46`).

After evaluation, `#configurePostEvaluation` (`src/dice/rolls/DamageRoll.ts:75-103`) adds the "Crit Damage" numeric for `multiplyDiceTotal` modes: `sum(die.total for every die in the roll) × max(1, multiplier − 1)` (`src/dice/rolls/DamageRoll.ts:85-97`).

Consequences of the code as written (not verified in a live world):

- In the two `multiplyDiceTotal` modes, **crit-bonus dice are doubled too**, because they are in `this.dice` when the post-evaluation sum runs; crit-bonus flat numbers are not.
- In those modes, a die **with modifiers** gets a clone in step 6 *and* is summed again in the post-evaluation step, so it contributes about four times its normal dice instead of two.
- `maxDamagePlusRoll` also adds a maximized copy of deterministic function terms (step 4 runs before any determinism check).

Reuse of base results relies on the crit roll's terms lining up index-for-index with the normal roll (same `rollFormula`, `src/managers/RollPreparationManager.ts:266`) and on `BaseDie` not re-rolling a die that already has its results (`src/dice/terms/BaseDie.ts:84` loops from `results.length`).

`canCrit: false` on a damage roll sets `isCrit: false` on its crit roll (`src/managers/RollPreparationManager.ts:268`), so its "crit" version equals the normal roll.

### 5.3 Dead code in `src/dice/damage/`

`src/dice/damage/constructCritDamageRoll.js` and the six per-mode helpers (`src/dice/damage/doubleRolledDamage.js`, `src/dice/damage/doubleDiceDamage.js`, `src/dice/damage/doubleDiceQuantity.js`, `src/dice/damage/doubleDiceQuantityAndMods.js`, `src/dice/damage/maxDamage.js`, `src/dice/damage/maxDamagePlusRoll.js`, `src/dice/damage/getBonusCritDamage.js`) are an older implementation; nothing imports `constructCritDamageRoll` (only `constructCriticalConfig` is imported, `src/managers/RollPreparationManager.ts:13`). In it, `src/dice/damage/maxDamage.js` exports a function named `maxDamagePlusRoll` and vice versa. Do not model crits on these files.

### 5.4 How the chat card picks normal vs crit damage

Each damage entry carries both `roll` and `critRoll`. The card is "crit" when its `a5e.isCrit` message flag says so (the user can toggle it, `src/view/chat/ItemCard.svelte:206-211`), otherwise when any attack roll's d20 has an **active** result `>= rollData.critThreshold ?? 20` (`src/view/chat/ItemCard.svelte:26-47`). Then each damage roll with `canCrit` shows `critRoll` (`src/view/chat/components/RollSummary.svelte:124-129`). Concept: **compute both, choose at display time**, so a GM can flip a hit to a crit without re-rolling.

## 6. Checks, saves, initiative, death saves

All of these run `getRollFormula` (section 2) to produce a finished string, then `RollPreparationManager` re-parses that string **without rollData** and evaluates it (ability check as a plain `Roll`, `src/managers/RollPreparationManager.ts:111`; saves and skills as `BaseRoll`, `src/managers/RollPreparationManager.ts:367`, `src/managers/RollPreparationManager.ts:401`). That works because `@`-terms were already replaced by numbers when the modifiers were parsed (section 2.1), and the expertise die survives as `1dN[Expertise Die]`.

| Roll | Entry point | Expertise / roll-mode source | Notes |
|---|---|---|---|
| Ability check | `actor.rollAbilityCheck(key, opts)` (`src/documents/actor/actor.svelte.ts:2563-2636`) | `system.abilities[key].check` (`src/documents/actor/actor.svelte.ts:2645-2648`) | skip-dialog data from `getDefaultAbilityCheckData` (`src/documents/actor/actor.svelte.ts:2638-2668`) |
| Saving throw | `actor.rollSavingThrow(key, opts)` (`src/documents/actor/actor.svelte.ts:2712-2789`) | `system.abilities[key].save`, or `system.rolls.death` when no key (`src/documents/actor/actor.svelte.ts:2798`) | dialog switches to `system.attributes.concentration` for concentration (`src/view/dialogs/actor/SavingThrowRollDialog.svelte:36-41`); the skip-dialog path does not |
| Death save | `actor.rollDeathSavingThrow(opts)` (`src/documents/actor/actor.svelte.ts:2695-2705`) | `system.rolls.death` | calls `rollSavingThrow(undefined, {saveType: 'death'})`; visibility `gm`, or `blind` with setting `a5e.blindDeathSaves` |
| Skill check | `actor.rollSkillCheck(key, opts)` (`src/documents/actor/actor.svelte.ts:2859-2932`) | skill **plus** its ability check's sources as `others` (`src/documents/actor/actor.svelte.ts:2941-2957`); a specialty adds its expertise when `opts.expertiseDice` and `opts.speciality` are given (`src/documents/actor/actor.svelte.ts:2943-2951`) | only roll that passes `minRoll` (section 6.2) |
| Initiative | combatant `_getInitiativeFormula` → `getInitiativeFormula` (`src/combat/getInitiativeFormula.js:10-37`) | `system.attributes.initiative` plus the chosen ability check and skill as `others` (`src/combat/getDefaultInitiativeFormula.ts:15-23`) | ability defaults to `dex` (`src/combat/getDefaultInitiativeFormula.ts:8`) |
| Tool check (action roll) | section 4.5 | none | |

Because `resolveExpertiseDie` **adds** the sources, a skill check's expertise die = skill expertise + ability-check expertise (+ specialty), clamped to 5, i.e. at most a d12.

Part lists come from section 2.3. Notable consequences:

- **Saves**: `prof` is added when `abilities[key].save.proficient` (or `attributes.concentration.proficient` / `attributes.death.proficient` for those types, `src/managers/ModifierManager.ts:155-170`), then the plain ability mod. A concentration save adds `attributes.concentration.bonus` (`src/managers/ModifierManager.ts:180-187`) and does **not** use the CON save proficiency. A death save has no ability part and no ability bonuses (both need an ability key, `src/managers/ModifierManager.ts:100-102`, `src/managers/ModifierManager.ts:131-132`), so it is `1d20` + prof if proficient + situational.
- **Skills**: the skill part is `skills[key].mod`, which prep sets to prof×2 (expertise, `proficient === 2`), prof (proficient), floor(prof/2) (actor flag `jackOfAllTrades`), or 0 (`src/documents/actor/actor.svelte.ts:1181-1185`). The ability mod is a separate part. Skill bonuses and ability-check bonuses are added as separate parts.
- **Ability checks**: half proficiency is added only under the world setting `a5e.5eStyleJackOfAllTrades` plus the actor flag (`src/managers/ModifierManager.ts:112-128`).
- **Initiative skip-dialog bug (as written)**: `getDefaultInitiativeFormula` hands `expertiseDie` to `ModifierManager`, which ignores it, and calls `constructD20RollFormula` without `expertiseDie` (`src/combat/getDefaultInitiativeFormula.ts:25-37`), so the default (no-dialog) initiative formula has **no expertise die**. The dialog path passes it (`src/view/dialogs/actor/InitiativeRollDialog.svelte:116-126`). The initiative roll itself is `Roll.create(formula).evaluate()` (`src/combat/getInitiativeRoll.js:6-11`).

### 6.1 Action rolls of these types

Action rolls (`abilityCheck`, `savingThrow`, `skillCheck`) call the same `actor.getDefault…Data` builders with `situationalMods: roll.bonus` (`src/managers/RollPreparationManager.ts:100-122`, `src/managers/RollPreparationManager.ts:356-420`).

Quirk: `AbilityCheckRollData.prepareBaseData` marks the roll invalid when `bonus` is **empty** (`src/dataModels/item/actions/ActionRollsDataModel.ts:208-209`: `!this.bonus || !Roll.validate(...)`), and `#prepareAbilityCheckRoll` returns null for invalid rolls (`src/managers/RollPreparationManager.ts:101`). An ability-check action roll with no bonus is therefore dropped. Saving-throw and skill rolls only fail on a *non-empty* invalid bonus (`src/dataModels/item/actions/ActionRollsDataModel.ts:417`, `src/dataModels/item/actions/ActionRollsDataModel.ts:446`). `AttackRollData` has the same empty-bonus test (`src/dataModels/item/actions/ActionRollsDataModel.ts:227`), but the attack workflow never reads `formulaInvalid`; the only effect is that the roll is not default-selected (`src/dataModels/item/actions/ActionDataModel.ts:259`), which does not matter for attacks because the attack is taken separately (`src/managers/RollStateManager.ts:67`).

### 6.2 Minimum and maximum d20 results ("reliable talent"-style rules)

The `d20RollModification` schema gives every check/save/attack source `minRoll` (initial 1) and `maxRoll` (initial 20) fields (`src/dataModels/common.ts:54-69`), and active effects can target them (`src/config/registerEffectGroupConfig.ts:9-75`). But only skill checks pass `minRoll` into the builder (`src/documents/actor/actor.svelte.ts:2962`; dialog `src/view/dialogs/actor/SkillCheckRollDialog.svelte:79`), and **nothing passes `maxRoll`**. Ability-check, save and attack `minRoll`/`maxRoll` values have no roll-time effect in 1.5.3.

When passed, `minRoll` becomes the core `min` die modifier (`D20Die.applyRange`, `src/dice/terms/D20Die.ts:40-49`). Because the field defaults to 1, skill formulas carry a harmless `1d20min1`. A skill whose `minRoll` is raised to 10 gives `1d20min10`. Under advantage the `min` applies to each rolled d20 (core `min` modifier semantics; Foundry core behavior, not in this source).

The `D20Roll` `specialModes.reliableTalent` path (`src/dice/rolls/D20Roll.ts:103`) is never set by anything.

The dialog reads `let { minRoll } = options.minRoll ?? skill;` (`src/view/dialogs/actor/SkillCheckRollDialog.svelte:79`): a numeric `options.minRoll` destructures to `undefined`, so a caller-supplied `minRoll` is ignored in the dialog (the skip-dialog path at `src/documents/actor/actor.svelte.ts:2962` honours it).

## 7. Roll-mode and expertise overrides

### 7.1 Prep time: what gets baked into `rollMode` and `expertiseDice`

`actor.prepareRollOverrides()` (`src/documents/actor/actor.svelte.ts:1621-1831`, called at `src/documents/actor/actor.svelte.ts:989`) folds two grant types into the prepared roll sources:

- **`rollOverride` grants** (`src/dataModels/item/Grants/RollOverrideGrant.ts`; applied data `selected`, `total`, `overrideType`, `rollMode`, `src/dataModels/item/Grants/common.ts:61-71`). For each source of the grant's `overrideType` (`abilityCheck`, `abilitySave`, `skill`, `attack`, `concentration`, `death`), a `rollMode` of 1 adds an advantage count, −1 a disadvantage count, each recording the item name as a source (`src/documents/actor/actor.svelte.ts:1646-1659`, `src/documents/actor/actor.svelte.ts:1676-1689`, `src/documents/actor/actor.svelte.ts:1707-1721`, `src/documents/actor/actor.svelte.ts:1729-1742`, `src/documents/actor/actor.svelte.ts:1767-1780`, `src/documents/actor/actor.svelte.ts:1803-1816`).
- **`expertiseDice` grants**: add `expertiseCount` to the matching source, clamped 0..5 (`src/documents/actor/actor.svelte.ts:1663-1673`, `src/documents/actor/actor.svelte.ts:1693-1703`, `src/documents/actor/actor.svelte.ts:1750-1760`, `src/documents/actor/actor.svelte.ts:1788-1797`, `src/documents/actor/actor.svelte.ts:1821-1830`; skills in `prepareSkills`, `src/documents/actor/actor.svelte.ts:1198-1216`).

Then each source's `rollMode` is resolved (`src/documents/actor/actor.svelte.ts:1625-1639`): an `override.value` set by an active effect wins outright; otherwise `sign(advantages) − sign(disadvantages)`, where a `suppressed` side counts as 0 and the stored base `rollMode` adds one to its side. Net: any advantage and any disadvantage cancel; counts don't stack.

**`selected` is ignored for roll-mode grants (as written).** The roll-mode loops filter only by `overrideType`, never by `g.applied.selected` (compare the expertise loops, which do check `selected.includes(key)`, `src/documents/actor/actor.svelte.ts:1666`, `src/documents/actor/actor.svelte.ts:1753`). So a `rollOverride` grant meant for one ability, skill or attack type applies to **all** of them. There is no `initiative` override type in this function. Not verified in a live world.

Active effects reach the same fields through `RollModeField` change handlers: add (+1/−1 counts), downgrade (suppress advantage, optionally add disadvantage), upgrade (suppress disadvantage, optionally add advantage), override (force a mode) (`src/dataModels/fields/RollModeField.ts:32-134`); and `ExpertiseDieField`, which records a source string and then applies the normal numeric change clamped by the field's 0..5 range (`src/dataModels/fields/ExpertiseDieField.ts:17-29`, `src/dataModels/fields/ExpertiseDieField.ts:35-121`). Details in [09](09-active-effects.md).

### 7.2 Roll time: `RollOverrideManager`

`RollOverrideManager` (`src/managers/RollOverrideManager.ts`) only *combines* already-prepared sources at roll time; it never reads grants.

- `resolveExpertiseDie(src, {targetSrc, others})` (`src/managers/RollOverrideManager.ts:12-60`): value = `clamp(src.expertiseDice + target.expertiseDice + Σ others.expertiseDice, 0, 5)`; target and others count only if they carry `expertiseDieSources`. Returns `{value, source}` (source = HTML tooltip, `src/managers/RollOverrideManager.ts:123-145`).
- `resolveRollMode(src, baseRollMode, {targetSrc, others})` (`src/managers/RollOverrideManager.ts:66-121`): looks at `src.rollMode`, the base mode, `targetSrc.rollMode` (only if it has `rollModeCounts`) and each other's `rollMode`; any 1 and any −1 → 0; else 1, −1 or 0. Returns `{value, source}`.

For attacks the target is the single targeted token's `rolls.attack[type].incoming` (`src/managers/RollStateManager.ts:165-168`), which is how "attacks against this creature have advantage" works. With zero or several targets, no target data is used.

What a roll override can force, in total: advantage, disadvantage, or normal on checks, saves, skills, attacks, concentration and death saves; and a 0..5 expertise die. It cannot change bonuses, crit thresholds or min/max results (crit thresholds are actor flags, section 3.5).

## 8. Prompt DCs

A saving-throw **prompt** (the DC a target must beat) has `saveDC: {type, bonus}` (`src/dataModels/item/actions/ActionPromptsDataModel.ts:27-42`; `type` initial `'spellcasting'`; options `spellcasting`, `maneuver`, each ability key, `custom`, `src/config.ts:1165-1170`). The DC is computed when the workflow starts, by `computeSaveDC(actor, item, prompt.saveDC)` (`src/managers/RollStateManager.ts:267-273`) and stored on the prompt copy as `dc`:

`src/utils/computeSaveDC.ts:4-26`:

| `saveDC.type` | Terms |
|---|---|
| `spellcasting` | `getSpellBookDC(actor, item)` |
| `maneuver` | `actor.system.attributes.maneuverDC` |
| ability key (`str`…`cha`) | `8`, `attributes.prof`, `abilities[type].check.mod` |
| `custom` (or anything else) | nothing |

Then `saveDC.bonus` is appended if non-empty, and the whole is evaluated with `getDeterministicBonus(terms.join(' + '), actor.getRollData(item))` (`src/utils/computeSaveDC.ts:21-25`). So `custom` with bonus `13` gives DC 13, and `spellcasting` with bonus `2` gives spell DC + 2. Dice in the bonus are not rolled (section 9.1). Returns `null` with no actor; the workflow uses `?? 0` (`src/managers/RollStateManager.ts:271`).

`getSpellBookDC` (`src/utils/getSpellBookDC.ts:1-11`): the item's spellbook from `actor.system.spellBooks[item.system.spellBook]` → `stats.dc ?? 8`; with no spellbook, `actor.system.attributes.spellDC ?? 8`. The spellbook DC itself is `8 + prof + bonuses.spellDC + ability check.mod`, or 10 if that evaluates to 0 (`src/dataModels/actor/SpellBook.ts:117-127`; prep-time, see [06](06-derived-calculations.md)). Maneuver DC is `8 + prof + bonuses.maneuverDC + max(str, dex check.mod)` (`src/documents/actor/actor.svelte.ts:917-926`).

The prompt's DC is shown on the chat card; the target's save is rolled separately by the target (section 6). The item sheet's DC preview uses the same `computeSaveDC` (`src/view/sheets/components/action/SavingThrowPromptConfig.svelte:17-22`).

## 9. No-roll helpers and the macro recipe

Concept: **module scope vs. global scope.** The system ships as one bundled script, so its internal functions (`getRollFormula`, `computeSaveDC`, `getAttackAbility`, `constructCriticalConfig`, …) are not importable from a macro. A macro can only reach what the system hangs on globals or on documents: `game.a5e.*` (`src/hooks/init.ts:126-181`), `CONFIG.Dice.*` and `CONFIG.A5E` (`src/hooks/init.ts:61-87`), and methods on the actor, item and action objects. The table below marks which is which.

### 9.1 `getDeterministicBonus` (the one evaluator a macro gets directly)

Exposed as `game.a5e.utils.getDeterministicBonus` (`src/hooks/init.ts:176-180`). Source `src/dice/getDeterministicBonus.ts:11-37`.

```ts
getDeterministicBonus(formula: string | number, rollData = {}, options: { strict?: boolean } = {}): number  // can also return null
```

| Input | Behavior | Line |
|---|---|---|
| `null`, `undefined`, blank string, numeric `0` | returns `0` | `src/dice/getDeterministicBonus.ts:16-18` |
| other number | converted to string, then evaluated | `src/dice/getDeterministicBonus.ts:21` |
| `options.strict` | defaults to `false`; the passed object is mutated (`??=`) | `src/dice/getDeterministicBonus.ts:23` |
| construction | `new Roll(formula, rollData)`; Foundry substitutes `@`-terms from `rollData` here (core behavior, not in this source; missing-term handling in [08](08-getrolldata.md)) | `src/dice/getDeterministicBonus.ts:27` |
| invalid formula | if construction throws or `Roll.validate(roll.formula)` fails: shows a **UI error toast** `Invalid roll formula: …` and returns `null` (despite the `number` return type) | `src/dice/getDeterministicBonus.ts:26-32` |
| evaluation | `roll.evaluateSync({ strict })`, **outside** the try block, so anything it throws reaches the caller | `src/dice/getDeterministicBonus.ts:35` |
| result | `result.total ?? 0` | `src/dice/getDeterministicBonus.ts:36` |

Dice: with `strict: false`, Foundry's synchronous evaluation does not roll dice; the in-code TODO "Make it not 0 out full function terms" (`src/dice/getDeterministicBonus.ts:34`) indicates dice count as 0 and a function term that contains dice is zeroed as a whole (exact semantics are Foundry core behavior, not in this source). So `getDeterministicBonus('1d8 + @str.mod', rollData)` gives the flat part (the mod) and `max(1d4, 2)` gives 0. With `strict: true`, a formula with dice should throw instead (core). A5E's `BaseDie` only overrides the *async* path (`src/dice/terms/BaseDie.ts:62-88`), so no A5E dice logic runs here.

Side effects: none on the database, chat or dice; the only one is the toast on an invalid formula (a macro looping over many items can produce many toasts). Safe on a prepared actor; pass `actor.getRollData(item)` so item-scoped terms resolve. The system uses it the same way for DCs, AC, uses maxima and the sheet's `deterministicBonus` fields (callers listed by `grep -rn getDeterministicBonus src`; for example `src/utils/computeSaveDC.ts:25`, `src/documents/actor/actor.svelte.ts:895-913`).

### 9.2 Other no-roll helpers

| Helper | Macro reach | Returns | Side effects / caveats |
|---|---|---|---|
| `simplifyOperatorTerms(terms)` (`src/dice/simplifyOperatorTerms.ts:12-36`) | internal | new term array: drops a trailing operator, `+ -` → `-`, `- -` → `+`, drops `+` after `+`, `*`, `/` | pure. `BaseRoll#simplifyOperatorTerms` (`src/dice/rolls/BaseRoll.ts:85-114`) is the same logic as a method, run before every `BaseRoll` evaluation (`src/dice/rolls/BaseRoll.ts:26-40`) |
| `simplifyDiceTerms(terms)` (`src/dice/simplifyDiceTerms.js:3-81`) | internal | merges same-size dice (same flavor) into one `Die` with combined results; skips formulas with `*` or `/` | marks every term `_evaluated = true`. Only used by the dead crit code and a commented-out line (`src/managers/RollPreparationManager.ts:343`) |
| `constructD20Term` (`src/dice/constructD20Term.ts:1-16`) | internal | `'1d20'`/`'2d20'` + `r1` + `min<N>` + `kh`/`kl` | **unused** anywhere; the live path uses `adv`/`dis` (section 2.2) |
| `src/dice/d20Roll.js` | type import only (`src/interfaces/A5eGame.interface.ts:33`) | — | legacy class, not registered; `game.a5e.dice.D20Roll` is the new `src/dice/rolls/D20Roll.ts` (`src/hooks/init.ts:25`, `src/hooks/init.ts:141-143`) |
| `getRollFormula`, `constructD20RollFormula`, `constructRollFormula` | internal | formula string (and terms) | pure; build `D20Roll`/`Roll` objects but never evaluate them |
| `new game.a5e.managers.ModifierManager(actor, rollData).getModifiers()` (`src/managers/ModifierManager.ts:8-28`; exported in `src/managers/index.ts:10`, `src/managers/index.ts:30`) | **global** | ordered `{label, value}` parts (section 2.3) | pure. Pass `item` for attacks or the global attack bonus is dropped (`src/managers/ModifierManager.ts:192`) |
| `game.a5e.managers.RollOverrideManager.resolveExpertiseDie / resolveRollMode` | **global** | `{value, source}` | pure |
| `new game.a5e.managers.RollStateManager(item, actionId, {})` (`src/managers/RollStateManager.ts:29-39`) | **global** | `.state` with `config.attackRoll` = `{ability, bonuses, expertiseDie, rollMode, formula: {rollFormula, terms}, selectedAttackBonuses}` (`src/managers/RollStateManager.ts:206-215`), `damageBonuses`, `healingBonuses`, `config.defaults` | reads `game.user.targets` (one targeted token mixes in target modes and `@target` data, `src/managers/RollStateManager.ts:165-168`, `src/documents/actor/actor.svelte.ts:2168-2173`); sets `defaultLabel` on in-memory bonus objects; no writes. Its `formula` omits global attack bonuses (section 3.4) |
| `rsm._preparePostDialogState(data)` (`src/managers/RollStateManager.ts:243-303`) | **global** (via the instance) | state whose `prompts` carry a computed `dc` (`src/managers/RollStateManager.ts:267-273`) | pure; needs `data.selectedPrompts` etc. (recipe below) |
| `actor.getDefaultAbilityCheckData(key, opts)` / `getDefaultSavingThrowData(key, opts)` / `getDefaultSkillCheckData(key, opts)` (`src/documents/actor/actor.svelte.ts:2638-2668`, `src/documents/actor/actor.svelte.ts:2791-2822`, `src/documents/actor/actor.svelte.ts:2934-2986`) | **document method** | `{rollFormula, expertiseDie, rollMode, visibilityMode}` (+ `abilityKey` for skills) | pure; these are exactly what `skipRollDialog` rolls |
| `attackRoll.getFormula()` (`src/dataModels/item/actions/ActionRollsDataModel.ts:230-255`), via `item.actions.get(id).rolls[rollId]` | **document data** | d20 formula string, used for item summaries (`src/utils/summaries/getAttackRollLabel.ts:4-11`) | pure, but: reads `outgoing.experiseDice` (typo, `src/dataModels/item/actions/ActionRollsDataModel.ts:248`), so the expertise die is **never** included; passes no `item`, so global attack bonuses are **never** included; includes the prepared roll mode as `adv`/`dis` |
| `damageRoll.getFormula()` / healing / generic (`src/dataModels/item/actions/ActionRollsDataModel.ts:287-302`, `src/dataModels/item/actions/ActionRollsDataModel.ts:375-390`, `src/dataModels/item/actions/ActionRollsDataModel.ts:330-345`) | **document data** | raw base formula with `@`-terms unresolved, no scaling, no bonuses | pure; the item summary shows this raw string (`src/utils/summaries/getDamageLabel.ts:3-5`) |
| `actor.BonusesManager.getAttackBonusFormula(item, type)`, `getDefaultSelections(...)`, `getSelectedBonusesFormula(type, ids)`, `_prepareGlobalDamageBonuses(item, action.getRollsByType())`, `_prepareGlobalHealingBonuses(...)` (`src/managers/BonusesManager.ts:60-161`, `src/managers/BonusesManager.ts:477-604`) | **document property** | formula strings / `[id, bonus]` arrays | set `defaultLabel` in memory; damage attack-type quirk in section 4.2 |
| `new CONFIG.Dice.D20Roll(formula, rollData, {rollMode, expertise, min, max})` | **global** | `.formula` = the configured d20 string | constructing does not roll |
| `new CONFIG.Dice.DamageRoll(formula, rollData, {isCrit: true, critical})` | **global** | `.formula` = crit-adjusted string (dice multiplied, numbers doubled, maximized terms already numeric) | constructing does not roll random dice (`maximizeDice`/`powerfulCritical` evaluate clones with `maximize: true` at construction, `src/dice/rolls/DamageRoll.ts:130-147`, `src/dice/rolls/DamageRoll.ts:156`); the `multiplyDiceTotal` "Crit Damage" term is only added after evaluation (`src/dice/rolls/DamageRoll.ts:85-97`), so it is **not** in the string |
| `game.settings.get('a5e', 'critCalculationMode')` | **global** | the crit mode key (section 5.1) | the mode → config table must be copied into the macro (not exposed) |
| Combatant `_getInitiativeFormula({skipRollDialog: true})` (`src/hooks/init.ts:246`, `src/combat/getInitiativeFormula.js:10-13`) | needs a Combatant | initiative formula string | async; omits the expertise die (section 6) |

**Not safe for an export macro** (they roll dice, post chat, or spend resources): `RollPreparationManager#prepareRolls` (evaluates every roll, `src/managers/RollPreparationManager.ts:37-81`), `rsm.startWorkflow` (also consumes resources and toggles concentration, `src/managers/RollStateManager.ts:308-329`, `src/managers/RollStateManager.ts:340-361`), `item.activate`, and the `actor.roll*` methods.

### 9.3 Recipe for the export macro

Assumptions: `actor` is the prepared actor, `item` an owned item, `actionId` one of `item.actions`. Clear the user's targets first (`game.user.targets`) so no target data leaks in. Code is a sketch to adapt, not tested in Foundry.

**To-hit bonus of action X on item Y, without rolling:**

```js
const action = item.actions.get(actionId);
const attack = action.getRollsByType().attack?.[0];            // first attack roll is the one used
const rollData = actor.getRollData(item);
const cfg = new game.a5e.managers.RollStateManager(item, actionId, {}).state.config.attackRoll;
const parts = new game.a5e.managers.ModifierManager(actor, {
  ability: cfg.ability, attackBonus: attack.bonus, attackType: attack.attackType, item,
  proficient: attack.proficient ?? true, selectedAttackBonuses: cfg.selectedAttackBonuses, type: 'attack',
}).getModifiers();
const flat = parts.map((p) => p.value).filter((v) => v && v !== '0').join(' + ');
const toHit = game.a5e.utils.getDeterministicBonus(flat, rollData);   // number; dice in bonuses count 0
const formula = new CONFIG.Dice.D20Roll(['1d20', flat].filter(Boolean).join(' + '), rollData,
  { rollMode: cfg.rollMode, expertise: cfg.expertiseDie }).formula;    // display string
```

This mirrors the dialog path (`src/view/components/activationDialog/AttackRollSection.svelte:44-66`). Record `cfg.ability`, `cfg.rollMode`, `cfg.expertiseDie`, `toHit`, `formula`, and `critThreshold = min(actor flag, attack.critThreshold ?? 20)` (section 3.5). The real builder parses each part separately and silently drops a part that fails to parse (`src/dice/constructD20RollFormula.ts:39-45`); joining first means one bad part makes `getDeterministicBonus` return `null`, which is a useful signal to log. Halfling luck adds `r1` in the real builder (`src/dice/constructD20RollFormula.ts:29-30`).

**Damage formula of a damage roll, without rolling:**

```js
for (const r of action.getRollsByType().damage ?? []) {
  const base = r.getFormula();                                   // '1d8 + @str.mod'
  const resolved = new Roll(base, rollData).formula;             // '1d8 + 3' (core @-substitution)
  const flat = game.a5e.utils.getDeterministicBonus(base, rollData);
  // record r.damageType, r.canCrit, r.critBonus, r.scaling.mode, base, resolved, flat
}
```

Then add the generic bonuses that would be folded in (untyped `damage` bonuses from `actor.BonusesManager._prepareGlobalDamageBonuses(item, action.getRollsByType())` with `default ?? true`; only when the action has an attack roll; mind the attack-type quirk) and list typed bonuses as separate rolls (section 4.2). For `scaling.mode === 'cantrip'` the base formula is **not** what is rolled at character level 5+; the cantrip rule (section 4.3) has no public helper, so either reproduce it in the macro or store `levels.character` plus `r.die`, `r.formula`, `r.scaling` and let the site compute it. Other scaling modes only apply when a higher slot or more uses are chosen at cast time, so the base formula is the right "at base level" value.

For a crit version, build `new CONFIG.Dice.DamageRoll(resolved, rollData, {isCrit: r.canCrit, critical: {...CRIT_TABLE[mode], bonusDamage: r.critBonus}}).formula` with `CRIT_TABLE` copied from `src/dice/damage/constructCriticalConfig.ts:3-31`, and note separately when the mode adds the post-evaluation dice total.

**Save DC of the action's prompts, without rolling:**

```js
const rsm = new game.a5e.managers.RollStateManager(item, actionId, {});
const post = rsm._preparePostDialogState({
  selectedPrompts: Object.values(action.prompts ?? {}).map((p) => p.id),
  selectedRolls: [], selectedConsumers: [], selectedDamageBonuses: [], selectedHealingBonuses: [],
  effects: [], consumptionData: {}, attack: {},
});
// post.prompts → plain objects; savingThrow prompts have .dc from computeSaveDC
```

Or reproduce `computeSaveDC` (section 8) with `getDeterministicBonus`. The `dc` on the prepared prompt object in an export is the schema initial 0 (`src/dataModels/item/actions/ActionPromptsDataModel.ts:29`), not the real DC.

**Checks, saves, skills:** `actor.getDefaultSkillCheckData('ath').rollFormula` (likewise ability check and save) is the exact skip-dialog formula; `getDeterministicBonus(thatFormula, {})` gives its flat total, because the `@`-terms are already numbers and dice count 0. The prepared `deterministicBonus` fields ([06](06-derived-calculations.md)) are the sheet's equivalent.

**What to add to the enriched export** so the site can show and later re-derive these numbers: per action, `attack: {ability, toHit, formula, rollMode, expertiseDie, critThreshold}`; per damage/healing roll, `{base, resolved, flat, damageType|healingType, canCrit, critBonus, scaling}`; per saving-throw prompt, `{ability, dc, onSave}`; and once per export, the world settings `a5e.critCalculationMode`, `a5e.simpleInitiative`, `a5e.5eStyleJackOfAllTrades`, plus the actor flags `flags.a5e.criticalHitThresholdWeapon`, `criticalHitThresholdSpell`, `halflingLuck`, `jackOfAllTrades` (the raw export already carries the flags when set).

## 10. Custom roll functions (`registerLogicRollFunctions`)

`src/config/registerLogicRollFunctions.ts:2-25`, called from the `setup` hook (`src/hooks/setup.ts:13`). It adds functions to the global `Math` object, which Foundry's roll parser treats as callable function terms (`floor(...)`, `max(...)` work the same way; Foundry core behavior, not in this source). All return `1`/`0` except `pick`/`unless`:

| Function | Returns |
|---|---|
| `eq(a,b)`, `ne(a,b)` | strict `===` / `!==` → 1 or 0 |
| `gt`, `gte`, `lt`, `lte` | numeric comparison → 1 or 0 |
| `not(a)` | 1 if `a` is falsy |
| `and(...args)`, `or(...args)` | 1 if every / any arg truthy |
| `pick(cond, then = 1, otherwise = 0)` | `then` if cond truthy, else `otherwise` |
| `unless(cond, then = 1, otherwise = 0)` | `otherwise` if cond truthy, else `then` |

Example use: `pick(gte(@level, 11), 2, 1)d8`. Because these are deterministic functions they evaluate cleanly in `getDeterministicBonus` (section 9).

## Checked against samples

Samples: `exports/2026-11-27-a5e-1.5.3/`, all five level-9 characters, `meta.systemVersion` 1.5.3 (matches this reference). The enriched export holds **no roll-time values** (no to-hit, no resolved damage, prompt `dc` is the schema initial 0), so the checks below are (a) the prep-time ingredients the roll builders read, and (b) formulas computed by this note's rules from those ingredients, which could not be compared with a Foundry-computed value. The macro additions listed at the end of section 9.3 would make (b) checkable. Script kept outside the repo (scratchpad).

| # | What was compared | Samples | Result |
|---|---|---|---|
| 1 | `derived.system.abilities.<k>.mod` vs `.check.mod` (section 3.6) | all 5, 6 abilities each | equal in 30/30, and equal to `floor((value − 10) / 2)`; supports the aliasing explanation (nothing else writes `mod`) |
| 2 | spellbook `stats.dc` vs `8 + prof + check.mod` of the book's ability (`'default'` → `attributes.spellcasting`), and vs `attributes.spellDC` (section 8) | all 5 (one book each) | 5/5 match (DCs 17, 17, 16, 12, 13); `bonuses.spellDC` empty in all |
| 3 | `attributes.maneuverDC` vs `8 + prof + max(str, dex check.mod)` | all 5 | 5/5 match (15, 13, 17, 17, 17); `bonuses.maneuverDC` empty |
| 4 | `maneuver`-type prompts (Grapple, Grab On, Overrun, Disarm, Knockdown) computed by `computeSaveDC` | all 5 | each equals that actor's maneuver DC; export `prompt.dc` = 0 for every prompt (not prepared until roll time) |
| 5 | `spellcasting`-type prompts | Druid 9 (Battering Wind, Animal Friendship), Sorcerer 9 (Slow, Corpse Explosion), Herald 9 (Explosive Strength; Divine Sense, a feature with no spellbook) | spells → their spellbook DC; the feature falls back to `attributes.spellDC` 16, per `src/utils/getSpellBookDC.ts:9` |
| 6 | `custom` prompts | object items with bonus `'13'`, `'15'`, `'10'`; a maneuver with bonus `'@maneuverDC'` (Berserker 9) | DC = the bonus (13, 15, 10; the `@maneuverDC` one resolves to 17 via `src/documents/actor/actor.svelte.ts:2136`). The Druid 9's Charm Monster has `custom` with an **empty** bonus, so its DC computes to **0**; the compendium entry is the same (`packs/spells/charm-monster.json`), and 26 save prompts across `packs/` have `custom` + empty bonus |
| 7 | `formulaInvalid` on attack rolls vs the empty-bonus rule (section 6.1) | all 5 | 43 attack rolls with `bonus: ''` all `formulaInvalid: true`; 4 with non-empty bonus (`'1'`, `'2'`) all `false`; matches `src/dataModels/item/actions/ActionRollsDataModel.ts:227` |
| 8 | `formulaInvalid` on `abilityCheck` action rolls | all 5 | 3 with empty bonus all `true`; 66 with a bonus all `false`; matches `src/dataModels/item/actions/ActionRollsDataModel.ts:209` |
| 9 | roll-mode / expertise ingredients | all 5 | every `rolls.attack.*.outgoing` is `rollMode 0, expertiseDice 0`; no `flags.a5e` crit-threshold, halfling-luck or jack flags set; every skill `minRoll` 1 (so skill formulas would carry `min1`); skill expertise dice present on some skills (d4 level) |

Formulas computed by the rules (to-hit = `1d20 + prof + ability mod + action bonus + default-selected global attack bonuses`; damage = `getFormula()` with `@`-terms resolved from the prepared values; all samples have prof 4):

| Sample | Roll (system names) | Rule exercised | Computed |
|---|---|---|---|
| Druid 9 | Quarterstaff | `default`, melee, no finesse → STR | to-hit `1d20 + 4 + 1`; damage `1d6 + @str.mod` → `1d6 + 1` |
| Druid 9 | Shillelagh (spell, `meleeWeaponAttack`, ability `spellcasting`) | spellcasting ability on a weapon-type attack → WIS | `1d20 + 4 + 5`; `1d8 + @spellcasting.mod` → `1d8 + 5` |
| Druid 9 | Venomous Sting (cantrip; die empty, formula `1d8`, scaling `value: '1d8'`, `number 0`, `denom 0`) | cantrip scaling at level 9 (multiplier 1) | `0d4+1d8+1d8`, i.e. 2d8; the `0d4` appears because `die.denom` is unset and the face index clamps to 1 (`src/managers/RollPreparationManager.ts:531-542`); a `0d4` term contributes 0 |
| Sorcerer 9 | Dagger (finesse; DEX 1 > STR −1) | finesse → higher of DEX/STR | `1d20 + 4 + 1`; `1d4 + @finesse.mod` → `1d4 + 1` |
| Sorcerer 9 | Fire Bolt (cantrip, same scaling shape as above with `1d10`) | spell attack → CHA; cantrip scaling | `1d20 + 4 + 5`; `0d4+1d10+1d10` (2d10) |
| Herald 9 | Greataxe | melee → STR | `1d20 + 4 + 5`; `1d12 + 5` |
| Herald 9 | Lay on Hands (healing, scaling `itemUses`) | resource-based scaling; base formula `1` | `1` per use at base; scales with uses spent (section 4.3) |
| Ranger 9 | Scimitar (finesse; DEX 5 > STR 3) | finesse | `1d20 + 4 + 5`; `1d6 + 5` |
| Ranger 9 | Ring Blade, melee action vs ranged action (`thrown`) | thrown only matters on the ranged branch | melee `1d20 + 4 + 3` (STR); ranged `1d20 + 4 + 5` (DEX) |
| Ranger 9 | Claws (feature) | to-hit and damage abilities are independent | to-hit uses STR (`1d20 + 4 + 3`) while its damage formula says `@dex.mod` (`1d4 + 5`) |
| Ranger 9 | one actor attack bonus (formula `1`, `attackTypes` melee weapon + ranged spell, `default: false`) | default selection | not selected by default (`src/managers/BonusesManager.ts:86`), so excluded unless ticked in the dialog |
| Berserker 9 | Greatsword +1 (action bonus `1`, crit threshold 19) | action bonus and per-roll crit threshold | `1d20 + 4 + 5 + 1`; `2d6 + @str.mod + 1` → `2d6 + 5 + 1`; crits on a kept d20 of 19+ (`min(20, 19)`) |
| Berserker 9 | Rage (feature) | temp-HP healing roll from a resource term | `@resource.rage-hit-points` (resource rollData, see [04](04-resources.md) / [08](08-getrolldata.md)) |
| Herald 9 | Shield, Tower bash action (explicit `ability: 'str'`, `proficient: false`) | explicit ability; proficiency off | `1d20 + 5` |
| Ranger 9 | a non-compendium weapon with `critThreshold` 21 | threshold above 20 | `min(20, 21)` = 20, no effect |

None of the samples has a global damage bonus, so the generic-bonus and attack-type quirks in section 4.2 could not be exercised.

## Open questions / not determinable from source

1. **Foundry core behavior relied on but not in this source**: that `Actor#getRollData()` returns `this.system` (the aliasing in section 3.6); how `new Roll(formula, data)` substitutes and reports missing `@`-terms; what `evaluateSync({strict: false})` does with dice and with function terms containing dice; whether `Roll#evaluate` skips terms already marked `_evaluated` (crit `baseTerms` reuse); `DiceTerm#alter`; the `min`/`max` die modifiers under advantage; `Roll.fromTerms`. Settle these against Foundry v14 source or by experiment in the live world.
2. **Likely bugs, as written, not verified live** (worth a test in Foundry before the site copies the behavior): skip-dialog attacks drop global attack bonuses (3.4); damage-bonus `attackTypes` context compares against `'meleeWeaponAttack'` always (4.2); untyped damage bonuses apply to every damage roll (4.2); modified dice (`r`, `kh`…) are counted about four times on a crit in the two `multiplyDiceTotal` modes, and crit-bonus dice are doubled (5.2); `rollOverride` grants ignore `selected` (7.1); skip-dialog initiative omits the expertise die (6); `AttackRollData.getFormula()` reads `experiseDice` (9.2); ability-check action rolls with an empty bonus are dropped (6.1); `minRoll`/`maxRoll` work only for skills (6.2); `D20Die.isCritFail` tests `critSuccess` (3.5); `ExpertiseDie.isValid` tests faces 1..5 (`src/dice/terms/ExpertiseDie.ts:52-54`) although faces are 4..20, so only a d4 expertise die reports valid (no caller in the roll path reads it).
3. **Cantrip `0d4` term** (sample check, Druid 9 and Sorcerer 9 cantrips): by the rules a cantrip whose `die` is empty yields a leading `0d4`. Whether Foundry renders or rolls it visibly is not determinable from source.
4. **`ExpertiseDieField` clamping**: the field declares `min 0, max 5` (`src/dataModels/fields/ExpertiseDieField.ts:17-29`) and defers to the core `NumberField` change handlers; whether an effect pushing it above 5 is clamped at apply time is core behavior.
5. **Damage bonus `context`** passed to `#prepareDamageRoll` for typed bonuses (`src/managers/RollPreparationManager.ts:170-180`) is accepted but unused inside the method; whether it was meant to drive anything is not determinable.
6. **Spellbook lookups differ**: `getSpellBookAbility` uses `actor.spellBooks.get(id)` (`src/utils/getSpellBookAbility.ts:9`), `getSpellBookDC` uses `actor.system.spellBooks[id]` (`src/utils/getSpellBookDC.ts:7`). Both resolve to the same prepared spellbook because `SpellBookManager` writes its instances back into `system.spellBooks` (`src/managers/SpellBookManager.ts:28`); flagged only because a rewrite should not assume the raw stored spellbook has `stats`.
7. **Not covered here, belongs elsewhere**: what `@`-terms exist and how unresolved ones fail ([08](08-getrolldata.md)); bonus context matching details ([05](05-grants-and-bonuses.md)); how ability, skill and DC numbers are prepared ([06](06-derived-calculations.md)); resource consumption and the uses/charges that feed scaling ([04](04-resources.md)); the `[[/roll]]`-style enrichers that also evaluate formulas ([11](11-rich-text-enrichers.md)).
