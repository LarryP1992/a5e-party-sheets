# 10 — Config tables (`CONFIG.A5E`)

Scope: every key on `CONFIG.A5E` (from `src/config.ts` and `src/config/*`), how its labels get localized, and the exact numbers in the numeric tables. Read at A5E tag `1.5.3` (commit `140fbef`).

All paths are relative to the A5E repo root. Related notes: grant/bonus/context config usage is in [05](05-grants-and-bonuses.md), the slot and progression math in [06](06-derived-calculations.md), roll-time formulas in [07](07-roll-time-math.md), active-effect and condition config in [09](09-active-effects.md), and the `Compendium.a5e.*` UUIDs that some config values hold in [14](14-compendium-packs.md).


---

## 1. How `CONFIG.A5E` is built

**Concept: a config registry.** Foundry gives every system a global `CONFIG` object. A system hangs its own lookup tables there so that sheets, data models and modules all read one shared copy. Salesforce comparison: Custom Metadata Types or picklist definitions. The data model stores a short API name (`"dex"`), and the UI asks the registry for its label.

| Step | When | What happens | Source |
|---|---|---|---|
| 1 | module load | `src/config.ts` declares about 150 `const` tables, then calls the `register*Config()` functions. Each one returns a plain object. | `src/config.ts:26-2375` |
| 2 | module load | One `A5E` object is assembled: the constants, then the config objects, then the registrar results spread in (`...classesConfig`, etc.), then `PRELOCALIZED_KEYS` | `src/config.ts:2381-2543` |
| 3 | module load | `registerFilterConfig(A5E)` adds `A5E.filters` by mutating the object. It isn't spread in because it reads other keys from `A5E` | `src/config.ts:2546`, `src/config/registerFilterConfig.ts:6-151` |
| 4 | Foundry `init` hook | `CONFIG.A5E = A5E`. The same object is also put at `game.a5e.config` | `src/a5e.ts:22`, `src/hooks/init.ts:62`, `src/hooks/init.ts:140` |
| 5 | Foundry `i18nInit` hook | **Pre-localization**: each path in `PRELOCALIZED_KEYS` has its string values replaced in place by translated text | `src/hooks/init.ts:265-268` |
| 6 | Foundry `setup` hook | World settings mutate the config: logic functions are added to `Math`, extra roll tables are swapped in, VRC entries are deleted, and homebrew entries are added | `src/hooks/setup.ts:11-28` |

Spread order matters: a later spread overwrites an earlier key of the same name. The comment at `src/config.ts:2521-2522` says the classes, contexts, conditions and grants registrars are "purposefully done first". No key collisions between registrars were found at this tag (not exhaustively proven).

**Practical consequence.** At runtime `CONFIG.A5E` is **not** the same as `src/config.ts`:

- pre-localized maps hold English text, not localization keys (step 5);
- setting-dependent entries may be missing (step 6, `registerExtraContentConfig`);
- homebrew keys may have been added (step 6, `registerHomebrewContentConfig`).

A Foundry macro (consumer 2) that reads `CONFIG.A5E` gets the runtime version. A website (consumer 1) that reads the source files gets the static version. See section 4.

---

## 2. Index of every `CONFIG.A5E` key

Legend for **Type**:

- *label map*: `{ storedKey: "A5E.loc.key" }`
- *label map (literal)*: values are hard-coded English, not localization keys
- *nested label map*: `{ category: { storedKey: "A5E.loc.key" } }`
- *numeric*: values are numbers
- *array*: a list of keys
- *object*: anything else

**PL** = the key is listed in `PRELOCALIZED_KEYS`, so its values are translated in place at `i18nInit` (`src/config/registerPreLocalizationProperties.ts:6-108`).

### 2a. Constants (`src/config.ts`)

| Key | Type | What it maps | Line |
|---|---|---|---|
| `ARMOR_MODES` | numeric enum | `ADD: 1`, `OVERRIDE: 2` | `src/config.ts:26-29` |
| `CHARACTER_EXP_LEVELS` | numeric array | XP needed for character levels 1–20 (section 5.6) | `src/config.ts:34-37` |
| `CR_EXP_LEVELS` | numeric | XP awarded per CR (section 5.6) | `src/config.ts:43-78` |
| `DAMAGED_STATES` | numeric enum | `INTACT: 0`, `DAMAGED: 1`, `BROKEN: 2` | `src/config.ts:83-87` |
| `DICE_ROLL_MODES` | label map, PL | Foundry roll-visibility modes. `ic` is the literal `'In Character'` | `src/config.ts:92-98` |
| `DICE_SIDES` | numeric array | `[0, 4, 6, 8, 10, 12, 20, 100]` | `src/config.ts:100` |
| `DICE_SIDES_MAP` | numeric | step index 0–7 → die size | `src/config.ts:102-111` |
| `EQUIPPED_STATES` | numeric enum | `NOT_CARRIED: 0`, `CARRIED: 1`, `EQUIPPED: 2` | `src/config.ts:116-120` |
| `FOLLOWER_EXPERIENCE_RANKS` | array | `inexperienced`, `seasoned`, `expert` | `src/config.ts:122` |
| `FEATURES_LIST` | array | `background`, `class`, `culture`, `destiny`, `heritage` | `src/config.ts:123` |
| `MONSTER_FEATURE_LIST` | array | `legendaryAction`, `monster`, `naturalWeapon` | `src/config.ts:124` |
| `PREPARED_STATES` | numeric enum | `UNPREPARED: 0`, `PREPARED: 1`, `ALWAYS_PREPARED: 2` | `src/config.ts:129-133` |
| `ROLL_MODE` | numeric enum | `NORMAL: 0`, `ADVANTAGE: 1`, `DISADVANTAGE: -1` | `src/config.ts:138-142` |

### 2b. Config objects declared in `src/config.ts`

"Used in" names one or two representative consumers outside `src/config*`. "none found" means a search for `A5E.<key>`, `config.<key>` and the bare key name turned up no reader outside the config files (it may still be read dynamically).

