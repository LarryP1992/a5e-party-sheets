# 13 — Public API

Scope: what A5E exposes to macros and modules (`game.a5e`, `CONFIG.A5E`, hooks, sockets, macros, settings), and which document methods a read-only export macro may call safely. Read at A5E tag `1.5.3` (commit `140fbef`).

**Concept: a public API surface.** A Foundry system has no formal API contract. Whatever it attaches to globals (`game.a5e`, `CONFIG.A5E`), the hooks it fires, and the methods on its document classes are what macros and modules can reach. None of it is versioned, so treat everything here as "true at 1.5.3".

Related notes: boot order (`init` → `i18nInit` → `setup` → `ready`) in [01](01-orientation.md); `CONFIG.A5E` tables in [10](10-config-tables.md); `getRollData()` in [08](08-getrolldata.md); deterministic formula helpers in [07](07-roll-time-math.md); migrations in [12](12-migrations-and-prior-survey.md); effect internals in [09](09-active-effects.md); enrichers in [11](11-rich-text-enrichers.md).

---

## 1. `game.a5e`

Built as a literal in the system `init` hook (`src/hooks/init.ts:126-181`). Two keys are added later: `activeEffects.options` (at `i18nInit`, `src/hooks/init.ts:265-268`) and `ConditionManager` (in `setup`, `src/hooks/setup.ts:22-25`). Dialog instances are cached under `game.a5e.dialogs.*` lazily (`src/hooks/renderSettings.ts:77`, `src/hooks/renderPartyViewer.ts:9`).

| Path | Value | Cite |
|---|---|---|
| `game.a5e.applications.ActorSheetA5e` / `.ItemSheetA5e` | Sheet classes | `src/hooks/init.ts:127-130` |
| `game.a5e.activeEffects.conditions.ConditionManager` | The `ConditionManager` **class** (not the instance) | `src/hooks/init.ts:132` |
| `game.a5e.activeEffects.EffectOption` | Effect-option class | `src/hooks/init.ts:133` |
| `game.a5e.activeEffects.options` | Change-key registry per actor type, `{character, npc, …, all}` → `{allOptions, baseOptions, derivedOptions}`. `{}` until `i18nInit` | `src/hooks/init.ts:134`, `src/hooks/init.ts:267`; [09](09-active-effects.md) §3 |
| `game.a5e.activeEffects.effectsPanel` | `null` placeholder | `src/hooks/init.ts:135` |
| `game.a5e.compendium.applicationClass` | `CompendiumBrowser` class | `src/hooks/init.ts:137-139` |
| `game.a5e.config` | The same object as `CONFIG.A5E` | `src/hooks/init.ts:62`, `src/hooks/init.ts:140` |
| `game.a5e.dice.D20Roll` | `D20Roll` class | `src/hooks/init.ts:141-143` |
| `game.a5e.documentClasses.{ActorA5E, ItemA5E, TokenDocumentA5E, TokenA5E}` | Document and placeable classes | `src/hooks/init.ts:144-149` |
| `game.a5e.dialogs.{bonuses.{abilities,damage,healing,skills}, partyViewer}` | Dialog instance cache | `src/hooks/init.ts:150-158` |
| `game.a5e.macros.{activateActionMacro, activateItemMacro, createMacro}` | Hotbar macro helpers (§6) | `src/hooks/init.ts:159-163` |
| `game.a5e.managers` | 18 manager **classes**: A5eEnricherManager, ActionsManager, ActorGrantsManager, BonusesManager, ContainerManager, EffectAreaManager, ForeignDocumentManager, HitDiceManager, ItemGrantsManager, ModifierManager, ResourceConsumptionManager, RestManager, RevitalizeManager, RollOverrideManager, RollPreparationManager, RollStateManager, SpellBookManager, TokenPreviewManager | `src/hooks/init.ts:164`, `src/managers/index.ts:20-39` |
| `game.a5e.migrations.{MigrationList, MigrationRunner, handleMigration, handlePackMigration, handleDocumentMigration, lock}` | Migration entry points. **All of these write** ([12](12-migrations-and-prior-survey.md)) | `src/hooks/init.ts:165-172` |
| `game.a5e.settings` | `{}` (the store is commented out) | `src/hooks/init.ts:173-175` |
| `game.a5e.utils.getDeterministicBonus` | Formula → number without dice ([07](07-roll-time-math.md)) | `src/hooks/init.ts:176-180` |
| `game.a5e.ConditionManager` | The `ConditionManager` **instance**: `.conditions` (a Map), `.get(id)`, `.getActorConditions(actor)` | `src/hooks/setup.ts:25`, `src/managers/ConditionManager.ts:117-128` |

`ConditionManager.get(id)` and `getActorConditions(actor)` are pure reads (`src/managers/ConditionManager.ts:121-128`). `init()` and `configureStatusEffects()` mutate `CONFIG.statusEffects` (`src/managers/ConditionManager.ts:100-112`) and must not be called from a macro.

