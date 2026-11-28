# 01 — Orientation: repo layout and the prepareData lifecycle

Scope: where things live in the A5E system source, how the system boots, and the exact order in which a character actor's data is prepared. Read at A5E tag `1.5.3` (commit `140fbef`).

All paths are relative to the A5E repo root. "Foundry core" means behaviour that lives in Foundry VTT itself and is not in this source. There is no `node_modules`, so not even the `fvtt-types` package is present, and the hand-written `types/` folder describes only A5E shapes.

## 1. Repo layout

### Top level

| Path | What it holds | Look here for |
|---|---|---|
| `src/` | All system code: TypeScript, some JavaScript, Svelte 5 UI. | Everything below. |
| `src/a5e.ts` | Entry point. Imports the stylesheet and registers every Foundry hook (`src/a5e.ts:22-51`). | Boot order. |
| `src/a5e.js` | Three-line shim for the Vite dev server that imports `a5e.ts` (`src/a5e.js:1-3`). | Nothing else. |
| `src/config.ts` | Builds the `A5E` config object at module load (`src/config.ts:2381`, exported `src/config.ts:2550`) by calling the `src/config/register*Config()` functions (`src/config.ts:2341-2375`). `init` assigns it to `CONFIG.A5E` (`src/hooks/init.ts:62`). | Lookup tables: see [10](10-config-tables.md). |
| `src/settings.ts`, `src/settings/` | World and client settings, registered from `setup` (`src/hooks/setup.ts:12`; `src/settings.ts:12`). | Keys read with `game.settings.get('a5e', …)`. |
| `src/keybindings.ts`, `src/templates.js` | Keybindings (`src/hooks/init.ts:270`) and Handlebars template preload (`src/hooks/init.ts:276`). | Rarely needed. |
| `packs/` | Compendium source data, one folder per pack (classes, spells, features, monsters …) plus `packs/ids.json`. | Compendium content: see [14](14-compendium-packs.md). |
| `build/` | Node build scripts. `npm run build:compendia` runs `build/buildCompendia.mjs` (`package.json:10`); also `migratePacks.ts`, `generateWikiContent.ts`, `build/lib/`. | How packs are compiled. |
| `compendia.mjs` | Older stand-alone pack helper: compiles `packs/` into `public/packs/<name>.db` and manages ids (`compendia.mjs:9-11`, `compendia.mjs:235`). Not what `build:compendia` runs. | Ignore unless debugging pack ids. |
| `public/` | Copied verbatim into the built system: `system.json` (manifest), `lang/en.json` (localization), `templates/`, `assets/`, `fonts/`, `packs/`. | Localization strings, the manifest. |
| `lib/ApplicationMixin/` | `SvelteApplicationMixin.svelte.ts`: glue for mounting Svelte apps as Foundry applications. | UI plumbing only. |
| `types/` | Hand-written `.d.ts` files for A5E shapes (`bonuses.d.ts`, `action.d.ts`, `rolls.d.ts`, `itemGrants.d.ts`, …). | Type shapes of bonuses, actions, rolls. |
| `package.json` | Scripts, dependencies, and the `imports` path aliases (below, `package.json:19-28`). | Aliases. |

### `src/` subdirectories

| Dir | What it holds |
|---|---|
| `apps/dataPreparationHelpers/` | Helpers for item activation (consumers, prompts, rolls) used by the activation dialog. |
| `canvas/`, `pixi/`, `scene/` | Canvas layers, token classes, token HUD, vision and detection modes, scene and token documents. Not relevant to character math. |
| `combat/`, `encounter/` | Initiative functions patched onto Foundry's `Combatant`, `Combat` and `CombatTracker` (`src/hooks/init.ts:246-256`); `CombatantA5e` and `EncounterA5e` document classes. |
| `config/` | `register*Config.ts` functions, each building one slice of `CONFIG.A5E` (actions, active effects, bonuses, classes, conditions, grants, resources …). |
| `dataModels/` | The **schemas**: Foundry `TypeDataModel`/`DataModel` subclasses for `actor/`, `item/`, `effect/`, `chat/`, `regions/`; custom field types in `fields/`; shared schema fragments in `common.ts`. |
| `dice/` | Roll formula construction, `getDeterministicBonus` (`src/dice/getDeterministicBonus.ts:11-37`), custom `Roll` and `Die` classes. |
| `documents/` | The **document classes**: `actor/actor.svelte.ts` (`ActorA5E`), `item/item.svelte.ts` (`ItemA5E`), `activeEffect/`, `chatMessage.ts`, and `sheets/` (application classes). |
| `etc/` | `Predicate.ts`. |
| `hooks/` | One file per Foundry hook handler (`init.ts`, `setup.ts`, `ready.ts`, `createActor.ts` …). |
| `interfaces/` | `A5eGame.interface.ts`. |
| `macros/` | Hotbar macro helpers (`activateItemMacro`, `activateActionMacro`, `createMacro`). |
| `managers/` | Stateful helper classes, either built during data prep (grants, bonuses, hit dice, spell books) or used at roll and rest time (rolls, rests, sockets …). |
| `migration/` | Migration runner, handlers and numbered migrations: see [12](12-migrations-and-prior-survey.md). |
| `scss/` | Styles. |
| `settings/`, `stores/` | Settings classes and Svelte stores (UI state). |
| `utils/` | Helpers such as `computeSaveDC`, `getACComponents`, `getMaxPreparedSpells`, `calculateCarryCapacity`. |
| `view/` | Svelte components for sheets, dialogs and chat cards. |