| Key | Type | Stored key → value | PL | Line | Used in |
|---|---|---|---|---|---|
| `abilities` | label map | `str`…`cha` → `A5E.abilities.<name>` | yes | `src/config.ts:152` | 51 files, e.g. `src/dataModels/actor/common.ts` |
| `abilityAbbreviations` | label map | `str` → `A5E.abilities.abbreviations.strength` | yes | `src/config.ts:165` | `src/utils/view/helpers/prepareAbilityOptions.ts` |
| `abilityActivationTypes` | label map | activation type (`action`, `bonusAction`, `reaction`…) → label | yes | `src/config.ts:178` | `src/utils/summaries/getActivationCostLabel.ts` |
| `abilityActivationTypesPlural` | label map | same keys, plural labels | yes | `src/config.ts:196` | `src/utils/summaries/getActivationCostLabel.ts` |
| `actionOptions` | label map | `abilityCheck`, `attack`, `damage`, `healing`, `savingThrow` | yes | `src/config.ts:210` | none found |
| `actorSizes` | label map | `tiny`, `sm`, `med`, `lg`, `huge`, `grg`, `titan` → `A5E.traits.size.categories.*` | yes | `src/config.ts:222` | `src/documents/actor/actor.svelte.ts` |
| `originItemTypes` | array | `archetype`, `background`, `class`, `culture`, `destiny`, `heritage` | no | `src/config.ts:232` | none found |
| `alignments` | label map (literal) | `chaotic` → `'Chaotic'` etc. | no | `src/config.ts:241` | `src/utils/prepareTraitGrantConfigObject.ts` |
| `ammunitionDamageModes` | label map | `bonus`, `override` | yes | `src/config.ts:249` | `src/view/sheets/components/item/AmmunitionConfiguration.svelte` |
| `ammunitionProperties` | label map | `explosive`, `flaming`, `punching` | yes | `src/config.ts:254` | `src/utils/view/item/getProperties.ts` |
| `appliedArmorTypes` | label map | `armor`, `underarmor` | no | `src/config.ts:260` | none found |
| `areaIcons` | object | area shape → Font Awesome `<i>` HTML | no | `src/config.ts:265` | `src/view/chat/ItemCard.svelte` |
| `areaTypes` | label map | `circle`, `cone`, `cube`, `cylinder`, `emanation`, `line`, `sphere`, `square`, `wall` | yes | `src/config.ts:278` | `src/dataModels/item/actions/ActionDataModel.ts` |
| `areaTemplates` | object | area shape → Foundry template shape (`circle`, `cone`, `rect`, `ray`) | no | `src/config.ts:293` | none found |
| `armor` | label map | `light`, `medium`, `heavy`, `shield` → `A5E.armorClass.types.*` | yes | `src/config.ts:307` | `src/documents/actor/actor.svelte.ts` |
| `armorModes` | label map | `1` → add, `2` → override | yes | `src/config.ts:314` | none found |
| `armorMods` | label map | armor modification keys (sci-fi mods) | no | `src/config.ts:319` | none found |
| `armorProperties` | label map | armor property keys | yes | `src/config.ts:352` | `src/utils/view/item/getProperties.ts` |
| `armorPlural` | label map | same keys as `armor`, plural | no | `src/config.ts:369` | none found |
| `attackTypes` | label map | `meleeWeaponAttack`, `rangedWeaponAttack`, `meleeSpellAttack`, `rangedSpellAttack` | yes | `src/config.ts:376` | `src/dataModels/item/Grants/AttackGrant.ts` |
| `biomes` | label map | biome keys | no | `src/config.ts:383` | none found |
| `carryCapacityMultiplier` | numeric | size → multiplier (section 5.5) | — | `src/config.ts:418` | `src/utils/calculateCarryCapacity.ts` |
| `capacityTypes` | label map | `bulk`, `count`, `weight` (container capacity) | no | `src/config.ts:428` | `src/view/sheets/components/item/ContainerConfiguration.svelte` |
| `chatCardTypes` | array | chat card kinds | no | `src/config.ts:437` | none found |
| `containerSortDirections` | label map | `ascending`, `descending` | no | `src/config.ts:446` | `src/view/sheets/components/item/ContainerConfiguration.svelte` |
| `containerSortMethods` | label map | `none`, `alphabetical`, `quantity`, `weight` | no | `src/config.ts:451` | `src/view/sheets/components/item/ContainerConfiguration.svelte` |
| `creatureTypes` | label map | `aberration`…`undead` | yes | `src/config.ts:462` | `src/documents/actor/actor.svelte.ts` |
| `currencyDenominations` | label map | `cp`, `sp`, `ep`, `gp`, `pp`, `cr` (credits) | yes | `src/config.ts:479` | `src/documents/item/Currency.ts` |
| `denominationRates` | numeric | denomination → value in copper (section 5.7) | — | `src/config.ts:488` | `src/documents/item/Currency.ts` |
| `currencyToCopper` | object (functions) | denomination → `(v) => copper` | — | `src/config.ts:497` | `src/documents/actor/actor.svelte.ts` |
| `currencyToGold` | object (functions), `@deprecated` | denomination → `(v) => gold` | — | `src/config.ts:506-514` | `src/documents/actor/actor.svelte.ts` |
| `damagedStates` | label map | `0`/`1`/`2` → intact/damaged/broken | no | `src/config.ts:516` | `src/utils/view/item/getProperties.ts` |
| `scalingModes` | label map | `cantrip`, `spellLevel`, `spellPoints`, `artifactCharges`, `actionUses`, `itemUses`, `resourceUses` | no | `src/config.ts:522` | `src/view/dialogs/action/RollScalingDialog.svelte` |
| `baseScalingModes` | label map | same as `scalingModes` minus `resourceUses` | no | `src/config.ts:532` | none found |
| `targetScalingModes` | label map | same six as `baseScalingModes` | no | `src/config.ts:541` | `src/view/dialogs/action/TargetScalingDialog.svelte` |
| `damageTypes` | label map | `acid`…`thunder` (13 keys) | yes | `src/config.ts:554` | 17 files, e.g. `src/dataModels/item/actions/ActionRollsDataModel.ts` |
| `damageColors` | object | damage type → hex color | — | `src/config.ts:570` | `src/view/chat/ItemCard.svelte` |
| `dieModifiers` | label map (literal) | Foundry dice modifier codes (`kh`, `r`, `x`…) → English | no | `src/config.ts:586` | `src/view/dialogs/actor/GenericActorResourceConfigDialog.svelte` |
| `defaultActorImportCompendia` | object | `inventory` → `a5e.a5e-adventuring-gear`, `maneuvers` → `a5e.a5e-maneuvers`, `spells` → `a5e.a5e-spells` | — | `src/config.ts:608-612` | `src/utils/openCompendium.ts` |
| `endemicProperties` | label map | endemic life properties | no | `src/config.ts:614` | none found |
| `endemicTypes` | label map | `creature`, `fungus`, `plant` | no | `src/config.ts:622` | none found |
| `equippedStates` | label map | `0`/`1`/`2` → not carried/carried/equipped | no | `src/config.ts:628` | `src/view/sheets/components/item/ObjectConfiguration.svelte` |
| `expertiseDiceSidesMap` | numeric | expertise step 0–6 → die size (section 5.4) | — | `src/config.ts:634` | `src/dice/terms/ExpertiseDie.ts` |
| `expertiseDiceSidesMapInverted` | numeric | die size → step | — | `src/config.ts:644` | `src/dice/rolls/D20Roll.ts` |
| `featTypes` | label map | `basic`, `first`…`fourth` | no | `src/config.ts:654` | compendium browser `src/view/dialogs/compendium-browser/utils/getFilterConfig.ts` |
| `featureTypes` | label map | `background`, `boon`, `class`, `culture`, `destiny`, `driverFeature`, `feat`, `followerFeature`, `heritage`, `knack`, `legendaryAction`, `monster`, `naturalWeapon`, `paragon`, `other` | yes | `src/config.ts:662` | `src/utils/createItem.ts` |
| `vehicleSizeDefaults` | numeric | size → `{ str, con, passengers }` (section 5.5) | — | `src/config.ts:680` | `src/documents/actor/actor.svelte.ts` |
| `vehicleTypes` | label map | `land`, `water`, `air`, `space` | no | `src/config.ts:689` | `src/dataModels/actor/VehicleDataModel.ts` |
| `vehicleCapacity` | numeric | size → `{ supply, bulky, carry }` (section 5.5) | — | `src/config.ts:696` | `src/utils/getVehicleCapacity.ts` |
| `vehicleProperties` | label map | vehicle property keys | no | `src/config.ts:705` | `src/view/sheets/components/vehicle/VehicleSidebarDetails.svelte` |
| `followerTypes` | label map | follower role keys | yes | `src/config.ts:713` | `src/utils/summaries/getFeatureSummaryData.ts` |
| `followerExperienceTypes` | label map | `inexperienced`, `seasoned`, `expert` | yes | `src/config.ts:737` | same |
| `healingTypes` | label map | `healing`, `temporaryHealing` | yes | `src/config.ts:747` | `src/managers/BonusesManager.ts` |
| `healingColors` | object | healing type → hex color | — | `src/config.ts:752` | none found |
| `interactionTypes` | label map | `basicAction`, `downtime`, `journey`, `other` | yes | `src/config.ts:757` | `src/view/sheets/pages/ActorInteractionsPage.svelte` |
| `itemRarity` | label map | `mundane`, `common`, `uncommon`, `rare`, `veryRare`, `legendary`, `artifact` | yes | `src/config.ts:768` | `src/utils/summaries/getRarityLabel.ts` |
| `itemTechLevels` | label map | `archaic`, `standard`, `advanced` | yes | `src/config.ts:778` | `src/view/sheets/components/item/ObjectConfiguration.svelte` |
| `itemTypes` | label map | Item document type → `TYPES.Item.<type>` | yes | `src/config.ts:788` | `src/utils/createItem.ts` |
| `inventoryFilters` | label map (literal) | `bulk` → `'Bulk'` | no | `src/config.ts:806` | none found |
| `knackTypes` | label map (literal) | class slug → English knack name, e.g. `herald` → `'Divine Lesson'` | no | `src/config.ts:810` | `src/view/dialogs/compendium-browser/utils/getDetailsLabel.ts` |
| `languages` | label map | language keys (`deep` → `deepSpeech`, `cant` → `thievesCant`) | yes | `src/config.ts:848` | `src/documents/actor/actor.svelte.ts` |
| `maneuverDegrees` | label map | `0`–`5` → `A5E.maneuvers.degrees.N` | yes | `src/config.ts:880` | `src/utils/summaries/getManeuverSummaryData.ts` |
| `maneuverTraditions` | label map | combat tradition keys (36) | yes | `src/config.ts:893` | `src/documents/actor/actor.svelte.ts` |
| `materialProperties` | label map | object material property keys | yes | `src/config.ts:932` | none found |
| `flaws` | label map | `bludgeoning`, `piercing`, `slashing` → damage type labels | no | `src/config.ts:951` | none found |
| `modPorts` | label map (literal) | `0` → `'Ignore'`, `1`–`8` → `'1'`–`'8'` | no | `src/config.ts:957` | none found |
| `movement` | label map | `walk`, `burrow`, `climb`, `fly`, `swim` | yes | `src/config.ts:973` | AE option builders |
| `movementAbbreviations` | label map | same keys, abbreviated | yes | `src/config.ts:985` | `src/managers/BonusesManager.ts` |
| `distanceUnits` | label map | `feet`, `miles`, `meters`, `kilometers` | yes | `src/config.ts:996` | `src/view/dialogs/actor/MovementConfigDialog.svelte` |
| `distanceAbbreviations` | label map | same keys, abbreviated | yes | `src/config.ts:1003` | `src/utils/view/helpers/prepareSenses.ts` |
| `visionUnits` | label map | `distanceUnits` plus `unlimited` | yes | `src/config.ts:1010` | `src/utils/view/helpers/prepareSenses.ts` |
| `objectTypes` | label map | `armor`, `ammunition`, `clothing`, `consumable`, `container`, `endemicLife`, `helm`, `jewelry`, `miscellaneous`, `shield`, `tool`, `weapon` | yes | `src/config.ts:1019` | `src/utils/createItem.ts` |
| `objectTypesPlural` | label map | same keys except `endemicLife`, plural (some reuse the singular key) | yes | `src/config.ts:1038` | `src/view/sheets/components/action/QuantityConsumer.svelte` |
| `preparedStates` | label map | `0`/`1`/`2` → unprepared/prepared/always prepared | no | `src/config.ts:1052` | `src/view/sheets/components/ItemListData.svelte` |
| `psionicDisciplines` | label map | psionic discipline keys | no | `src/config.ts:1058` | `src/view/sheets/components/item/SpellConfiguration.svelte` |
| `rangeDescriptors` | label map | `self`, `touch`, `fiveFeet`, `short`, `medium`, `long`, `other` | yes | `src/config.ts:1072` | `src/utils/isStandardRange.ts` |
| `rangeValues` | numeric / label | `fiveFeet: 5`, `short: 30`, `medium: 60`, `long: 120`. `self`/`touch` are label keys | no | `src/config.ts:1082-1089` | `src/view/sheets/components/action/TargetRangeIncrement.svelte` |
| `regions` | label map | travel region keys | no | `src/config.ts:1091` | none found |
| `repairTools` | label map | repair tool keys | no | `src/config.ts:1116` | none found |
| `resourceRecoveryOptions` | label map | `shortRest`, `longRest`, `recharge`, `countdown`, `round`…`year` | yes | `src/config.ts:1125` | `src/dataModels/fields/ResourcesField.ts` |
| `resourceTypes` | label map (literal) | `counter`, `dice`, `item`, `uses` → English | no | `src/config.ts:1140` | `src/view/components/grants/ResourceGrantConfig.svelte` |
| `rollModes` | label map | `normal`, `advantage`, `disadvantage` | yes | `src/config.ts:1147` | `src/view/components/RollModePicker.svelte` |
| `rollTypes` | label map (literal) | roll type → English. A TODO at `src/config.ts:1153` says to localize them | no | `src/config.ts:1154` | none found |
| `saveDCOptions` | label map | `spellcasting`, `maneuver`, the six abilities, `custom` | yes | `src/config.ts:1165` | `src/view/sheets/components/action/SavingThrowPromptConfig.svelte` |
| `senses` | label map | `blindsight`, `darkvision`, `tremorsense`, `truesight` | yes | `src/config.ts:1176` | `src/dataModels/item/Grants/SensesGrant.ts` |
| `scrollData` | object | spell level 0–9 → spell scroll stats (section 5.8) | — | `src/config.ts:1183-1254` | `src/documents/sheets/ActorSheet.svelte.ts` |
| `shieldProperties` | label map | `handsFree`, `mirrored`, `spikes` | yes | `src/config.ts:1256` | `src/utils/view/item/getProperties.ts` |
| `shieldTypes` | label map | `light`, `medium`, `heavy`, `tower` | yes | `src/config.ts:1266` | none found |
| `shieldBaseACBonus` | numeric | shield type → base AC bonus (section 5.4) | — | `src/config.ts:1273-1278` | none found |
| `spellBookTypes` | label map | `innate`, `prepared`, `pact`, `points`, `ritual` | no | `src/config.ts:1280` | none found. Its keys are **missing** from `public/lang/en.json` (section 3.4) |
| `spellComponents` | label map | `vocalized`, `seen`, `material` | yes | `src/config.ts:1288` | compendium browser |
| `spellComponentAbbreviations` | label map | same keys, abbreviated | yes | `src/config.ts:1294` | `src/utils/summaries/getSpellComponentsLabel.ts` |
| `spellLevels` | label map | `0`–`9` → `A5E.spells.levels.N` | yes | `src/config.ts:1304` | 11 files |
| `spellLevelCost` | numeric | spell level → spell-point cost (section 5.2) | — | `src/config.ts:1317-1328` | `src/managers/ActionsManager.ts` |
| `spellSchools` | nested label map | `primary` (8 schools) and `secondary` (62 schools) | yes (`spellSchools.primary`, `.secondary`) | `src/config.ts:1330-1405` | compendium browser, homebrew |
| `skills` | label map | 21 skill codes (`acr`…`sur`) → `A5E.skills.<name>` | yes | `src/config.ts:1411` | 28 files |
| `skillCriticalTables` | object | skill → `Compendium.a5e.a5e-roll-tables.RollTable.<id>` | — | `src/config.ts:1435` | `src/view/chat/components/RollSummary.svelte` |
| `skillFumbleTables` | object | skill → `Compendium.a5e.a5e-roll-tables.RollTable.<id>` | — | `src/config.ts:1458` | same |
| `skillDefaultAbilities` | object | skill → default ability (section 5.3) | — | `src/config.ts:1481-1503` | `src/dataModels/actor/common.ts` |
| `skillSpecialties` | nested label map | skill → `{ specialty: label }` | yes (one PL entry per skill) | `src/config.ts:1508-1692` | `src/dataModels/item/Grants/SkillSpecialtyGrant.ts` |
| `targetTypes` | label map | `self`, `creature`, `object`, `creatureObject`, `other` | yes | `src/config.ts:1694` | `src/utils/summaries/getTargetLabel.ts` |
| `targetTypesPlural` | label map | same keys, plural | yes | `src/config.ts:1702` | same |
| `terrainTypes` | label map | terrain keys (27) | no | `src/config.ts:1710` | `src/utils/view/helpers/prepareCreatureTerrains.ts` |
| `timePeriods` | label map | `instantaneous`, `round`…`year`, `permanent`, `special` | yes | `src/config.ts:1740` | `src/utils/summaries/getDurationLabel.ts` |
| `timePeriodsPlural` | label map | same keys, plural | yes | `src/config.ts:1755` | same |
| `tokenDimensions` | numeric | size → token grid size (section 5.5) | — | `src/config.ts:1770-1778` | `src/scene/token/tokenDocument.ts` |
| `tokenHPColors` | numeric | `damage`, `healing`, `temp` → hex color int | — | `src/config.ts:1784` | `src/canvas/token/token.ts` |
| `toolCategories` | label map | `artisansTools`, `gamingSets`, `musicalInstruments`, `miscellaneous`, `specialist`, `vehicles`, `other` | no | `src/config.ts:1790` | `src/view/settings/HomebrewContent.svelte` |
| `tools` | nested label map | category → `{ toolKey: label }` | yes (six `tools.<category>` entries) | `src/config.ts:1800-1877` | `src/documents/actor/actor.svelte.ts` |
| `toolsPlural` | nested label map | same shape, plural | yes (six entries) | `src/config.ts:1879-1956` | `src/utils/view/helpers/prepareToolProficiencies.ts` |
| `toolsFlattened` | label map | every tool key across categories → label | **no** (see section 3.3) | `src/config.ts:1958` | `src/dataModels/item/actions/ActionRollsDataModel.ts` |
| `usesRecoveryTypeOptions` | label map | `recoverAll`, `formula`, `loseAll` | yes | `src/config.ts:1960` | `src/dataModels/item/common.ts` |
| `weaponCategories` | label map | `simple`, `martial`, `rare`, `exotic`, `firearms`, `miscellaneous`, `other` | no | `src/config.ts:1966` | `src/view/settings/HomebrewContent.svelte` |
| `weapons` | nested label map | category → `{ weaponKey: label }` | partly: only `weapons.simple`, `.martial`, `.rare` | `src/config.ts:1979-2100` | 14 files |
| `weaponsPlural` | nested label map | same shape, plural | partly (same three) | `src/config.ts:2105-2226` | `src/utils/view/helpers/prepareWeaponProficiencies.ts` |
| `weaponAugments` | label map | augment keys. `energy` is the literal `'Energy'` | no | `src/config.ts:2232` | none found |
| `energyProperties` | label map (literal) | `force`, `laser`, `plasma`, `shock`, `sonic` | no | `src/config.ts:2245` | `src/utils/view/item/getProperties.ts` |
| `weaponProperties` | label map | weapon property keys (51) | yes | `src/config.ts:2257` | `src/utils/view/item/getProperties.ts` |
| `breakerProperties` | label map (literal) | `brushVines`, `wood`, `stone` | no | `src/config.ts:2311` | none found |
| `defensiveProperties` | label map (literal) | `light`, `medium`, `heavy` | no | `src/config.ts:2317` | none found |
| `versatileOptions` | label map (literal) | `d6`…`d12` | no | `src/config.ts:2323` | none found |
| `weightColumnOptions` | label map | `0`, `1`, `2` | no | `src/config.ts:2330` | none found |
| `PRELOCALIZED_KEYS` | array | config paths to pre-localize | — | `src/config.ts:2542` | `src/utils/localization/performLocalization.js:4` |