Not on `game.a5e`: the `ActiveEffectA5E` class (registered as `CONFIG.ActiveEffect.documentClass`, `src/hooks/init.ts:64`) and the roll classes (`CONFIG.Dice.BaseRoll`, `D20Roll`, `DamageRoll`, `src/hooks/init.ts:77-80`).

## 2. `CONFIG.A5E`

`CONFIG.A5E = A5E`, the object exported from `src/config.ts`, set at the very start of `init` (`src/hooks/init.ts:62`). Its keys are localized in place at `i18nInit` for the properties listed in `src/config/registerPreLocalizationProperties.ts` (`src/hooks/init.ts:265-266`). Table-by-table coverage is in [10](10-config-tables.md). For macros: read it after `i18nInit` to get display strings rather than i18n keys.

Other `CONFIG` changes made by A5E: `CONFIG.ActiveEffect.changeTypes` and `expiryAction = 'delete'` (`src/hooks/init.ts:107-117`); `CONFIG.Dice.terms.d = BaseDie`, plus D20Die and ExpertiseDie (`src/hooks/init.ts:82-87`); `CONFIG.statusEffects` replaced in `setup` ([09](09-active-effects.md) §7.1); and two enrichers pushed onto `CONFIG.TextEditor.enrichers` ([11](11-rich-text-enrichers.md)).

---

## 3. Hooks the system fires

**Concept: a hook is a publish/subscribe event, like a Salesforce platform event.** `Hooks.callAll(name, ...args)` notifies every subscriber and ignores return values. (`Hooks.call` would let a subscriber cancel by returning `false`; A5E never uses `Hooks.call` for its own events.) Subscribe with `Hooks.on('a5e.rollSkillCheck', (actor, data, rolls) => …)`.

| Hook | Arguments | When it fires | Cite |
|---|---|---|---|
| `a5e.actorDamaged` | `actor, {prevHp:{value,temp}, damageRolls}` | `applyBulkDamage`, **before** the HP update is written | `src/documents/actor/actor.svelte.ts:1954-1958` |
| `a5e.actorDamaged` | `actor, {prevHp:{value,temp}, damage, damageType}` | `applyDamage`, before the update | `src/documents/actor/actor.svelte.ts:1984-1989` |
| `a5e.actorHealed` | `actor, {prevHp:{value,temp}, healingRolls}` | `applyBulkHealing`, before the update | `src/documents/actor/actor.svelte.ts:2035-2039` |
| `a5e.actorHealed` | `actor, {prevHp:{value,temp}, healing, healingType}` | `applyHealing`, before the update. Not fired when temp-HP healing is rejected | `src/documents/actor/actor.svelte.ts:2057-2063`, `src/documents/actor/actor.svelte.ts:2075-2080` |
| `a5e.inspirationUsed` / `a5e.inspirationGained` | `actor` | `toggleInspiration`, right after the (un-awaited) update call | `src/documents/actor/actor.svelte.ts:2523-2535` |
| `a5e.rollAbilityCheck` | `actor, {abilityKey, expertiseDie, rollFormula, rollMode}, rolls` | After the rolls are evaluated, before the chat message is created | `src/documents/actor/actor.svelte.ts:2613-2621` |
| `a5e.rollSavingThrow` | `actor, {abilityKey, expertiseDie, rollFormula, rollMode}, rolls` | Saving throw (not death) | `src/documents/actor/actor.svelte.ts:2759-2764`, `src/documents/actor/actor.svelte.ts:2771-2774` |
| `a5e.rollDeathSavingThrow` | Same as above | Death save, just before `updateDeathSavingThrowFigures` | `src/documents/actor/actor.svelte.ts:2766-2770` |
| `a5e.rollSkillCheck` | `actor, {abilityKey, expertiseDie, rollFormula, rollMode, skillKey}, rolls` | Skill check | `src/documents/actor/actor.svelte.ts:2908-2917` |
| `a5e.itemActivate` | `item, {action}` | `shareItemDescription`, after the (un-awaited) chat message and optional item macro | `src/documents/item/item.svelte.ts:856-881` |
| `a5e.itemActivate` | `item, {actionId, action, dialog, macro, options, rolls}` | Action activation, after the chat card is created | `src/documents/item/item.svelte.ts:985-994` |
| `a5e.rollHitDice` | `actor, {dieSize, dieCount, formula, newHp, roll, quantity}` | After the hit-die update and its chat card (two code paths) | `src/managers/HitDiceManager.ts:155-157`, `src/managers/HitDiceManager.ts:198-199`, payload `src/managers/HitDiceManager.ts:265-272` |
| `a5e.preRest` | `restManager, {data, updates, summary}` | After rest restoration is computed, **before** the actor and item updates are written. A subscriber may mutate `updates` | `src/managers/RestManager.ts:69-74` |
| `a5e.restCompleted` | `restManager, {data, updates, summary, message}` | After the updates and the summary chat message | `src/managers/RestManager.ts:96-102` |
| `a5e.measuredTemplatePlaced` | `item, templateData, userId` | After a template preview is placed | `src/managers/TemplatePreparationManager.js:71-73` |
| `a5e.getA5EToolsSceneControlButtons` | `controls` | Inside A5E's `getSceneControlButtons` listener, after it adds the `a5eTools` group | `src/hooks/renderApplication.ts:36` |
| `a5e.bloodied` / `a5e.unconscious` / `a5e.dead` | `actor, isApplied: boolean` | HP automation toggles that status (`a5e.${conditionId}`; NPCs get `dead` in place of `unconscious`) | `src/documents/activeEffect/utils/automateHpConditions.js:20-23`, `src/documents/activeEffect/utils/automateHpConditions.js:41`, `src/documents/activeEffect/utils/automateHpConditions.js:47` |
| `updateActor` (core name) | `vehicle, {}, {diff:true}, userId` | **A5E re-fires the core hook** to refresh vehicles driven by an updated creature | `src/documents/actor/actor.svelte.ts:4160-4168` |