### Path aliases

`package.json` `imports` (`package.json:19-28`) defines Node "subpath imports". The source uses them instead of long relative paths:

| Alias | Resolves to |
|---|---|
| `#lib/*` | `./lib/*` |
| `#data/*` | `./src/dataModels/*` |
| `#documents/*` | `./src/documents/*` |
| `#managers/*` | `./src/managers/*` |
| `#stores/*` | `./src/stores/*` |
| `#types/*` | `./types/*` |
| `#utils/*` | `./src/utils/*` |
| `#view/*` | `./src/view/*` |

So `import { ActorA5E } from '#documents/actor/actor.svelte.ts'` (`src/hooks/init.ts:3`) means `src/documents/actor/actor.svelte.ts`.

### Where to look for what

| Question | Start at |
|---|---|
| What fields does a character store? | `src/dataModels/actor/CharacterDataModel.ts`, `src/dataModels/actor/common.ts`; see [02](02-character-actor-schema.md). |
| How is a number on the sheet computed? | `src/documents/actor/actor.svelte.ts` `prepare*` methods; see [06](06-derived-calculations.md). |
| What does `@something` mean in a formula? | `ActorA5E.getRollData` (`src/documents/actor/actor.svelte.ts:2088-2206`); see [08](08-getrolldata.md). |
| What can an Active Effect change, and when? | `src/documents/activeEffect/`, `applyActiveEffects` (`src/documents/actor/actor.svelte.ts:1846-1915`); see [09](09-active-effects.md). |
| How do class features grant things? | `src/dataModels/item/Grants/`, `src/managers/ActorGrantsManager.ts`; see [05](05-grants-and-bonuses.md). |
| Item fields (classes, spells, objects)? | `src/dataModels/item/`; see [03](03-item-schemas.md). |

## 2. Boot sequence

Foundry fires a fixed series of hooks as a world loads: `init`, then `i18nInit`, `setup`, `ready` (the order is Foundry core behaviour, not in this source). A5E subscribes in `src/a5e.ts`:

- `Hooks.once('init', init)` (`src/a5e.ts:22`), `Hooks.once('setup', setup)` (`src/a5e.ts:23`), `Hooks.once('ready', ready)` (`src/a5e.ts:24`).
- Persistent hooks: `canvasInit`, `canvasReady`, directory context menus, `createActor`, `createToken`, `updateActor`, several `render*` hooks, `preCreateChatMessage`, `preDeleteChatMessage` (`src/a5e.ts:26-51`).

### `init` (`src/hooks/init.ts:61-277`)

Runs before any documents exist. This is where the system tells Foundry which classes to use (concept: **registration**, like registering an Apex trigger handler; Foundry later instantiates whatever class `CONFIG` names).

| What | Where |
|---|---|
| `CONFIG.A5E = A5E` | `src/hooks/init.ts:62` |
| Document classes: `ActiveEffectA5E`, `ActorA5E`, `ChatMessageA5e`, `EncounterA5e`, `CombatantA5e`, `ItemA5E`, `TokenDocumentA5E`, `SceneA5E`, plus token object and ruler classes | `src/hooks/init.ts:64-75` |
| `CONFIG.Actor.trackableAttributes` (token bar choices) | `src/hooks/init.ts:66`, `src/documents/actor/trackableAttributes.js:13-37` |
| Dice: `BaseRoll`, `D20Roll`, `DamageRoll`, `BaseDie` (replaces the `d` term), `D20Die`, `ExpertiseDie` | `src/hooks/init.ts:77-87` |
| **Data models** (the `system` schemas) for Actor, ActiveEffect, ChatMessage, Item | `src/hooks/init.ts:92-95` |
| Actor data model map: `character`, `npc`, `party`, `follower`, `vehicle` | `src/dataModels/actor/actorDataModels.ts:7-13` |
| `CONFIG.ActiveEffect.changeTypes` (custom 0, multiply 10, add and subtract 20, downgrade 30, upgrade 40, override 50, conditional 60) | `src/hooks/init.ts:107-116` |
| `game.a5e` namespace (config, managers, migrations, macros, `utils.getDeterministicBonus`) | `src/hooks/init.ts:126-181` |
| Sheets: `ActorSheetA5e` for character, npc and vehicle; `PartySheetA5E`; `FollowerSheetA5E`; `ItemSheetA5e`; `ActiveEffectSheetA5e` | `src/hooks/init.ts:184-243` |
| Initiative patches | `src/hooks/init.ts:246-256` |
| On `i18nInit`: pre-localize `CONFIG.A5E` and build `game.a5e.activeEffects.options`, the list of keys an Active Effect may target, each tagged with a phase | `src/hooks/init.ts:265-268`, `src/documents/activeEffect/utils/constructEffectOptions.ts:9-102` |
| Custom text enrichers | `src/hooks/init.ts:273-274` (see [11](11-rich-text-enrichers.md)) |

### `setup` (`src/hooks/setup.ts:11-28`)