### 2c. Keys contributed by `src/config/*` registrars

| Registrar (file) | Keys it adds | Notes |
|---|---|---|
| `registerClassesConfig` (`src/config/registerClassesConfig.ts:330-345`) | `classes`, `classes5e`, `classLevelTypes`, `classHPTypes`, `casterTypes`, `exertionPoolTypes`, `SPELL_SLOT_TABLE`, `SPELL_POINTS_TABLE_ELEMENTALIST`, `SPELL_POINTS_TABLE_PSION`, `SPELL_POINTS_TABLE_WARLOCK`, `PACT_SLOT_TABLE`, `ARTIFICER_SPELL_INVENTIONS`, `WIELDER_ARTIFACT_CHARGES`, `casterProgression` | `classes` and `classes5e` are PL. The tables are in section 5.1 |
| `registerCharacterClassesConfig` (`src/config/registerCharacterClassesConfig.ts:59`) | `classSpellLists` (spell-list key → class label, including the four elementalist elements), `characterClasses` (class slug → label) | both PL |
| `registerContextsConfig` (`src/config/registerContextsConfig.ts:41-48`) | `abilityBonusContexts`, `damageBonusContexts`, `damageBonusSummariesByContext`, `healingBonusContexts`, `healingBonusSummariesByContext`, `skillBonusContexts` | usage in [05](05-grants-and-bonuses.md) |
| `registerConditionsConfig` (`src/config/registerConditionsConfig.ts:126-134`) | `conditions` (PL; condition key → label, plus `generic1`…`generic10` as literal `'Generic N'` at `src/config/registerConditionsConfig.ts:36-40`), `conditionDescriptions`, `conditionDefaultImages`, `conditionLinkedConditions`, `conditionStackableConditions`, `conditionChanges` (from `src/config/registerConditionChanges.ts:152-154`), `multiLevelConditionsMaxLevel`, `multiLevelConditions` (from `src/config/registerMultiLevelConditions.ts:215-218`) | covered in [09](09-active-effects.md). `multiLevelConditionsMaxLevel` is `corruption: 7, fatigue: 7, exhaustion: 6, inebriated: 5, strife: 7` (`src/config/registerMultiLevelConditions.ts:2-8`) |
| `registerGrantsConfig` (`src/config/registerGrantsConfig.ts:132-137`) | `itemGrants` (grant type → label), `proficiencyGrantConfigObject`, `traitGrantConfigObject`, `settingsGrantConfig` | gets the other maps passed in at `src/config.ts:2347-2360`. See [05](05-grants-and-bonuses.md) and the caveat in section 3.3 |
| `registerActionsConfig` (`src/config/registerActionsConfig.ts:76-89`) | `ROLL_SORT_KEY_MAP`, `ACTION_CONSUMER_TYPES`, `SPELL_CONSUMER_MODES`, `SPELL_CONSUME_OPTIONS`, `configurableConsumers` (a `Set`), `resourceConsumerConfig` (consumer → actor data path + label), `spellConsumerModes` (PL) | `resourceConsumerConfig` maps e.g. `exertion` → `attributes.exertion.current` (`src/config/registerActionsConfig.ts:49`) |
| `registerActiveEffectConfig` (`src/config/registerActiveEffectConfig.ts:125-138`) | `ACTIVE_EFFECT_TYPES`, `ACTIVE_EFFECT_CHANGE_TYPES`, `ACTIVE_EFFECT_PHASES`, `activeEffectTypes`, `conditionIconsDefault`, `actionActiveEffectTypes(Plural)`, `itemActiveEffectTypes(Plural)`, `effectDurationTypes`, `effectDurationUnits`, `EXPANDED_EFFECTS` | see [09](09-active-effects.md) |
| `registerBonusesConfig` (`src/config/registerBonusesConfig.ts:91`) | `bonusTypes`, `bonusLabels`, `bonusDialogKeys` | `bonusTypes.attacks` → `A5E.Attack`, which is missing from `public/lang/en.json` (section 3.4) |
| `registerEncounterElements` (`src/config/registerEncounterElements.ts:2-3`) | `encounterElements` (element → `{ name, description (inline English HTML), crModifier }`) | none found reading it outside config |
| `registerEffectGroupConfig` (`src/config/registerEffectGroupConfig.ts:641`) | `effectKeyGroups` | groups AE change keys for the effect picker (`src/utils/view/helpers/getEffectOptionGroups.ts`) |
| `registerEffectLocalizationConfig` (`src/config/registerEffectLocalizationConfig.ts:606`) | `effectsKeyLocalizations` (PL) | AE change key → label |
| `moduleIncompatibilities` registrar (`src/config/premiumContent/moduleIncompatibilities.ts:8-25`) | `moduleIncompatibilities` | module id → `{ reason, priority }`, read at `src/hooks/ready.ts` |
| `products` registrar (`src/config/premiumContent/products.ts:3-5`) | `products` (96 entries from `src/config/premiumContent/data.ts:56-1173`) | the label map for `system.source`. See section 3.5 and [14](14-compendium-packs.md) |
| `publishers` registrar (`src/config/premiumContent/publishers.ts:3-5`) | `publishers` (`src/config/premiumContent/data.ts:23-45`) | publisher key → literal English name |
| `productLines` registrar (`src/config/premiumContent/productLines.ts:3-5`) | `productLines` (`src/config/premiumContent/data.ts:47-54`) | product-line key → literal English name |
| `registerReducerConfig` (`src/config/registerReducerConfig.ts:2-32`) | `reducerSortMap` | sort order of feature subtypes and object subtypes on the sheet |
| `registerResourcesConfig` (`src/config/registerResourcesConfig.ts:26-30`) | `diceResourceConsumeType`, `diceResourceUseType` (literal English), `resourceGrantRecoveryOptions` (label map) | see [04](04-resources.md) |
| `registerSettingsConfig` (`src/config/registerSettingsConfig.ts:2-4`) | `refreshableSettings` (`Set(['automatedConditions'])`) | none found reading it |
| `registerFilterConfig` (`src/config/registerFilterConfig.ts:18`) | `filters` | built from `abilityActivationTypes`, `maneuverTraditions`, `itemRarity`, `spellSchools.primary`. It copies those **strings** at module load, so the copies stay localization keys after pre-localization |