## 4. Core hooks the system listens to

Registered in the entry module `src/a5e.ts` unless noted otherwise.

| Hook | Handler | What it does | Cite |
|---|---|---|---|
| `init` (once) | `init` | Sets CONFIG classes and models, builds `game.a5e`, registers sheets, enrichers and keybindings, preloads templates | `src/a5e.ts:22`, `src/hooks/init.ts:61-277` |
| `i18nInit` (once) | inline | Pre-localizes `CONFIG.A5E`; builds `game.a5e.activeEffects.options` | `src/hooks/init.ts:265-268` |
| `setup` (once) | `setup` | Registers settings, logic roll functions, canvas layers, extra and homebrew content, compendium field index, GM title; creates ConditionManager and status effects | `src/a5e.ts:23`, `src/hooks/setup.ts:11-28` |
| `ready` (once) | `ready` | Registers `hotbarDrop`; collects synergies; **runs migrations** (`handleMigration`); changelog popup and incompatibility dialog (GM only); key-press logger; theme; constructs `SocketManager` | `src/a5e.ts:24`, `src/hooks/ready.ts:60-72` |
| `canvasInit` | `canvasInit` | Replaces the token HUD with `TokenHUDA5e` | `src/a5e.ts:26`, `src/hooks/canvasInit.ts:3-5` |
| `canvasReady` | `canvasReady` | Mounts the effects panel when setting `showEffectsPanel` allows | `src/a5e.ts:27`, `src/hooks/canvasReady.ts:18-24` |
| `getActorContextOptions` / `getItemContextOptions` / `getCompendiumContextOptions` | `getDocumentDirectoryContext` | Adds directory context-menu entries | `src/a5e.ts:29-37` |
| `createActor` | `createActor` | Unless the actor came from a compendium: adds basic maneuvers and default interactions (characters and NPCs) or driver features (vehicles). This is why every sample carries the same interaction items ([09](09-active-effects.md) §9) | `src/a5e.ts:39`, `src/hooks/createActor.ts:2-14` |
| `createToken` | `createToken` | GM only: rolls randomized NPC HP when setting `randomizeNPCHitPoints` is on | `src/a5e.ts:40`, `src/hooks/createToken.ts:4-22` |
| `updateActor` | `updateActor` | When ownership changes, drops the cached sheet | `src/a5e.ts:42`, `src/hooks/updateActor.ts:2-15` |
| `renderAbstractSidebarTab` | `renderAbstractSideBarTab` | Adds a compendium-browser button to the Compendium tab | `src/a5e.ts:44`, `src/hooks/renderAbstractSidebarTab.ts:4-30` |
| `renderApplicationV2` | `renderApplication` (exported as `setupPartyViewerButton`) | **Registers a new `getSceneControlButtons` listener every time any ApplicationV2 renders.** It never unsubscribes, so listeners accumulate | `src/a5e.ts:45`, `src/hooks/renderApplication.ts:3-37` |
| `renderChatMessageHTML` | `renderChatMessageHTML` | Styles A5E chat cards; hides blind and whisper content | `src/a5e.ts:46`, `src/hooks/renderChatMessageHTML.ts:7-47` |
| `preCreateChatMessage` | `preCreateChatMessage` | Sets `flags.core.canPopout` on the creating client's message | `src/a5e.ts:47`, `src/hooks/preCreateChatMessage.ts:1-7` |
| `preDeleteChatMessage` | `preDeleteChatMessage` | Unmounts a message's Svelte component | `src/a5e.ts:48`, `src/hooks/preDeleteChatMessage.ts:3-7` |
| `renderSettings` | `renderSettings` | Adds the A5E section and dialog buttons to the settings sidebar | `src/a5e.ts:49`, `src/hooks/renderSettings.ts:4-85` |
| `renderTokenHUDA5e` | `renderTokenHUDA5E` | Token-HUD effects palette tweaks | `src/a5e.ts:50`, `src/hooks/renderTokenHUDA5E.ts:5-17` |
| `renderHeadsUpDisplayContainer` | `renderHeadsUpDisplayContainer` | Adds a label with an icon and total to the HUD container | `src/a5e.ts:51`, `src/hooks/renderHeadsUpDisplayContainer.ts:4-22` |
| `hotbarDrop` | `hotbarDrop` (registered in `ready`) | An Item dropped on the hotbar becomes `game.a5e.macros.createMacro` and returns `false` | `src/hooks/ready.ts:61`, `src/hooks/hotBarDrop.ts:2-7` |
| `updateActor`, `createItem` / `deleteItem` / `updateItem`, `create` / `update` / `deleteActiveEffect` | per-document `reactive` subscribers | Svelte reactivity wrappers: each document's `reactive` getter subscribes to its own update hooks and unsubscribes when unobserved | `src/documents/actor/actor.svelte.ts:161-204`, `src/documents/item/item.svelte.ts:76-103`, `src/documents/activeEffect/ae.svelte.ts:23-39` |
| `controlToken`, `updateActor`, `*ActiveEffect` | effects-panel component | UI refresh | `src/view/huds/A5EEffectsPanel.svelte:75-107` |