Settings (`src/hooks/setup.ts:12`), logic roll functions, canvas layers, extra and homebrew content config, compendium field indexes, and the `ConditionManager` (`src/hooks/setup.ts:22-27`).

### `ready` (`src/hooks/ready.ts:60-72`)

Hotbar drop hook, synergy collection, **`handleMigration()`** (`src/hooks/ready.ts:64`; see [12](12-migrations-and-prior-survey.md)), changelog popup, module-incompatibility warning, global theme, and the `SocketManager`.

### Actor creation side effects

- `_preCreate` stamps `system.migrationData.version` with `MigrationRunnerBase.LATEST_MIGRATION_VERSION` (`src/documents/actor/actor.svelte.ts:3814-3829`; the constant is `0.027`, `src/migration/runner/base.ts:22`) and, for characters, sets the prototype token to vision on, linked, friendly (`src/documents/actor/actor.svelte.ts:3904-3911`).
- The `createActor` hook (`src/hooks/createActor.ts:2-14`): when a character or NPC is created outside a compendium import, the creating user's client adds six basic maneuvers (`src/hooks/createActor.ts:50-82`) and the default interaction items (`src/hooks/createActor.ts:85-163`). Vehicles get driver features (`src/hooks/createActor.ts:16-47`); followers get nothing (`src/hooks/createActor.ts:3`). This is why every sample character carries degree-0 maneuvers and `interaction` items nobody chose.

## 3. The prepareData lifecycle for a character

### Concept: source data vs derived data

Foundry stores a document's **source** data (`actor._source`) in the database. When a document is loaded or changed, Foundry rebuilds the in-memory `actor.system` from source and then calls `prepareData()`, which fills in **derived data**. Derived data works like a Salesforce formula field: recomputed on every load, never saved, and writing to it changes nothing in the database. A value you read off a prepared actor is "source, plus Active Effects, plus whatever the prepare steps computed", and the step order decides which values exist at which moment.

Foundry core's default `prepareData()` runs `system.prepareBaseData` → `prepareBaseData` → `prepareEmbeddedDocuments` → `system.prepareDerivedData` → `prepareDerivedData` (Foundry core behaviour, not in this source). A5E **overrides** `prepareData()` and does not call `super.prepareData()` (`src/documents/actor/actor.svelte.ts:537-589`). It repeats that skeleton and inserts its own steps, so the order below is set by this source except where marked.

### Before prepareData: `_initialize`

`ActorA5E._initialize` (`src/documents/actor/actor.svelte.ts:520-532`) nulls `BonusesManager`, `HitDiceManager`, `grants` and `spellBooks` and, for characters, resets `classAutomationFlags = {}`, then calls Foundry core's `_initialize`, which rebuilds `system` from `_source` (Foundry core behaviour, not in this source). Fields declared `persisted: false` therefore start each preparation at their schema `initial` value (see [02](02-character-actor-schema.md)); the samples are consistent with this (all such fields are absent from stored data).

### Overview diagram

```mermaid
flowchart TD
    A["prepareData()"] --> B["clear _lazy, snapshot special statuses"]
    B --> C["system.prepareBaseData()<br/>(character model: only calls super)"]
    C --> D["prepareBaseData()"]
    D --> D1["super.prepareBaseData, _clearData (Foundry core)"]
    D1 --> D2["prepareCreatureBaseData<br/>new BonusesManager; ac.changes stub"]
    D2 --> D3["prepareCharBaseData<br/>automation flags → prepareLevelData → prof"]
    D3 --> E["prepareEmbeddedDocuments()"]
    E --> E1["super.prepareEmbeddedDocuments (Foundry core):<br/>items + effects prepared; 'initial' AE phase (inferred)"]
    E1 --> E2["new ActorInventory"]
    E2 --> F["new ActorGrantsManager"]
    F --> G["system.prepareDerivedData() (no override for character)"]
    G --> H["prepareDerivedData()"]
    H --> H1["prepareCreatureDerivedData<br/>abilities, DCs, HP bonus, skills, movement, senses, armor changes"]
    H1 --> H2["prepareCharDerivedData<br/>HitDiceManager, attunement, hit dice, exertion, favor,<br/>HP, spell resources, resources, roll overrides"]
    H2 --> I["new SpellBookManager + spellBook.prepareBaseData()"]
    I --> J["applyActiveEffects('final')"]
    J --> K["prepareArmorClass()"]
    K --> L["push changed special statuses to tokens"]
```

Each node's code location is cited in the table below (same order).

### The ordered sequence, step by step

The "available afterwards" column is what a consumer (the export macro, or a re-implementation) can rely on from that point.