**Not registered at this tag.** `src/config/registerConditionsConfigO.ts` (an older conditions config) and `src/config/registerCompendiumBrowserConfig.ts` (returns `{}`, `src/config/registerCompendiumBrowserConfig.ts:42`) are not imported anywhere in `src/`. `registerCustomCanvasLayers` writes to `CONFIG.Canvas.layers`, not to `CONFIG.A5E` (`src/config/registerCustomCanvasLayers.ts:11-16`).

**Added at runtime, outside the config files:**

| Key | Added by | What |
|---|---|---|
| `synergies` | `collectSynergies()` at `src/utils/db/indexCompendiaFields.ts:163-181`, called from `src/hooks/ready.ts:63` | every distinct `system.synergy` string on feat-type features in all Item packs, mapped to itself. A source comment (`src/utils/db/indexCompendiaFields.ts:179`) says it "Should not be in CONFIG" |
| homebrew entries | `applyHomebrewEntries` (section 3.5) | added into `damageTypes`, `languages`, `objectTypes`, `spellSchools.*`, `armor`, `maneuverTraditions`, `tools.*`, `weapons.*` |

---

## 3. Labels: from stored key to display text

### 3.1 The two-hop lookup

**Concept: a label map plus a translation file.** A label map looks up a stored key and returns a localization key. A translation file then turns the localization key into text. Salesforce comparison: a picklist's API name (`dex`), its label reference (like a Custom Label name, `A5E.abilities.dexterity`), and the translation of that Custom Label (`Dexterity`).

```
actor.system.skills.prc            stored key  "prc"
CONFIG.A5E.skills.prc              loc key     "A5E.skills.perception"   (src/config.ts:1425)
public/lang/en.json                text        "Perception"
```

- **Translation files.** `public/system.json` declares a single language, `{ "lang": "en", "path": "lang/en.json" }` (`public/system.json:290-296`). `public/lang/en.json` is the only file in `public/lang/`.
- **Shape of `public/lang/en.json`.** It is *mixed*: the 115 top-level keys are mostly dotted prefixes (`"A5E.abilities"`, `"A5E.skills"`, …, plus `"TYPES"`), each holding nested objects. To turn a full key such as `A5E.abilities.abbreviations.strength` into text, join the nested path with `.` (flatten). Flattened, the file holds 2,933 leaf strings. No top-level key repeats, so flattening has no collisions (checked with a script at this tag). How Foundry itself merges and looks up this structure is Foundry core behavior, not in this source.
- **Who translates.** `localize()` calls `game.i18n.localize` (or `game.i18n.format` when data is passed) (`src/utils/localization/localize.ts:3-9`). What Foundry returns for a missing key is Foundry core behavior, not in this source; by common Foundry convention it returns the key unchanged.
- **Format placeholders.** Some strings take parameters, e.g. `"{ability} Check Bonus"`. They are filled by `game.i18n.format` (`src/utils/localization/localize.ts:4-6`). A site must substitute `{name}` tokens itself.

### 3.2 Pre-localization (what changes at runtime)

**Concept: eager vs lazy translation.** Most label maps are translated lazily: a sheet calls `localize(CONFIG.A5E.skills.prc)` when it draws. The maps listed in `PRELOCALIZED_KEYS` (`src/config/registerPreLocalizationProperties.ts:6-108`) are translated eagerly, once, when Foundry fires `i18nInit` (`src/hooks/init.ts:264-268`):