`src/hooks/setupIndicies.ts` is empty (0 lines).

---

## 5. Sockets

**Concept: a socket is a message bus between connected clients.** A player's client cannot create documents it lacks permission for, so it broadcasts a request and the GM's client does the work.

| Item | Value | Cite |
|---|---|---|
| Channel | `system.a5e` | `src/managers/SocketManager.ts:2` |
| Listener | Registered when `ready` runs `new SocketManager()`. The instance is held in a local variable, not exposed on `game.a5e` | `src/hooks/ready.ts:70-71`, `src/managers/SocketManager.ts:4-25` |
| Requests handled | `placeBehaviorRegion`, payload `{document: RegionDocument data, sceneId?}`. Only the **active GM** acts: `scene.createEmbeddedDocuments('Region', [doc])` | `src/managers/SocketManager.ts:18-20`, `src/managers/SocketManager.ts:28-40`, `src/managers/SocketManager.ts:43-50` |
| Emitters | Region layer (spell areas) | `src/canvas/layers/region.ts:54`, `src/canvas/layers/region.ts:146` |
| Any other `request` | The listener **throws** `Received unsupported socket emission` on every receiving client | `src/managers/SocketManager.ts:21-22` |

A macro has no reason to emit on this channel.

---

## 6. Macros

| Function | Signature | Effect | Cite |
|---|---|---|---|
| `game.a5e.macros.createMacro` | `(data: {uuid, actionId?}, slot)` | Reuses or **creates a `Macro` document** whose command calls one of the two functions below, then assigns it to a hotbar slot. Warns and stops if the item is unowned | `src/macros/createMacro.js:9-44` |
| `game.a5e.macros.activateItemMacro` | `(itemName)` | Finds the item by name on the speaker's actor (token first, then actor); runs **`item.activate()`** (dialogs, chat, consumption) | `src/macros/activateItemMacro.js:7-27` |
| `game.a5e.macros.activateActionMacro` | `(itemName, actionId)` | The same, then **`item.activate(actionId)`** | `src/macros/activateActionMacro.js:8-33` |
| Item macro (`item.system.macro`) | Script body run as `AsyncFunction('actor', 'item', 'options', macro)` | Runs only when `shareItemDescription` is called with `options.executeMacro` | `src/documents/item/item.svelte.ts:858-878` |

Dropping an item on the hotbar runs `createMacro` through the `hotbarDrop` hook (`src/hooks/hotBarDrop.ts:2-7`).

---

## 7. Settings

All settings live in the `a5e` namespace and are registered in `setup` from the list in `src/settings/settings.ts` (`src/settings.ts:5-14`). There are two menus, `SystemSettings` and `ThemeSettings` (`src/settings.ts:16-32`). Counted: **18 client-scope and 52 world-scope keys**. Reading a setting with `game.settings.get('a5e', key)` is a Foundry core read with no side effect. `CONFIG.A5E.refreshableSettings` = `{'automatedConditions'}` (`src/config/registerSettingsConfig.ts:1-5`).

Settings an export macro should record in `meta`, because they change prepared data, labels or rules:

| Key | Scope / default | Why it matters | Cite |
|---|---|---|---|
| `replaceFatigueAndStrife` | world / `false` | Fatigue becomes exhaustion and strife disappears; this changes condition labels, levels and changes ([09](09-active-effects.md) §7) | `src/settings/settings.ts:585`; read at `src/managers/ConditionManager.ts:84`, `src/documents/actor/actor.svelte.ts:3646-3649` |
| `customConditionIcons` | world / `{}` | Condition icons | `src/settings/settings.ts:306`; `src/managers/ConditionManager.ts:34` |
| `automatedConditions` | world / all condition keys | Which conditions are automated | `src/settings/settings.ts:241` |
| `automateBloodiedApplication`, `automateUnconsciousApplication` | world / `true` | HP status automation | `src/settings/settings.ts:253`, `src/settings/settings.ts:265`; `src/documents/actor/actor.svelte.ts:4175-4178` |
| `currencyWeight` | world / `true` | Inventory weight includes coins (an actor flag `trackCurrencyWeight` overrides it) | `src/settings/settings.ts:78`; `src/utils/calculateInventoryWeight.ts:39-44` |
| `homebrewContent`, `disabledCompendiaSources` | world | Extend or filter `CONFIG.A5E` in `setup` | `src/settings/settings.ts:289`, `src/settings/settings.ts:820`; `src/config/registerHomebrewContentConfig.ts:5` |
| `5eStyleDeathSaves`, `5eStyleExpertise`, `5eStyleJackOfAllTrades`, `useNPCExpertisePassiveRulesForCharacters`, `simpleInitiative`, `simpleRests`, `critCalculationMode` | world | Rule variants (mostly roll-time) | `src/settings/settings.ts:489`, `src/settings/settings.ts:501`, `src/settings/settings.ts:513`, `src/settings/settings.ts:162`, `src/settings/settings.ts:597`, `src/settings/settings.ts:609`, `src/settings/settings.ts:456`; e.g. `src/documents/actor/actor.svelte.ts:2273`, `src/combat/getInitiativeFormula.js:19` |
| `showFavorPoints` | world / `false` | Favor points shown; also gates default interactions on create | `src/settings/settings.ts:721`; `src/hooks/createActor.ts:86` |
| `systemMigrationVersion`, `worldSchemaVersion` | world (hidden) | Migration state ([12](12-migrations-and-prior-survey.md)) | `src/settings/settings.ts:833`, `src/settings/settings.ts:844` |
| `gamemasterTitle` | world / `'Narrator'` | Replaces the "GM" label at setup | `src/settings/settings.ts:669`; `src/hooks/updateGMTitle.ts:1-5` |

---

## 8. Safe document methods for a read-only export macro

**Concept: a side-effect-free (pure) read**, as opposed to a mutation. The export macro should only read the *prepared* actor, which Foundry has already built in memory ([01](01-orientation.md), [09](09-active-effects.md) §6). Anything that calls `update`, `create*Documents`, `ChatMessage.create`, `Roll#evaluate` or `toMessage`, or `render(…)`, or that fires a5e hooks, is out. Re-running `prepare*` sub-methods is also out: they are not idempotent (for example, `prepareHitPointBonuses` adds the bonus onto whatever `hp.max` already holds, `src/documents/actor/actor.svelte.ts:1164-1173`). If a fresh preparation is needed, that is Foundry core's `reset()` / `prepareData()` (core behavior, not in this source).

Audit method: each method below was read for calls that write to the database, post chat, roll, render, or notify. "Pure" means none were found in the method body or in the A5E helpers it calls. Helpers that are not in this source (Foundry core) are marked.

### 8.1 Actor (`ActorA5E`, `src/documents/actor/actor.svelte.ts`)