| # | Step | Line | What it does | Available afterwards |
|---|---|---|---|---|
| 1 | Clear lazy cache | `src/documents/actor/actor.svelte.ts:539-541` | Resets `this._lazy = { classes: undefined }`. Nothing ever assigns `_lazy.classes` (only `src/documents/actor/actor.svelte.ts:130`, `src/documents/actor/actor.svelte.ts:374`, `src/documents/actor/actor.svelte.ts:539` reference it), so the `classes` getter recomputes from `itemTypes.class` on every call (`src/documents/actor/actor.svelte.ts:371-380`). | — |
| 2 | Snapshot special statuses | `src/documents/actor/actor.svelte.ts:544-547` | Records which `CONFIG.specialStatusEffects` were active, to diff at step 16. | — |
| 3 | `system.prepareBaseData()` | `src/documents/actor/actor.svelte.ts:552` | The character data model's override only calls `super` (`src/dataModels/actor/CharacterDataModel.ts:250-252`). Compare NPC, which sets `attributes.prof` here (`src/dataModels/actor/NPCDataModel.ts:177-181`). | Stored fields, schema defaults. |
| 4 | `prepareBaseData()` → `super.prepareBaseData()`, `this._clearData()` | `src/documents/actor/actor.svelte.ts:605-607` | `_clearData` is not defined anywhere in this source (only the call at `src/documents/actor/actor.svelte.ts:607`): Foundry core behaviour, not in this source. | — |
| 5 | `prepareCreatureBaseData` | `src/documents/actor/actor.svelte.ts:627-641` | `this.BonusesManager = new BonusesManager(this)` (`src/documents/actor/actor.svelte.ts:629`). The manager keeps a reference to `system.bonuses` (`src/managers/BonusesManager.ts:35-38`). Sets the stub `system.attributes.ac.changes = { override: null, bonuses: { components: [], value: 0 } }` (`src/documents/actor/actor.svelte.ts:633-636`). | `actor.BonusesManager` |
| 6 | `prepareCharBaseData` | `src/documents/actor/actor.svelte.ts:643-660` | `automationAvailable` = the actor has at least one `class` item (`src/documents/actor/actor.svelte.ts:646-647`). `classAutomationFlags.{classes, hitDice, hitPoints, spellResources}` = actor flag `a5e.automate*` if set, else `automationAvailable` (`src/documents/actor/actor.svelte.ts:649-654`). | `actor.automationAvailable`, `actor.classAutomationFlags` |
| 6a | `prepareLevelData` | `src/documents/actor/actor.svelte.ts:678-703` | Automation off: `levels = { character: system.details.level, classes: {} }` (`src/documents/actor/actor.svelte.ts:681-688`). On: sums `class` items' stored `system.classLevels`, keyed by `system.slug` or slugified name (`src/documents/actor/actor.svelte.ts:690-702`). Reads stored item data only, because items are not prepared yet. | `actor.levels` |
| 6b | Proficiency bonus | `src/documents/actor/actor.svelte.ts:659` | `system.attributes.prof = max(2, floor((levels.character + 7) / 4))`. | `system.attributes.prof` |
| 7 | `prepareEmbeddedDocuments()` → `super.prepareEmbeddedDocuments()` | `src/documents/actor/actor.svelte.ts:591-592` | **Foundry core**: prepares each embedded Item and ActiveEffect (runs the item lifecycle in section 4). The source never calls `applyActiveEffects('initial')` itself (the only call is `'final'`, `src/documents/actor/actor.svelte.ts:573`), and the A5E override accepts a phase argument (`src/documents/actor/actor.svelte.ts:1846`). So the `'initial'` phase must come from Foundry core, almost certainly from inside this `super` call as in earlier Foundry versions. Not determinable from source. | Prepared items (`casting`, `actions`, item `grants`, `system.ac.formula`); initial-phase Active Effect changes applied to `system`; `actor.statuses`; `actor.overrides` |
| 7a | `ActorInventory` | `src/documents/actor/actor.svelte.ts:594-595` | `this.inventory = new ActorInventory(this, itemTypes.object)`, wrapping `system.currency` in a `Currency` object (`src/documents/actor/ActorInventory.ts:10-18`). | `actor.inventory` |
| 8 | `ActorGrantsManager` | `src/documents/actor/actor.svelte.ts:558` | Characters only. Collects every **applied** grant (plus every `resource` grant, applied or not) from items of type feature, archetype, background, class, culture, heritage (`src/managers/ActorGrantsManager.ts:26`, `src/managers/ActorGrantsManager.ts:30-62`). It reads `item.system.grants`, not `actor.system.grants`. | `actor.grants` |
| 9 | `system.prepareDerivedData()` | `src/documents/actor/actor.svelte.ts:561` | No override on the character data model (`src/dataModels/actor/CharacterDataModel.ts:228-253`); Foundry core default. | — |
| 10 | `prepareDerivedData()` → `super.prepareDerivedData()` | `src/documents/actor/actor.svelte.ts:712-713` | Foundry core default first. | — |
| 11 | `prepareCreatureDerivedData` | `src/documents/actor/actor.svelte.ts:865-961` | Sub-steps in exact order: | |
| 11a | | `src/documents/actor/actor.svelte.ts:869-877` | Ability `value` += BonusesManager "base" ability bonus formula, evaluated with an **empty** roll-data object (no second argument to `getDeterministicBonus`). | final `abilities.*.value` |
| 11b | | `src/documents/actor/actor.svelte.ts:880-886` | `check.mod = floor((value - 10) / 2)`; `save.mod = check.mod + (save.proficient ? prof : 0)`. | `abilities.*.check.mod`, `abilities.*.save.mod` |
| 11c | | `src/documents/actor/actor.svelte.ts:894-915` | `check.deterministicBonus`, `save.deterministicBonus` = mod + check/save bonus formula, evaluated with `getRollData()`. A second loop on purpose, so a bonus can reference another ability's mod (comment `src/documents/actor/actor.svelte.ts:888-893`). This is the first `getRollData()` call of the derived stage. | `abilities.*.{check,save}.deterministicBonus`, `abilities.*.mod` (side effect, see note below) |
| 11d | | `src/documents/actor/actor.svelte.ts:917-932` | `attributes.maneuverDC = 8 + prof + bonuses.maneuverDC + max(str.check.mod, dex.check.mod)`; `null` on error. | `attributes.maneuverDC` |
| 11e | | `src/documents/actor/actor.svelte.ts:934-949` | `attributes.spellDC = 8 + prof + (bonuses.spellDC or 0) + abilities[attributes.spellcasting or 'int'].check.mod`; `null` on error. | `attributes.spellDC` |
| 11f | `prepareHitPointBonuses` | `src/documents/actor/actor.svelte.ts:951`, `src/documents/actor/actor.svelte.ts:1164-1173` | `hp.max = (hp.max or 0) + hit-point bonus`. For characters this result is overwritten at 12f. | (temporary `hp.max`) |
| 11g | `prepareSkills` | `src/documents/actor/actor.svelte.ts:952`, `src/documents/actor/actor.svelte.ts:1176-1248` | `skill.mod` from proficiency (expertise 2 → 2 × prof, proficient → prof, else `flags.a5e.jackOfAllTrades` → floor(prof / 2), else 0); resolves `@attributes.spellcasting` and empty `skill.ability`; adds expertise dice from `expertiseDice` grants (clamped 0-5); `deterministicBonus`; `passive`. Uses `this.grants` from step 8. | `skills.*.{mod, ability, expertiseDice, deterministicBonus, passive}` |
| 11h | `prepareMovement` | `src/documents/actor/actor.svelte.ts:953`, `src/documents/actor/actor.svelte.ts:1269-1299` | Adds movement bonuses; bonuses whose formula mentions another movement key are applied in a second, deferred pass. | `attributes.movement.*.distance` (before final-phase effects) |
| 11i | `prepareSenses` | `src/documents/actor/actor.svelte.ts:954`, `src/documents/actor/actor.svelte.ts:1303-1338` | Same pattern for senses; a bonus formula of exactly `unlimited` sets distance 0, unit `unlimited`. | `attributes.senses.*` (before final-phase effects) |
| 11j | Armor changes | `src/documents/actor/actor.svelte.ts:956`, `src/documents/actor/actor.svelte.ts:1105-1161` | Replaces the step-5 stub with `{ override, bonuses: { components, value } }` built from items' `system.ac.formula` (prepared at item step I4). | `attributes.ac.changes` |
| 12 | `prepareCharDerivedData` | `src/documents/actor/actor.svelte.ts:963-990` | Sub-steps in exact order: | |
| 12a | | `src/documents/actor/actor.svelte.ts:964` | `this.HitDiceManager = new HitDiceManager(this, classAutomationFlags.hitDice)`. With automation it totals class items' `hitDice` getters (`src/managers/HitDiceManager.ts:19-28`). | `actor.HitDiceManager` |
| 12b | | `src/documents/actor/actor.svelte.ts:968-971` | `attributes.attunement.current` = count of items with `requiresAttunement && attuned`. | `attributes.attunement.current` |
| 12c | | `src/documents/actor/actor.svelte.ts:974-977` | `attributes.hitDice` = stored values merged with `HitDiceManager.bySize`. | `attributes.hitDice` |
| 12d | `prepareMaxExertion` | `src/documents/actor/actor.svelte.ts:979`, `src/documents/actor/actor.svelte.ts:1345-1368` | Without automation, returns the stored max. With it: `exertion` pool grants pick `prof × 2`, `prof`, or the stored max; plus exertion bonuses. | `attributes.exertion.max` |
| 12e | | `src/documents/actor/actor.svelte.ts:980-984` | `attributes.favorPoints.max = system.abilities.cha.mod` (relies on the step 11c side effect). | `attributes.favorPoints.max` |
| 12f | `prepareHitPoints` | `src/documents/actor/actor.svelte.ts:986`, `src/documents/actor/actor.svelte.ts:1371-1386` | Automation off: `hp.max = baseMax + bonus`. On: `Σ class.maxHP + con.check.mod × levels.character + hp.bonus`. Then `prepareHitPointBonuses` again. | `attributes.hp.max` (before final-phase effects) |
| 12g | `prepareSpellResources` | `src/documents/actor/actor.svelte.ts:987`, `src/documents/actor/actor.svelte.ts:1389-1540` | Slot, point, invention and artifact-charge maxima from class `casting` data (item step I3); single-class, multiclass and additional-slot paths. Sets `spellResources.maxSpellLevel`. | `spellResources.*.max`, `spellResources.maxSpellLevel` |
| 12h | `prepareResources` | `src/documents/actor/actor.svelte.ts:988`, `src/documents/actor/actor.svelte.ts:1543-1618` | For each `resource` grant (sorted class, archetype, feature) builds a resource model instance from the grant's level table merged over the stored entry, and sets `grantedBy`. | `system.resources.<slug>` |
| 12i | `prepareRollOverrides` | `src/documents/actor/actor.svelte.ts:989`, `src/documents/actor/actor.svelte.ts:1621-1831` | Counts `rollOverride` and `expertiseDice` grants into ability checks and saves, skills, attack rolls, concentration and death saves, then resolves each `rollMode`. Returns early when neither grant type exists (`src/documents/actor/actor.svelte.ts:1641`). | `*.rollMode`, `*.rollModeCounts`, `*.expertiseDice`, `*.expertiseDieSources` |
| 13 | `SpellBookManager` | `src/documents/actor/actor.svelte.ts:565-570` | Creatures only. Builds one `SpellBook` data model per `system.spellBooks` entry **and writes it back over** `system.spellBooks[id]` (`src/managers/SpellBookManager.ts:15-29`). Then `spellBook.prepareBaseData()` collects that book's spells and computes `stats = { ability, dc, mod }` (`src/dataModels/actor/SpellBook.ts:91-138`). | `actor.spellBooks`, `system.spellBooks.<id>.{slug, spells, stats}` |
| 14 | `applyActiveEffects('final')` | `src/documents/actor/actor.svelte.ts:573`, `src/documents/actor/actor.svelte.ts:1846-1915` | Applies every change whose phase resolves to `'final'` (next subsection). | Final-phase effect results; more `actor.overrides` |
| 15 | `prepareArmorClass` | `src/documents/actor/actor.svelte.ts:574`, `src/documents/actor/actor.svelte.ts:1005-1085` | `baseFormula` evaluated (fallback `10 + @dex.mod`); honours effect overrides of `ac.value` and `ac.baseFormula` found in `this.overrides`; `ac.value = (changes.override.value ?? base) + changes.bonuses.value`, parsed as an integer, fallback 10. Runs after the final phase so it can see those overrides. | `attributes.ac.value`, final `attributes.ac.changes` |
| 16 | Special statuses to tokens | `src/documents/actor/actor.svelte.ts:577-588` | For each special status whose active state changed, calls the token's `_onApplyStatusEffect`. | — |