- `performPreLocalization` reads each path with `foundry.utils.getProperty(config, key)` and passes the object to `localizeObject` (`src/utils/localization/performLocalization.js:3-10`).
- `localizeObject` overwrites **only direct string values** of that object (`src/utils/localization/localizeObject.ts:3-9`). It does not recurse. That is why nested maps are listed one category at a time (`'tools.artisansTools'`, `'skillSpecialties.acr'`, `'spellSchools.primary'`…).

After `i18nInit`, `CONFIG.A5E.skills.prc === "Perception"` (English text, not the key). Calling `localize()` on text that is not a key falls into the missing-key case above (Foundry core behavior).

### 3.3 Gotchas for anyone reading `CONFIG.A5E` at runtime

| Situation | Effect | Source |
|---|---|---|
| Map not in `PRELOCALIZED_KEYS` (e.g. `biomes`, `terrainTypes`, `casterTypes`, `exertionPoolTypes`, `featTypes`, `preparedStates`, `bonusTypes`, `itemGrants`, all `*Contexts`) | still holds `A5E.*` keys at runtime | compare section 2 PL column |
| `weapons.exotic`, `weapons.firearms`, `weapons.miscellaneous` (and the plural equivalents) | not in the list, so they stay keys while `simple`/`martial`/`rare` become text | `src/config/registerPreLocalizationProperties.ts:101-106` |
| `toolsFlattened` | built with `Object.assign` at module load, so it copied the key strings *before* pre-localization. It stays keys even though `tools.*` become text | `src/config.ts:1958` |
| `saveDCOptions`, `visionUnits`, `flaws` | built by spreading other maps at module load (copies). `saveDCOptions` and `visionUnits` are themselves PL; `flaws` is not | `src/config.ts:1165-1170`, `src/config.ts:1010-1013`, `src/config.ts:951-955` |
| `filters`, `proficiencyGrantConfigObject`, `traitGrantConfigObject` | hold `[key, label]` arrays copied with `Object.entries(...)` at module load, so pre-localization and later homebrew additions don't reach them | `src/config/registerFilterConfig.ts:9-16`, `src/config/registerGrantsConfig.ts:30-36` |
| Literal-English maps (`alignments`, `knackTypes`, `rollTypes`, `resourceTypes`, `dieModifiers`, `energyProperties`, `breakerProperties`, `defensiveProperties`, `publishers`, `productLines`, `products[*].title`) | no `public/lang/en.json` entry exists. Read the value directly from source | see section 2 |

### 3.4 Keys that are referenced but missing from `public/lang/en.json`

A script checked all 2,212 `A5E.*`/`TYPES.*` string literals in `src/config.ts` and `src/config/*.ts` against flattened `public/lang/en.json`. In live (imported) config files, these are missing:

| Config value | Missing key | Line |
|---|---|---|
| `itemTypes.archetype` | `Types.Item.archetype` (wrong case; `public/lang/en.json` has `TYPES.Item.archetype`) | `src/config.ts:789` |
| `spellBookTypes.*` | `A5E.spellBook.types.innate`/`prepared`/`pact`/`points`/`ritual` (no `A5E.spellBook` section exists) | `src/config.ts:1281-1285` |
| `bonusTypes.attacks` | `A5E.Attack` | `src/config/registerBonusesConfig.ts:4` |
| three entries of `effectsKeyLocalizations` | `A5E.effects.keys.initiativeMaxRoll`, `A5E.effects.keys.bonuses.check`, `A5E.effects.keys.bonuses.save` | `src/config/registerEffectLocalizationConfig.ts:173`, `src/config/registerEffectLocalizationConfig.ts:202-203` |
| two `filters` labels | `A5E.conditions.concentration`: this is an object in `public/lang/en.json` (it has `.name`), not a string | `src/config/registerFilterConfig.ts:38`, `src/config/registerFilterConfig.ts:103` |

The unimported `src/config/registerConditionsConfigO.ts` has 50 more stale references (e.g. `A5E.conditions.blinded` without `.name`). It doesn't matter at runtime.

### 3.5 Labels that `public/lang/en.json` can't give you

- **`system.source` → product.** Items, actors and pack documents store a product key in `system.source` (e.g. `adventurersGuide`). The label is `CONFIG.A5E.products[key].title`, a literal English string (`src/view/sheets/components/item/Metadata.svelte:123`, `src/view/dialogs/compendium-browser/utils/getSource.ts:1-7`). The data lives in `src/config/premiumContent/data.ts:56-1173` (96 products; `homebrew` at `src/config/premiumContent/data.ts:582-591` is the value for user-made content). The same file has `publishers` (`src/config/premiumContent/data.ts:23-45`) and `productLines` (`src/config/premiumContent/data.ts:47-54`).
- **Homebrew keys.** The world setting `a5e.homebrewContent` (`src/settings/settings.ts:287-303`) stores user-defined `{ key: "Label" }` entries. At `setup` they are written into `damageTypes`, `languages`, `objectTypes` (+`objectTypesPlural`), `spellSchools.primary`/`.secondary`, `armor`, `maneuverTraditions`, `tools.<category>` (+`toolsPlural`, `toolsFlattened`) and `weapons.<category>` (+`weaponsPlural`) (`src/config/registerHomebrewContentConfig.ts:4-6`, `src/utils/applyHomebrewEntries.ts:38-67`, `src/utils/applyHomebrewEntries.ts:94-118`). The values are plain text, and they exist only in that world's settings.
- **Setting-dependent deletions.** At `setup`, `registerExtraContentConfig` (`src/config/registerExtraContentConfig.ts:3-170`) does three things:
  - `usePoSTables` (default `true`, `src/settings/settings.ts:734-742`) replaces all `skillCriticalTables`/`skillFumbleTables` UUIDs with the "Paradigms of Skill" tables (`src/config/registerExtraContentConfig.ts:4-46`).
  - `showVRCSpecialties` (default `false`, `src/settings/settings.ts:759-767`) false **deletes** Voidrunner's Codex skill specialties (`src/config/registerExtraContentConfig.ts:48-71`).
  - `showVRCProficiencies` (default `false`, `src/settings/settings.ts:747-755`) false **deletes** VRC traditions, the `machine` language, sci-fi tools and weapons, and the whole `tools.specialist` category (`src/config/registerExtraContentConfig.ts:73-167`).

  So in a default world, runtime `CONFIG.A5E` is a *subset* of the static source. Static source plus `public/lang/en.json` is a superset, which is what a site wants.
- **Values in data that config doesn't know.** One spell in the system packs uses secondary school `mobility` (`packs/spells/deadweight.json`, `system.schools.secondary`). It is neither in `spellSchools.secondary` (`src/config.ts:1341-1404`) nor in `public/lang/en.json`. Treat unknown keys as "show the raw key" rather than as errors.

---

## 4. How each consumer should get labels

| Consumer | Recommended source | Why |
|---|---|---|
| 1. Website / ETL | Build a static lookup at build time: parse the label maps from `src/config.ts` + `src/config/*` (or hand-copy the ones the site needs), then resolve each value against flattened `public/lang/en.json`. Fall back to the value itself when it isn't an `A5E.`/`TYPES.` key (literal maps), and to the raw stored key when nothing matches | Gives the superset, independent of world settings. Pin it to the tag's `public/lang/en.json` |
| 1, for homebrew and `products` | Have the macro export the world's `homebrewContent` setting, or the resolved label per stored key; read `products` titles from `src/config/premiumContent/data.ts` | not in `public/lang/en.json` |
| 2. Foundry macro | Read `CONFIG.A5E` at runtime, but run every value through `game.i18n.localize` (harmless on PL maps, by the Foundry convention in 3.1), or export raw stored keys and let the site resolve them | runtime maps are a mix of text and keys (section 3.3) |
| 3. Re-implemented math | Copy the numeric tables in section 5. They are static: no setting or homebrew path writes to them | `applyHomebrewEntries` only touches the label maps listed in 3.5 |

---

## 5. Numeric tables (exact values)

The numbers below are copied from source; they are mechanics, not prose. Each table cites its lines.

### 5.1 Spellcasting progressions

#### `SPELL_SLOT_TABLE` (`src/config/registerClassesConfig.ts:92-113`)

Row = "effective caster level", columns = slots per spell level. Every multiplier-type progression uses this one table.

| Row | 1st | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th | 9th |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | | | | | | | | |
| 2 | 3 | | | | | | | | |
| 3 | 4 | 2 | | | | | | | |
| 4 | 4 | 3 | | | | | | | |
| 5 | 4 | 3 | 2 | | | | | | |
| 6 | 4 | 3 | 3 | | | | | | |
| 7 | 4 | 3 | 3 | 1 | | | | | |
| 8 | 4 | 3 | 3 | 2 | | | | | |
| 9 | 4 | 3 | 3 | 3 | 1 | | | | |
| 10 | 4 | 3 | 3 | 3 | 2 | | | | |
| 11 | 4 | 3 | 3 | 3 | 2 | 1 | | | |
| 12 | 4 | 3 | 3 | 3 | 2 | 1 | | | |
| 13 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | | |
| 14 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | | |
| 15 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | |
| 16 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | |
| 17 | 4 | 3 | 3 | 3 | 2 | 1 | 1 | 1 | 1 |
| 18 | 4 | 3 | 3 | 3 | 3 | 1 | 1 | 1 | 1 |
| 19 | 4 | 3 | 3 | 3 | 3 | 2 | 1 | 1 | 1 |
| 20 | 4 | 3 | 3 | 3 | 3 | 2 | 2 | 1 | 1 |