| Member | Signature → return | Side effects | Cite |
|---|---|---|---|
| `isCreature()` / `isChar()` / `isNPC()` / `isFollower()` / `isParty()` / `isVehicle()` | `() → boolean` | none | `src/documents/actor/actor.svelte.ts:223-245` |
| `actorEffects` | getter → `ActiveEffect[]` (actor-level only) | none | `src/documents/actor/actor.svelte.ts:252-254` |
| `allApplicableEffects()` | generator → actor effects plus item effects that are transfer or passive | none. It does **not** filter by `active`; check `effect.active` yourself | `src/documents/actor/actor.svelte.ts:503-511` |
| `temporaryEffects` | getter → active temporary or `onUse` effects, sorted by name | none | `src/documents/actor/actor.svelte.ts:294-305` |
| `availableSpellSlots` | getter → slot levels with `max > 0 && current > 0` | none | `src/documents/actor/actor.svelte.ts:257-267` |
| `isBloodied` | getter → `hp.value / hp.max ≤ 50%` | none (gives NaN logic when `max` is 0) | `src/documents/actor/actor.svelte.ts:270-275` |
| `visionData` | getter → `{hasBlindsight, hasDarkvision, hasTremorsense, hasTruesight, senses}` | none | `src/documents/actor/actor.svelte.ts:308-321` |
| `coins`, `wealth` | getters → currency map; `{coins, wealth}` in gold | none (for a party, iterates its members) | `src/documents/actor/actor.svelte.ts:328-364` |
| `classes` | getter (characters) → `{slug: classItem}` | none. `_lazy.classes` is reset but never filled, so it is recomputed on every call | `src/documents/actor/actor.svelte.ts:371-380`, `src/documents/actor/actor.svelte.ts:539-541` |
| `culture`, `heritage` | getters → the first item of that type | none | `src/documents/actor/actor.svelte.ts:383-395` |
| `heightWeightFormulas` | getter → `{height, weight}` formula strings | none (the companion `rollHeightAndWeight` writes) | `src/documents/actor/actor.svelte.ts:397-405` |
| `totalSupply` (`supply` is deprecated) | getter → number | none | `src/documents/actor/actor.svelte.ts:447-467` |
| `hitPointFormula` | getter (NPCs) → e.g. `"8d8 + 16"` | none | `src/documents/actor/actor.svelte.ts:472-492` |
| `migrationVersion` | getter → `system.migrationData.version` | none | `src/documents/actor/actor.svelte.ts:285-287` |
| `driver`, `sizeCollisionFormula`, `defaultCollisionFormula` | vehicle getters | none (`fromUuidSync`) | `src/documents/actor/actor.svelte.ts:277-282`, `src/documents/actor/actor.svelte.ts:778-786` |
| `getRollData(item = null)` | → object | **Hidden inputs:** it adds `data.target` when the current user has exactly one token targeted (`src/documents/actor/actor.svelte.ts:2168-2173`), so **clear targets before exporting**. It returns shallow copies whose nested objects are the actor's live data (e.g. `data.skills[key] = skill`, `src/documents/actor/actor.svelte.ts:2122-2127`), so do not mutate the result. See [08](08-getrolldata.md) | `src/documents/actor/actor.svelte.ts:2088-2206` |
| `getDefaultAbilityCheckData(abilityKey, options = {})` | → `{expertiseDie, rollFormula, rollMode, visibilityMode}` | none found. This is the no-dialog, no-roll way to get a check formula | `src/documents/actor/actor.svelte.ts:2638-2668` |
| `getDefaultSavingThrowData(abilityKey \| undefined, options = {})` | → `{expertiseDie, rollMode, rollFormula, visibilityMode}`. With `undefined`, a death save | none found | `src/documents/actor/actor.svelte.ts:2791-2822` |
| `getDefaultSkillCheckData(skillKey, options = {})` | → `{abilityKey, rollMode, expertiseDie, rollFormula, visibilityMode}` | none found | `src/documents/actor/actor.svelte.ts:2934-2986` |
| `isLootableBy(user)` | → `canUserModify(user, 'update')` (core) | none | `src/documents/actor/actor.svelte.ts:2422-2424` |
| `createGroupUpdate()` | → an empty batch object | none (`applyGroupUpdate` writes) | `src/documents/actor/actor.svelte.ts:3725-3732` |
| `actor.BonusesManager` | `get*Formula(…)`, `getDefaultSelections(…)`, `prepare*Bonuses(…)` → strings or arrays | none found (no write calls in the file) | `src/managers/BonusesManager.ts:40-739` |
| `actor.grants` (characters) | `byType(type)`, `byAppliedType(type)`, `getGrantedTraits(type)` | none. **Every other method writes or opens dialogs** | `src/managers/ActorGrantsManager.ts:73-101` |
| `actor.spellBooks` | `default`, `spells`, `first()`, `getSpellDCString()`; `get(id).stats` | none. `add`, `remove` and `removeAll` write | `src/managers/SpellBookManager.ts:37-97` |
| `actor.HitDiceManager` | `availableList`, `max`, `value`, `smallest`, `largest`, `bySize` | none. `consumeHitDice` and `rollHitDice` write, roll and post chat | `src/managers/HitDiceManager.ts:40-89` |

The getters' helper chain (`RollOverrideManager.resolveExpertiseDie/resolveRollMode`, `src/managers/RollOverrideManager.ts:12-121`; `getRollFormula`, `src/utils/getRollFormula.ts:16-35`) builds local arrays and strings only. `ModifierManager` and `constructD20RollFormula` are covered in [07](07-roll-time-math.md).

Prepared-data quirk: building `SpellBookManager` during `prepareData` replaces each `actor.system.spellBooks[id]` with a `SpellBook` DataModel instance (`src/managers/SpellBookManager.ts:15-29`). When serializing, read `.stats` and the fields, or call the model's `toObject()` (a core DataModel method).

### 8.2 Item (`ItemA5E`, `src/documents/item/item.svelte.ts`)