### Active Effect phases

Concept: an **Active Effect** is a stored list of "change this data path by this amount" instructions, applied in memory during preparation, like a temporary field update that is never saved.

- The two phase names are `initial` and `final`. The config maps the older names `applyAEs` → `initial` and `afterDerived` → `final` (`src/config/registerActiveEffectConfig.ts:24-29`).
- Each change stores its own `phase`, default `'initial'` (`src/dataModels/effect/base.ts:26-30`). But when the change key is in the registered option list, **the registered phase wins** (`src/documents/actor/actor.svelte.ts:1867-1871`). Keys that are schema fields default to `applyAEs` (initial) (`src/documents/activeEffect/utils/constructEffectOptions.ts:38-47`). Keys listed as derived options default to `afterDerived` (final) (`src/documents/activeEffect/utils/constructEffectOptions.ts:49-61`): among them `attributes.ac.value`, `ac.baseFormula`, `ac.changes.bonuses.value`, `hp.max`, `maneuverDC`, `spellDC`, every movement and sense `distance`/`unit`, and the death-save and crit-threshold flags (`src/documents/activeEffect/utils/modifyDerivedOptions.ts:4-50`). Derived options override base options of the same key (`src/documents/activeEffect/utils/constructEffectOptions.ts:78-81`), so an effect on walking speed lands in the final phase even though `movement.walk.distance` is a stored field.
- Effects considered: all actor effects plus item effects with `transfer` or `effectType === 'passive'` (`src/documents/actor/actor.svelte.ts:503-511`), and only if `effect.active` (`src/documents/actor/actor.svelte.ts:1862`).
- In the `initial` phase only, effect statuses are added to `actor.statuses` (`src/documents/actor/actor.svelte.ts:1888-1892`).
- Changes are expanded (`generateExpandedChanges`, `src/documents/actor/actor.svelte.ts:1895`), sorted by `priority` (`src/documents/actor/actor.svelte.ts:1896`), and applied with `ActiveEffect.applyChange` using `this.getRollData()` as replacement data (`src/documents/actor/actor.svelte.ts:1900-1912`), then merged into `this.overrides` (`src/documents/actor/actor.svelte.ts:1914`). `@token.` keys are stored separately in `this.tokenActiveEffectChanges[phase]` (`src/documents/actor/actor.svelte.ts:1880-1882`, `src/documents/actor/actor.svelte.ts:1897`).
- `_completedActiveEffectPhases`, `tokenActiveEffectChanges`, `overrides`, `statuses` and `ActiveEffect.applyChange` are Foundry core members, not defined in this source.
- Consequence for formulas in **initial-phase** effect values: the roll data at `src/documents/actor/actor.svelte.ts:1901` is built before step 11, so `@dex.mod`, `@skills.*.mod`, `@maneuverDC` and other derived values are not computed yet (whether they read as 0 or as a leftover value depends on Foundry core re-initialization; not determinable from source). Only `prof`, `levels` and stored fields are ready.