There is no row 0.

#### `casterProgression` (`src/config/registerClassesConfig.ts:253-328`)

`casterType` is stored on class (and archetype) items at `system.spellcasting.casterType` (`src/dataModels/item/ClassDataModel.ts:166`, initial `'none'`). The label map for it is `casterTypes` (`src/config/registerClassesConfig.ts:67-81`).

| `casterType` | `type` | Table | `resource` | `multiplier` | `roundUp` | `roundUpMulti` | `multiclassMode` | Lines |
|---|---|---|---|---|---|---|---|---|
| `none` | `null` | — | — | — | — | — | — | `src/config/registerClassesConfig.ts:254` |
| `fullCaster` | multiplier | `SPELL_SLOT_TABLE` | slots | 1 | — | — | — | `src/config/registerClassesConfig.ts:255-260` |
| `halfCaster` | multiplier | `SPELL_SLOT_TABLE` | slots | 0.5 | — | — | — | `src/config/registerClassesConfig.ts:261-266` |
| `tertiaryCaster` | multiplier | `SPELL_SLOT_TABLE` | slots | **0.33** (not 1/3) | — | — | — | `src/config/registerClassesConfig.ts:267-272` |
| `quaternaryCaster` | multiplier | `SPELL_SLOT_TABLE` | slots | 0.25 | — | — | — | `src/config/registerClassesConfig.ts:273-278` |
| `halfCasterWithFirstLevel` | multiplier | `SPELL_SLOT_TABLE` | slots | 0.5 | true | true | — | `src/config/registerClassesConfig.ts:279-286` |
| `herald` | multiplier | `SPELL_SLOT_TABLE` | slots | 0.5 | true | false | — | `src/config/registerClassesConfig.ts:298-305` |
| `artificerA5e` | reference | `ARTIFICER_SPELL_INVENTIONS` | inventions | — | — | — | — | `src/config/registerClassesConfig.ts:287-291` |
| `elementalist` | reference | `SPELL_POINTS_TABLE_ELEMENTALIST` | points | — | — | — | `ADD` | `src/config/registerClassesConfig.ts:292-297` |
| `psion` | reference | `SPELL_POINTS_TABLE_PSION` | points | — | — | — | `ADD` | `src/config/registerClassesConfig.ts:306-311` |
| `warlockA5e` | reference | `SPELL_POINTS_TABLE_WARLOCK` | points | — | — | — | `ADD` | `src/config/registerClassesConfig.ts:312-317` |
| `warlock5e` | reference | `PACT_SLOT_TABLE` | slots | — | — | — | — | `src/config/registerClassesConfig.ts:318-322` |
| `wielder` | reference | `WIELDER_ARTIFACT_CHARGES` | artifactCharges | — | — | — | — | `src/config/registerClassesConfig.ts:323-327` |

#### How the progression is applied

This summary is included because the config fields mean nothing without it. The full derivation, including overrides, is in [06](06-derived-calculations.md).

**Per class**, in `prepareCasterData` (`src/documents/item/item.svelte.ts:607-657`):

- If the class's `casterType` is missing or `'none'`, it uses the archetype's casting data instead (`src/documents/item/item.svelte.ts:609-611`).
- **Multiplier + slots:** row = `Math.ceil(classLevels * multiplier)` (`src/documents/item/item.svelte.ts:626-627`). Then, if `multiplier < 1`, and `Math.round(1 / multiplier) > classLevels`, and `roundUp` is not set, every slot count is forced to 0 (`src/documents/item/item.svelte.ts:631-632`).
- **Reference:** `config[classLevels]` is read directly (`src/documents/item/item.svelte.ts:640`). It yields `slots` at one level (pact), `points` + `maxLevel`, `inventions` + `maxLevel`, or `charges` + `maxLevel` (`src/documents/item/item.svelte.ts:642-653`).

**Per actor**, in `src/documents/actor/actor.svelte.ts`:

- Classes are grouped by type (`src/documents/actor/actor.svelte.ts:1432-1436`). Multiplier types go to `slots`. Reference types go to `points`, `inventions`, `artifactCharges`, or `additionalSlots` (pact).
- **Exactly one multiplier class:** that class's own slot map is used (`src/documents/actor/actor.svelte.ts:1440-1448`).
- **Two or more multiplier classes:** `total = Σ round(classLevels × multiplier)` (`src/documents/actor/actor.svelte.ts:1478-1488`). Rounding is `Math.floor`, or `Math.ceil` only when **both** `roundUp` and `roundUpMulti` are set, which means only `halfCasterWithFirstLevel`. Then row `SPELL_SLOT_TABLE[total]` is used (`src/documents/actor/actor.svelte.ts:1490-1493`).
- **Points:** with one points class, its points are used (`src/documents/actor/actor.svelte.ts:1450-1456`). With several, every class whose `multiclassMode === 'ADD'` adds its points (`src/documents/actor/actor.svelte.ts:1497-1509`).
- **Pact slots** (`additionalSlots`) are added on top of the result (`src/documents/actor/actor.svelte.ts:1512-1519`).
- **Overrides:** every assignment uses the form `override || (max || 0) + n`, so a stored override wins (`src/documents/actor/actor.svelte.ts:1446`, `src/documents/actor/actor.svelte.ts:1492`).
- **`maxSpellLevel`** is `{ [classSlug]: maxLevel }`, and only reference-type classes set `maxLevel` (`src/documents/actor/actor.svelte.ts:1533-1539`).

**Single-class row lookup**, computed from the rules above (JavaScript and Python round identically here):

| Class level | `halfCaster` | `herald` / `halfCasterWithFirstLevel` | `tertiaryCaster` | `quaternaryCaster` |
|---|---|---|---|---|
| 1 | 0 slots | row 1 | 0 slots | 0 slots |
| 2 | row 1 | row 1 | 0 slots | 0 slots |
| 3 | row 2 | row 2 | row 1 | 0 slots |
| 4 | row 2 | row 2 | row 2 | row 1 |
| 5–6 | row 3 | row 3 | row 2 | row 2 |
| 7–8 | row 4 | row 4 | row 3 | row 2 |
| 9 | row 5 | row 5 | row 3 | row 3 |
| 10 | row 5 | row 5 | row 4 | row 3 |
| 11–12 | row 6 | row 6 | row 4 | row 3 |
| 13–14 | row 7 | row 7 | row 5 | row 4 |
| 15 | row 8 | row 8 | row 5 | row 4 |
| 16 | row 8 | row 8 | row 6 | row 4 |
| 17–18 | row 9 | row 9 | row 6 | row 5 |
| 19–20 | row 10 | row 10 | row 7 | row 5 |

A `fullCaster` uses row = class level.

**Quirks for anyone re-implementing this (consumer 3):**

1. **Tertiary casters in a multiclass undercount at multiples of 3.** `0.33` is not `1/3`. In IEEE doubles, `9 * 0.33 = 2.9699999999999998`, so `Math.floor` gives 2, not 3. The same happens at class levels 3, 6, 9, 12, 15 and 18 (contributions 0, 1, 2, 3, 4, 5 instead of 1…6). Single-class tertiary casters are fine because they use `Math.ceil`.
2. **A multiclass total of 0 throws.** For example, two multiplier classes that each floor to 0 (a level-1 `halfCaster` plus a level-1 `herald`) give `SPELL_SLOT_TABLE[0]`, which is `undefined`, and `.forEach` then throws. There is no guard at `src/documents/actor/actor.svelte.ts:1490`. What the sheet then shows is not determinable from source.
3. **`herald` rounds up only when single-classed.** It has `roundUpMulti: false`, so a level-1 herald gets 2 first-level slots alone, but contributes 0 to a multiclass total.

#### Spell point, pact, invention and charge tables

`maxLevel` is the highest spell level that the resource can cast.