| Member | Signature → return | Side effects | Cite |
|---|---|---|---|
| `isActionItem()`, `isOriginItem()`, `isType(t)` | → boolean | none | `src/documents/item/item.svelte.ts:120-147` |
| `sourceId`, `slug` | getters → compendium source UUID; `system.slug` or the slugified name | none | `src/documents/item/item.svelte.ts:158-165` |
| `class` | getter (archetypes) → the parent class item | **Hidden side effect: shows an error toast** (`ui.notifications.error`) if the archetype has no `system.class` | `src/documents/item/item.svelte.ts:172-186` |
| `classLevels`, `associatedLevels`, `archetype`, `averageHP`, `hitDice`, `isStartingClass`, `maxHP`, `totalHitDice` | class / archetype getters | none (`maxHP` calls the pure `prepareMaxHitPoints`, `src/documents/item/item.svelte.ts:660-670`) | `src/documents/item/item.svelte.ts:189-283` |
| `container` | getter → the container item | none, but **it returns a Promise** for items inside a compendium pack (`getDocument`) | `src/documents/item/item.svelte.ts:290-299` |
| `containerItemNames`, `contents`, `weight` | getters | none | `src/documents/item/item.svelte.ts:302-330` |
| `spellBook` | getter → the spellbook id of a spell | none | `src/documents/item/item.svelte.ts:337-343` |
| `getRollData()` | → `{...core item roll data}`; class items add `actorTransfer: {level, hitDiceSize, hitDiceUsed}` | none | `src/documents/item/item.svelte.ts:1553-1591` |
| `item.actions` (an `ActionsManager`, which is a `Map` of actions) | `get(id)`, `count`, `first`, `default`, `activationTypes`, `hasConsumer` / `hasMacro` / `hasPrompt` / `hasRange` / `hasRoll`, `getName(n)`, `getConsumers(id)`, `getPrompts(id)`, `getRolls(id)` | none | `src/managers/ActionsManager.ts:6-94` |
| action (`A5EActionData`) | `item`, `invalidRolls`, `invalidPrompts`, `selectedEffects`, `requiresConcentration`, `getDefaultIds(p)`, `getConsumersByType()`, `getPromptsByType()`, `getRollsByType()`, `filterRollsByType(t)` | none | `src/dataModels/item/actions/ActionDataModel.ts:222-295` |
| roll `getFormula()` (attack, damage, generic, healing) | → formula string, or `null` (an attack roll with no actor) | none. **Bug:** the attack version reads `outgoing.experiseDice` (misspelt), so outgoing attack expertise dice are never included | `src/dataModels/item/actions/ActionRollsDataModel.ts:230-255`, `src/dataModels/item/actions/ActionRollsDataModel.ts:248`, `src/dataModels/item/actions/ActionRollsDataModel.ts:287-301`, `src/dataModels/item/actions/ActionRollsDataModel.ts:330-344`, `src/dataModels/item/actions/ActionRollsDataModel.ts:375-389` |

### 8.3 Active effect (`ActiveEffectA5E`, `src/documents/activeEffect/ae.svelte.ts`)

| Member | Return | Side effects | Cite |
|---|---|---|---|
| `active` | boolean (the equipped gate for passive effects on objects) | none | `src/documents/activeEffect/ae.svelte.ts:185-198` |
| `parentItem`, `isLocked` | item, or boolean | none | `src/documents/activeEffect/ae.svelte.ts:200-219` |
| `getStatuses()` | `Set` of condition ids | none | `src/documents/activeEffect/ae.svelte.ts:221-237` |
| `equals(other)` | boolean | none (compares deep clones) | `src/documents/activeEffect/ae.svelte.ts:547-570` |
| static `applyChange(target, change, {replacementData, modifyTarget})` | changes map | **Mutates `target` unless `modifyTarget: false`**, and mutates `replacementData.original` (`src/documents/activeEffect/ae.svelte.ts:246-251`) | `src/documents/activeEffect/ae.svelte.ts:242-283` |

### 8.4 Not safe: writes, chat, rolls, dialogs, grants, migrations