Details of change types and keys: [09](09-active-effects.md).

### Side effect: `getRollData()` rewrites `system.abilities`

`getCreatureRollData` does `const data = { ...super.getRollData() }` (`src/documents/actor/actor.svelte.ts:2089`) and then, for each ability, `acc.abilities ??= {}; acc.abilities[key] = { ...ability, mod: ability.check.mod }` (`src/documents/actor/actor.svelte.ts:2113-2119`). The spread copy is shallow. If Foundry core's `Actor#getRollData()` returns `this.system` itself (Foundry core behaviour, not in this source), then `data.abilities` is the live `system.abilities` object, `??=` leaves it in place, and each call **replaces** `system.abilities.<key>` with a fresh object whose `mod` equals the current `check.mod`. The `check` and `save` sub-objects are shared references, so later writes to `check.mod` still land.

Evidence: no A5E code assigns `abilities.<key>.mod` for characters (the only writer is the vehicle path, `src/documents/actor/actor.svelte.ts:738`), yet in all five samples `derived.system.abilities.<key>.mod` equals `check.mod` for every ability. And `favorPoints.max` (step 12e, read from `abilities.cha.mod`) equals the Charisma modifier in every sample, including a negative one (the Druid 9 sample, -3). So `system.abilities.<key>.mod` holds "`check.mod` at the most recent `getRollData()` call". It is correct after step 11c but stale during step 7. The getRollData details belong to [08](08-getrolldata.md).