| Class level | Elementalist points / max | Psion points / max | Warlock (A5E) points / max | Pact (5e) slots @ level | Artificer inventions / max | Wielder charges / max |
|---|---|---|---|---|---|---|
| 1 | 2 / 1 | 4 / 1 | 2 / 1 | 1 @ 1 | 2 / 1 | 2 / 1 |
| 2 | 4 / 1 | 5 / 1 | 4 / 1 | 2 @ 1 | 2 / 1 | 4 / 1 |
| 3 | 5 / 1 | 6 / 1 | 6 / 2 | 2 @ 2 | 2 / 1 | 5 / 1 |
| 4 | 6 / 1 | 6 / 2 | 8 / 2 | 2 @ 2 | 2 / 1 | 6 / 1 |
| 5 | 7 / 2 | 7 / 2 | 10 / 3 | 2 @ 3 | 2 / 2 | 7 / 2 |
| 6 | 8 / 2 | 7 / 2 | 11 / 3 | 2 @ 3 | 3 / 2 | 8 / 2 |
| 7 | 9 / 2 | 9 / 3 | 12 / 4 | 2 @ 4 | 3 / 2 | 9 / 2 |
| 8 | 10 / 2 | 9 / 3 | 13 / 4 | 2 @ 4 | 3 / 2 | 10 / 2 |
| 9 | 11 / 3 | 10 / 3 | 14 / 5 | 2 @ 5 | 3 / 3 | 11 / 3 |
| 10 | 12 / 3 | 10 / 4 | 17 / 5 | 2 @ 5 | 4 / 3 | 12 / 3 |
| 11 | 13 / 3 | 11 / 4 | 21 / 5 | 3 @ 5 | 4 / 3 | 13 / 3 |
| 12 | 14 / 3 | 11 / 4 | 22 / 5 | 3 @ 5 | 4 / 3 | 14 / 3 |
| 13 | 15 / 4 | 13 / 5 | 24 / 5 | 3 @ 5 | 4 / 4 | 15 / 4 |
| 14 | 16 / 4 | 13 / 5 | 25 / 5 | 3 @ 5 | 5 / 4 | 16 / 4 |
| 15 | 17 / 4 | 14 / 5 | 26 / 5 | 3 @ 5 | 5 / 4 | 17 / 4 |
| 16 | 18 / 4 | 14 / 6 | 27 / 5 | 3 @ 5 | 5 / 4 | 18 / 4 |
| 17 | 19 / 5 | 15 / 6 | 28 / 5 | 4 @ 5 | 5 / 5 | 19 / 5 |
| 18 | 20 / 5 | 15 / 6 | 29 / 5 | 4 @ 5 | 6 / 5 | 20 / 5 |
| 19 | 21 / 5 | 17 / 7 | 30 / 5 | 4 @ 5 | 6 / 5 | 21 / 5 |
| 20 | 22 / 5 | 17 / 7 | 31 / 5 | 4 @ 5 | 6 / 5 | 22 / 5 |

Sources (all in `src/config/registerClassesConfig.ts`):

- `SPELL_POINTS_TABLE_ELEMENTALIST` at `src/config/registerClassesConfig.ts:115-136`
- `SPELL_POINTS_TABLE_PSION` at `src/config/registerClassesConfig.ts:138-159`
- `SPELL_POINTS_TABLE_WARLOCK` at `src/config/registerClassesConfig.ts:161-182`
- `PACT_SLOT_TABLE` at `src/config/registerClassesConfig.ts:184-205`
- `ARTIFICER_SPELL_INVENTIONS` at `src/config/registerClassesConfig.ts:207-228`
- `WIELDER_ARTIFACT_CHARGES` at `src/config/registerClassesConfig.ts:230-251`

The sheet also reads `WIELDER_ARTIFACT_CHARGES[level].charges` as a cost display (`src/view/sheets/components/ItemCategory.svelte:163`).

### 5.2 Spell point cost per spell level: `spellLevelCost` (`src/config.ts:1317-1328`)

| Spell level | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Points | 0 | 2 | 3 | 5 | 6 | 7 | 9 | 10 | 11 | 13 |

It is used as the default point cost of a spell consumer, `this.points ?? A5E.spellLevelCost[level] ?? 1` (`src/dataModels/item/actions/ActionConsumersDataModel.ts:344`, also `src/managers/ActionsManager.ts:525`).

### 5.3 Proficiency, skills, exertion, maneuvers

- **Proficiency bonus is a formula, not a table.** Characters use `Math.max(2, Math.floor((characterLevel + 7) / 4))` (`src/documents/actor/actor.svelte.ts:659`). NPCs use the same formula with CR (`src/dataModels/actor/NPCDataModel.ts:180`). Vehicles get 0 (`src/dataModels/actor/VehicleDataModel.ts:132`). Levels 1–4 give 2, 5–8 give 3, 9–12 give 4, 13–16 give 5, and 17–20 give 6.
- **`skillDefaultAbilities`** (`src/config.ts:1481-1503`):

  | Ability | Skills |
  |---|---|
  | str | ath |
  | dex | acr, slt, ste |
  | int | arc, cul, eng, his, inv, nat, rel, sci |
  | wis | ani, ins, med, prc, sur |
  | cha | dec, itm, prf, per |

- **Exertion pool.** `exertionPoolTypes` is a label map only: `none`, `prof`, `doubleProf` (`src/config/registerClassesConfig.ts:83-87`). The math is in `prepareMaxExertion` (`src/documents/actor/actor.svelte.ts:1345-1368`). It collects `poolType` from exertion grants whose `exertionType === 'pool'` and applies the best one: `doubleProf` gives `prof * 2`, `prof` gives `prof`, and anything else keeps the stored max (`src/documents/actor/actor.svelte.ts:1352-1360`). Exertion bonuses are then added (`src/documents/actor/actor.svelte.ts:1363-1367`). The pool grants live on class *features* in the packs, not on class items:
  - `doubleProf` at level 1: the "Combat Maneuvers" base feature of adept, berserker, bloodblade, champion, fighter, gambler, gunslinger, marshal, marshal (revised), psyknight, ranger, rogue, scout, sentinel, trooper and wielder, plus warcaster's "Warcaster's Edge".
  - `prof`: savant ("Combat Poise: Combat Maneuvers") and scholar.

  These are files under `packs/classFeatures/<class>/baseFeatures/`, in the `system.grants.<id>` entries with `grantType: "exertion"`. The herald's "Combat Maneuvers (Herald)" base feature has **no** exertion grant at this tag (`packs/classFeatures/herald/baseFeatures/combat-maneuvers-(herald).json`).
- **`maneuverDegrees`**: degrees `0`–`5` (`src/config.ts:880-887`).

### 5.4 Dice and armor

| Table | Values | Line |
|---|---|---|
| `DICE_SIDES` | `[0, 4, 6, 8, 10, 12, 20, 100]` | `src/config.ts:100` |
| `DICE_SIDES_MAP` (step → sides) | 0→0, 1→4, 2→6, 3→8, 4→10, 5→12, 6→20, 7→100 | `src/config.ts:102-111` |
| `expertiseDiceSidesMap` (expertise step → die) | 0→0, 1→d4, 2→d6, 3→d8, 4→d10, 5→d12, 6→d20 | `src/config.ts:634-642` |
| `expertiseDiceSidesMapInverted` | the reverse | `src/config.ts:644-652` |
| `shieldBaseACBonus` | light 1, medium 2, heavy 2, tower 2 (no reader found) | `src/config.ts:1273-1278` |
| `rangeValues` (feet) | fiveFeet 5, short 30, medium 60, long 120 | `src/config.ts:1082-1089` |

### 5.5 Size tables

| Size key | `actorSizes` label key | `carryCapacityMultiplier` | `tokenDimensions` (grid units) | Vehicle defaults `{str, con, passengers}` | Vehicle capacity `{supply, bulky, carry}` |
|---|---|---|---|---|---|
| `tiny` | `…categories.tiny` | 0.5 | 0.5 | — | — |
| `sm` | `…categories.small` | 1 | 0.8 | 10, 10, 1 | 10, 2, 300 |
| `med` | `…categories.medium` | 1 | 1 | 12, 12, 2 | 15, 5, 500 |
| `lg` | `…categories.large` | 2 | 2 | 14, 14, 3 | 40, 10, 2000 |
| `huge` | `…categories.huge` | 4 | 3 | 18, 18, 6 | 80, 20, 4000 |
| `grg` | `…categories.gargantuan` | 8 | 4 | 22, 22, 0 | 800, 200, 40000 |
| `titan` | `…categories.titanic` | 16 | 5 | 26, 26, 0 | 4000, 1000, 200000 |

Sources: `src/config.ts:222-230`, `src/config.ts:418-426`, `src/config.ts:1770-1778`, `src/config.ts:680-687`, `src/config.ts:696-703`.

**Carry capacity** = `abilityScore × carryCapacityMultiplier[size || 'med'] × (doubleCarryCapacity ? 2 : 1) × 15` (`src/utils/calculateCarryCapacity.ts:3-15`). The ability is the `a5e.carryCapacityAbility` flag, default `str` (`src/utils/calculateCarryCapacity.ts:6`). Both flags are set by the settings grant (`src/config/registerGrantsConfig.ts:108-117`). Vehicles use `vehicleCapacity[size].carry` instead (`src/utils/calculateCarryCapacity.ts:4`).

### 5.6 Experience points

`CHARACTER_EXP_LEVELS` (`src/config.ts:34-37`), 0-indexed. Index *i* is the XP total for character level *i + 1*:

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| XP | 0 | 300 | 900 | 2,700 | 6,500 | 14,000 | 23,000 | 34,000 | 48,000 | 64,000 |
| **Level** | **11** | **12** | **13** | **14** | **15** | **16** | **17** | **18** | **19** | **20** |
| XP | 85,000 | 100,000 | 120,000 | 140,000 | 165,000 | 195,000 | 225,000 | 265,000 | 305,000 | 355,000 |

`getRequiredExperiencePoints` returns `CHARACTER_EXP_LEVELS[level]` with the level clamped to 1–19 (`src/utils/getRequiredExperiencePoints.ts:3-8`). With a 0-indexed array, that is the XP for the **next** level.

`CR_EXP_LEVELS` (`src/config.ts:43-78`), XP awarded per CR:

| CR | 0 | 1/8 | 1/4 | 1/2 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XP | 10 | 25 | 50 | 100 | 200 | 450 | 700 | 1,100 | 1,800 | 2,300 | 2,900 | 3,900 |
| **CR** | **9** | **10** | **11** | **12** | **13** | **14** | **15** | **16** | **17** | **18** | **19** | **20** |
| XP | 5,000 | 5,900 | 7,200 | 8,400 | 10,000 | 11,500 | 13,000 | 15,000 | 18,000 | 20,000 | 22,000 | 25,000 |
| **CR** | **21** | **22** | **23** | **24** | **25** | **26** | **27** | **28** | **29** | **30** | | |
| XP | 33,000 | 41,000 | 50,000 | 62,000 | 75,000 | 90,000 | 105,000 | 120,000 | 135,000 | 155,000 | | |

### 5.7 Currency

`denominationRates` gives each coin's value in copper: cp 1, sp 10, ep 50, gp 100, pp 1000, cr (credits) 100 (`src/config.ts:488-495`). `currencyToCopper` applies the same rates (`src/config.ts:497-504`). The deprecated `currencyToGold` uses cp ×0.01, sp ×0.1, **ep ×0.2**, gp ×1, pp ×10, cr ×1 (`src/config.ts:507-514`). Its electrum rate (0.2 gp) disagrees with `denominationRates` (50 cp = 0.5 gp). Prefer `denominationRates`.

### 5.8 Spell scrolls: `scrollData` (`src/config.ts:1183-1254`)

| Spell level | Attack bonus | Save DC | Cost (gp) | Rarity |
|---|---|---|---|---|
| 0 | 5 | 13 | 10 | common |
| 1 | 5 | 13 | 25 | common |
| 2 | 5 | 13 | 75 | common |
| 3 | 7 | 15 | 175 | uncommon |
| 4 | 7 | 15 | 500 | uncommon |
| 5 | 9 | 17 | 1,250 | rare |
| 6 | 9 | 17 | 3,000 | rare |
| 7 | 10 | 18 | 8,000 | veryRare |
| 8 | 10 | 18 | 20,000 | veryRare |
| 9 | 11 | 19 | 55,000 | legendary |

Each entry also has an English `craftingComponent` string. It is used when a spell is dropped onto a sheet to make a scroll (`src/documents/sheets/ActorSheet.svelte.ts`, `src/documents/sheets/PartySheet.svelte.ts`).

### 5.9 Class data lives in the packs, not in config

Config has no per-class table of hit dice, casting ability or resources. These live on each class item in `packs/classes/<class>.json`, under the keys `system.hp.hitDiceSize`, `system.spellcasting.casterType`, `system.spellcasting.ability.base` / `.options`, `system.resources[].name`, and `system.source`. Schema: `src/dataModels/item/ClassDataModel.ts:31` (`hitDiceSize`), `src/dataModels/item/ClassDataModel.ts:141` (`resources`), `src/dataModels/item/ClassDataModel.ts:157-166` (`spellcasting`). Field semantics are in [03](03-item-schemas.md), and resource formulas in [04](04-resources.md). Values at this tag:

| Class file | Hit die | `casterType` | Casting ability (base / options) | `system.source` |
|---|---|---|---|---|
| adept | d8 | none | — | adventurersGuide |
| artificer | d8 | artificerA5e | int | gpg0 |
| artificer-(revised) | d8 | artificerA5e | int | advancedArtificers |
| bard | d8 | fullCaster | cha | adventurersGuide |
| berserker | d12 | none | — | adventurersGuide |
| bloodblade | d12 | none | — | bloodyHeretics |
| champion | d10 | none | — | martialArtistry |
| cleric | d8 | fullCaster | wis | adventurersGuide |
| dirgesinger | d8 | fullCaster | int | motifClasses |
| druid | d8 | fullCaster | wis | adventurersGuide |
| elementalist | d8 | elementalist | options int/wis/cha | moarComplete |
| esper | d6 | none | int | paranormalPower |
| fighter | d10 | none | — | adventurersGuide |
| fire-lord | d8 | fullCaster | con | fableOfFlames |
| gambler | d8 | none | — | motifClasses |
| gunslinger | d8 | none | — | martialArtistry |
| herald | d10 | herald | cha | adventurersGuide |
| marshal | d10 | none | — | adventurersGuide |
| marshal-(revised) | d10 | none | — | ourFearlessLeader |
| psion | d6 | psion | options int/wis/cha | voidrunnersCodex |
| psyknight | d10 | none | wis | voidrunnersCodex |
| ranger | d10 | **none** | — | adventurersGuide |
| rogue | d8 | none | — | adventurersGuide |
| savant | d8 | none | — | adventuresInZeitgeist |
| scholar | d8 | none | — | heroesOldAndNew |
| scientist | d6 | none | — | voidrunnersCodex |
| scout | d8 | none | — | voidrunnersCodex |
| sentinel | d8 | none | — | martialArtistry |
| sorcerer | d6 | fullCaster | cha | adventurersGuide |
| trooper | d10 | none | — | voidrunnersCodex |
| warcaster | d8 | none | options int/cha | martialArtistry |
| warlock | d8 | warlockA5e | options int/wis/cha | adventurersGuide |
| wielder | d8 | wielder | options int/wis/cha | moarComplete |
| witch | d6 | fullCaster | options wis/cha/int | mysteriousAndMarvelousMiscellanea |
| wizard | d6 | fullCaster | int | adventurersGuide |

Notes:

- "—" means `ability.base` is `"none"` with no options.
- A class with `casterType: none` can still gain casting through its archetype (`src/documents/item/item.svelte.ts:609-611`).
- Resource names per class (from `system.resources[].name`) include, for example, herald "Lay on Hands", "Divine Smite Damage", "Channel Divinity"; sorcerer "Sorcery Points"; berserker "Rage", "Rage Hit Points"; druid "Wild Shape". Each resource holds a per-level `reference` map of formulas. See [04](04-resources.md).

---

## 6. Checked against samples

All samples are from `exports/2026-11-27-a5e-1.5.3/`: five single-class level-9 characters at `systemVersion` 1.5.3.

| Check | Result |
|---|---|
| Class `casterType` matches the pack class item | Druid 9 and Sorcerer 9 `fullCaster`, Herald 9 `herald`, Ranger 9 and Berserker 9 `none`. All five class items carry `_stats.compendiumSource` = `Compendium.a5e.a5e-classes.Item.<id>`, and the ids match `packs/classes/*.json` `_id` |
| Spell slot max (enriched `derived.system.spellResources.slots`) vs section 5.1 | Druid 9 and Sorcerer 9: row 9 = 4/3/3/3/1 ✔. Herald 9: `ceil(9 × 0.5)` = row 5 = 4/3/2 ✔. Ranger 9 and Berserker 9: all 0 ✔. Points max 0 and `maxSpellLevel` `{}` for all five ✔ (no reference-type casters) |
| Proficiency bonus | all five = 4 = `max(2, floor((9 + 7) / 4))` ✔ |
| Exertion max | Ranger 9 and Berserker 9 = 8 = `doubleProf` × prof 4 ✔. Herald 9, Druid 9 and Sorcerer 9 = 0, consistent with no pool grant (section 5.3) |
| Hit die | Druid 9 d8, Sorcerer 9 d6, Herald 9 d10, Ranger 9 d10, Berserker 9 d12, matching section 5.9 ✔ |
| Stored keys resolve in label maps (raw exports, all five samples) | abilities 30/30, skills 105/105, languages 13/13, armor 11/11, traditions 6/6, tool proficiencies 9/9, weapon proficiencies 64/64, size 5/5, damage-trait types 4/4, creature types 2/2, item `system.source` 738/738 in `products`, object types 155/155, rarity 158/158, weapon properties 47/47, feature types 175/175, maneuver traditions 14/14 and degrees 88/88, spell levels 120/120, primary schools 120/120, action activation types 550/550. **Secondary schools 346/348**: the 2 misses are the key `mobility` (see section 3.5) |
| Localization keys behind those maps exist in `public/lang/en.json` | yes: none of the maps involved has a missing key (section 3.4) |

---

## 7. Open questions / not determinable from source

- What Foundry's `game.i18n.localize` returns for a missing key, and how it merges the mixed flat/nested `public/lang/en.json`, is Foundry core behavior, not in this source.
- Whether any module or world script reads keys marked "none found" (e.g. `shieldBaseACBonus`, `spellBookTypes`, `biomes`) is not determinable from source. They may be leftovers.
- What the sheet shows after the multiclass `SPELL_SLOT_TABLE[0]` throw (section 5.1, quirk 2) is not determinable from source.
- Whether `0.33` for `tertiaryCaster` is intended (quirk 1) is not determinable from source. A re-implementation that wants parity with Foundry must copy the float behavior.
- Why the ranger class item has `casterType: none` while its archetypes may grant casting: the pack data is what it is. Which archetypes set a `casterType` is not covered here (see [03](03-item-schemas.md) / [14](14-compendium-packs.md)).
- Whether the herald's missing exertion grant is intended is not determinable from source. The Herald 9 sample shows exertion max 0.