| Area | Members | Why | Cite |
|---|---|---|---|
| Actor HP | `applyDamage`, `applyBulkDamage`, `applyHealing`, `applyBulkHealing` | update, a5e hooks, floating numbers | `src/documents/actor/actor.svelte.ts:1922-2081` |
| Actor rolls | `rollAbilityCheck`, `rollSavingThrow`, `rollDeathSavingThrow`, `rollSkillCheck`, `rollHitDice`, `rollHeightAndWeight`, `rollCollision`, `createConcentrationCheckCard` | a dialog unless `skipRollDialog`, dice, chat, hooks; death saves and height/weight also update | `src/documents/actor/actor.svelte.ts:2563`, `src/documents/actor/actor.svelte.ts:2695`, `src/documents/actor/actor.svelte.ts:2707`, `src/documents/actor/actor.svelte.ts:2712`, `src/documents/actor/actor.svelte.ts:2859`, `src/documents/actor/actor.svelte.ts:407-444`, `src/documents/actor/actor.svelte.ts:788-862`, `src/documents/actor/actor.svelte.ts:3013` |
| Actor rest and resources | `triggerRest`, `triggerLongRest`, `updateDeathSavingThrowFigures`, `rechargeGenericResource`, `recoverExertionUsingHitDice`, `recoverPsionicPointsUsingHitDice` | update, chat, hooks (`a5e.preRest` / `a5e.restCompleted`) | `src/documents/actor/actor.svelte.ts:2244-2396` |
| Actor edits | `toggleInspiration`, `toggleElite`, `toggleStatusEffect`, `transferItemToActor`, `deleteBonus`, `duplicateBonus`, `_fixNestedUuids`, `applyGroupUpdate`, party `distributeCoins` / `distributeXP` / `removeMember` | update, create or delete | `src/documents/actor/actor.svelte.ts:2523-2562`, `src/documents/actor/actor.svelte.ts:3599-3718`, `src/documents/actor/actor.svelte.ts:2429`, `src/documents/actor/actor.svelte.ts:3338-3409`, `src/documents/actor/actor.svelte.ts:3735`, `src/documents/actor/actor.svelte.ts:3457-3585` |
| Actor dialogs | `addBonus`, `configureBonus`, every `configure*` | open applications | `src/documents/actor/actor.svelte.ts:3036-3336` |
| Actor preparation | `prepareData`, `prepare*` sub-methods, `applyActiveEffects` | in-memory and not idempotent when called piecemeal | `src/documents/actor/actor.svelte.ts:537-1915` |
| Item | `activate`, `shareItemDescription`, `showActionActivationDialog`, `revitalize`, `recharge`, `rollCountdown`, `configureItem`, `toggleFavorite`, `toggleAttunement` / `DamagedState` / `EquippedState` / `Unidentified` / `Prepared`, `duplicateItem`, `duplicateObject` | chat, dialogs, rolls, updates; `activate` can run the item macro | `src/documents/item/item.svelte.ts:720-1537` |
| Actions | `setDefaultAction`, `add`, `addBehavior`, `configure`, `editBehavior`, `deleteBehavior`, `duplicate`, `remove`, static `add*` | update or open a sheet | `src/managers/ActionsManager.ts:99-554` |
| Effects | `duplicateEffect`, `toggleActiveState`, `transferEffect` | create or update | `src/documents/activeEffect/ae.svelte.ts:489-545` |
| Grants | `createInitialGrants`, `createLeveledGrants`, `removeGrant*`, `removeAll` | dialogs, item creation, update | `src/managers/ActorGrantsManager.ts:103-717` |
| Global | `game.a5e.migrations.*`, `ConditionManager.init` / `configureStatusEffects`, `game.a5e.macros.*` | write documents or settings; mutate `CONFIG` | §1, §6 |
| Text | `TextEditor.enrichHTML` | evaluates immediate `[[…]]` rolls and check/save `dc` formulas ([11](11-rich-text-enrichers.md) §5) | `src/managers/A5eEnricherManager.ts:429-431` |

Also avoid `reactive` (actor, item and effect getters). It registers a Svelte subscription through `createSubscriber` (`src/documents/actor/actor.svelte.ts:160-216`, `src/documents/item/item.svelte.ts:109-113`). Its behaviour outside a Svelte component is Svelte library behavior, not in this source, and a macro gains nothing from it.

### 8.5 What a macro can reach at all

This agrees with [07](07-roll-time-math.md) §9. The system ships as one bundled script, so a macro reaches only what is hung on globals or documents:

- `game.a5e.*` (§1), including `game.a5e.utils.getDeterministicBonus` and the `game.a5e.managers.*` classes (`src/hooks/init.ts:164`, `src/hooks/init.ts:176-180`).
- `CONFIG.A5E` (§2) and `CONFIG.Dice.*`: `BaseRoll`, `D20Roll`, `DamageRoll`, `BaseDie`, `D20Die`, `ExpertiseDie` (`src/hooks/init.ts:77-87`).
- Methods on actor, item, action and effect objects (§8.1-8.3).

Two additions to 07's list, both reachable through core `CONFIG` document slots:

- `CONFIG.ActiveEffect.documentClass` is `ActiveEffectA5E` (`src/hooks/init.ts:64`), which exposes the static `applyChange` (§8.3).
- `CONFIG.Actor.documentClass` and `CONFIG.Item.documentClass` are the same classes as `game.a5e.documentClasses` (`src/hooks/init.ts:65`, `src/hooks/init.ts:70`, `src/hooks/init.ts:144-149`).

Internal helpers are **not exposed directly**: `getRollFormula`, `computeSaveDC`, `getSummaryData` and the label builders under `src/utils/summaries/` are bundled modules not attached to `game.a5e`. Some are reachable *indirectly*:

- `getRollFormula` runs inside the actor `getDefault*Data` methods and the attack roll's `getFormula()` (§8.1, §8.2).
- `computeSaveDC` runs inside `RollStateManager` when it fills prompt `dc` values (`src/managers/RollStateManager.ts:2`, `src/managers/RollStateManager.ts:271`). That class is reachable as `game.a5e.managers.RollStateManager`; [07](07-roll-time-math.md) §9 gives the pure-use recipe and its `startWorkflow` caveat.

---

## 9. Open questions / not determinable from source

- Whether Svelte's `createSubscriber` does anything when `reactive` is read outside a component (library behavior).
- Foundry core `getRollData()` (the `super` call) contents, and `reset()` / `prepareData()` semantics for a refresh (core).
- Whether `game.settings.get` on an unregistered key throws (core); every key listed here is registered in `setup`.
- `ModifierManager` purity was not audited line by line here (see [07](07-roll-time-math.md)).
- The `renderApplicationV2` listener leak (§4): how many duplicate `getSceneControlButtons` listeners build up in a session depends on core render frequency.