### Values that are NOT final when you might expect

- **Spell book DC versus `attributes.spellDC`.** `spellBook.stats.dc` (step 13) is computed before the final effect phase (step 14), so a final-phase effect on `system.attributes.spellDC` changes `attributes.spellDC` but not `stats.dc`. Spell items roll with the book's DC when the spell has a book (`src/documents/actor/actor.svelte.ts:2143-2150`).
- **Movement, senses and `hp.max`** are computed at 11h, 11i and 12f, then can still be changed by final-phase effects at step 14.
- **`ac.value`** exists only after step 15. Any formula evaluated earlier that reads `@attributes.ac.value` sees the stored (stale) value; every sample stores 0.
- **`details.level`** is not the character level when class automation is on. Use `actor.levels.character` (step 6a). `getRollData` puts `levels.character` into `@level` (`src/documents/actor/actor.svelte.ts:2196`).

## 4. Item lifecycle and how it interleaves

Items embedded in an actor are prepared inside the actor's step 7 (Foundry core calls each embedded document's preparation from `super.prepareEmbeddedDocuments()`; not in this source). Consequence: **all item preparation finishes before any actor derived step**, and item code cannot read actor derived values during its own prep, except through getters evaluated later.

| # | Item step | Where (`src/documents/item/item.svelte.ts`) | What |
|---|---|---|---|
| I0 | `_initialize` | `src/documents/item/item.svelte.ts:348-356` | Nulls `actions`, `containerItems`, `grants`; `tags = new Set()`. |
| I1 | `prepareBaseData` | `src/documents/item/item.svelte.ts:363-376` | `actions = new ActionsManager(this)` (each action data model runs its own `prepareBaseData` at construction, `src/dataModels/item/actions/ActionDataModel.ts:214-216`, `src/dataModels/item/actions/ActionDataModel.ts:298-321`). Features get `grants = new ItemGrantsManager(this)`. `populateTags()`. |
| I2 | Object base | `src/documents/item/item.svelte.ts:571-575` | Containers get `containerItems = new ContainerManager(this)`. |
| I3 | Origin base (archetype, background, class, culture, destiny, heritage: `isOriginItem`, `src/documents/item/item.svelte.ts:132-140`) | `src/documents/item/item.svelte.ts:582-604` | `grants = new ItemGrantsManager(this)`; class and archetype get `casting = prepareCasterData()` (`src/documents/item/item.svelte.ts:607-657`), which uses the stored `classLevels` and `CONFIG.A5E.casterProgression`. |
| I4 | `prepareDerivedData` | `src/documents/item/item.svelte.ts:677-686` | `actions.prepareDerivedData()`; for objects and features, `prepareArmorData()` (`src/documents/item/item.svelte.ts:689-713`) writes `system.ac.formula` from `ac.baseFormula`, capping `@dex.mod` with `min(@dex.mod, maxDex)` and halving AC for broken objects. The formula string is evaluated later by the actor (step 11j). |

Item data models themselves define no `prepareBaseData`/`prepareDerivedData` (a repo-wide search finds them only in action sub-models and the actor models).

How actor steps read item results:

- Step 6a reads stored `class.system.classLevels` before items are prepared, so levels never depend on item prep.
- Step 8 reads `item.system.grants` (grant data models) after items are prepared.
- Step 11j evaluates item `system.ac.formula` (from I4) with actor roll data.
- Step 12a reads class `hitDice` getters (`src/documents/item/item.svelte.ts:247-261`: `total = classLevels`, `current = total - system.hp.hitDiceUsed`, `size = system.hp.hitDiceSize`).
- Step 12f reads class `maxHP` getters (`src/documents/item/item.svelte.ts:274-277`), which call `prepareMaxHitPoints` (`src/documents/item/item.svelte.ts:660-670`) **at that moment**: they sum `system.hp.levels` entries up to `actor.levels.character` (from step 6a).
- Step 12g reads class `casting` (from I3).
- `getCharRollData` exposes each class's `getRollData().actorTransfer` (`level`, `hitDiceSize`, `hitDiceUsed`) as `@classes.<slug>.*` (`src/documents/actor/actor.svelte.ts:2191-2206`, `src/documents/item/item.svelte.ts:1583-1591`).

Order hazard (observation): a class with no caster type of its own copies `this.archetype?.casting` (`src/documents/item/item.svelte.ts:609-611`). That property is only set when the archetype item has run I3. Embedded items are prepared in collection order (Foundry core), and `_initialize` does not clear `casting`, so on the very first preparation a class prepared before its archetype could see no archetype casting. Whether this happens in practice is not determinable from source.

## 5. Other actor types

| Type | Data model hooks | Document path differences |
|---|---|---|
| `npc` | `prepareBaseData` sets `attributes.prof = max(2, floor((details.cr + 7) / 4))` (`src/dataModels/actor/NPCDataModel.ts:177-181`). | Shares creature base and derived steps (5, 11) and spell books (13). No grants manager (step 8 is characters only), so expertise-dice grants, roll overrides and resources are skipped. `prepareNPCDerivedData`: `HitDiceManager` without automation, `hp.max = baseMax + bonus`, then HP bonuses (`src/documents/actor/actor.svelte.ts:992-999`). `getRollData` has no `@classes`. |
| `follower` | `prepareDerivedData` computes `followerType` and `experienceType` from follower feature items (`src/dataModels/actor/FollowerDataModel.ts:34-51`). | Base: only a `BonusesManager` (`src/documents/actor/actor.svelte.ts:622-624`). No creature derived steps; no spell books. |
| `vehicle` | `prepareBaseData` sets `attributes.prof = 0` (`src/dataModels/actor/VehicleDataModel.ts:129-133`). | `BonusesManager` (`src/documents/actor/actor.svelte.ts:617-619`). `prepareVehicleDerivedData` (`src/documents/actor/actor.svelte.ts:720-757`): Dexterity from the driver (plus Strength and Constitution in space, Wisdom 10), ability mods, `hp.max = baseMax + bonus`, AC from `baseFormula` plus the driver's Dexterity in space. `getVehicleRollData` (`src/documents/actor/actor.svelte.ts:2221-2233`). |
| `party` | Schema has `persisted: false` travel movement and level (`src/dataModels/actor/PartyDataModel.ts:6-32`); `level` getter = rounded average of member character levels (`src/dataModels/actor/PartyDataModel.ts:58-63`). | `preparePartyBaseData` resolves `system.details.members` UUIDs to actors, sorted by name (`src/documents/actor/actor.svelte.ts:664-669`). No derived steps. |

Steps 13 and 15 run only for creatures (`isCreature()` = character or npc, `src/documents/actor/actor.svelte.ts:223-225`). Step 14 (`applyActiveEffects('final')`) runs for every type.

## Checked against samples

Five level-9 single-class characters, A5E 1.5.3, Foundry core 14.371, all at `migrationData.version` 0.027.

| Check | Samples | Result |
|---|---|---|
| `derived.levels` vs stored `details.level` | all 5 | Stored `details.level` is 1 in every sample; `levels.character` is 9, `levels.classes` has one slug with 9. Confirms step 6a takes levels from class items. |
| `attributes.prof` = max(2, floor((9 + 7) / 4)) = 4 | all 5 | 4 in all. |
| `abilities.*.check.mod` = floor((derived value - 10) / 2); `save.mod` adds prof when proficient | all 5 × 6 abilities | All 30 match. Derived ability values exceed stored ones exactly by the samples' "base" ability bonuses (for example +3 Dexterity and +2 Wisdom in the Druid 9 sample), consistent with step 11a. |
| `abilities.*.mod` equals `check.mod` | all 5 × 6 | All 30 match, though no A5E code writes it for characters (getRollData side effect above). |
| `favorPoints.max` = Charisma mod | all 5 | Matches, including -3 (Druid 9). Stored value is 0 in all. |
| `hp.max` = Σ class `maxHP` + con mod × 9 + `hp.bonus` | all 5 | All match (for example Herald 9: 58 + 2 × 9 + 0 = 76). No sample has hit-point bonuses. |
| `attributes.hitDice` from classes | all 5 | Stored all zeros; derived shows the class die size with total 9 (Herald 9: 8 current of 9). Matches `derived.hitDice` (= `HitDiceManager.bySize`). |
| `attributes.ac.value` | all 5 | Stored 0 in all; derived 12-20. Confirms AC is recomputed at step 15 and the stored field is never maintained. |
| Spell book DC vs `attributes.spellDC` | all 5 | Equal in every sample (no final-phase spell DC effects present). |
| Prepared class items | all 5 | One class each; `maxHP`, `hitDice` and `casting` present on the class entry in `derived.items`. |

## Open questions / not determinable from source

- Exactly where Foundry core v14 calls `applyActiveEffects('initial')` (inferred: inside `super.prepareEmbeddedDocuments()`), and what `_clearData()` does. Both are Foundry core.
- Whether Foundry core's `Actor#getRollData()` returns `this.system` by reference. The samples behave as if it does (ability `mod` populated); the source alone cannot settle it.
- Whether the persisted-false derived values are reset to `initial` before every `prepareData()` or only on full re-initialization (Foundry core `_initialize`/`reset` semantics).
- Embedded item preparation order (collection order) and therefore whether the class/archetype `casting` order hazard in section 4 occurs.
- `ActorA5E.effectPhases` (`beforeDerived`, `afterDerived`, `src/documents/actor/actor.svelte.ts:143`, `src/documents/actor/actor.svelte.ts:208`) is initialised but never read or written elsewhere in this source; it looks vestigial.
