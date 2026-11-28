# 14 — Compendium packs

Scope: the 31 system compendium packs, covering how their JSON sources in `packs/` are laid out and built, how `Compendium.a5e.*` UUIDs map back to source files, content gating, and how the samples' compendium references resolve. Read at A5E tag `1.5.3` (commit `140fbef`).

All paths are relative to the A5E repo root. Related notes: the item and actor schemas inside these documents are in [02](02-character-actor-schema.md) and [03](03-item-schemas.md), `@UUID[...]` links inside descriptions in [11](11-rich-text-enrichers.md), the `products` label map for `system.source` in [10](10-config-tables.md), and pack migrations in [12](12-migrations-and-prior-survey.md).


---

## 1. Vocabulary

**Concept: a compendium is a read-only document library.** A Foundry "compendium pack" is a named collection of documents (Actors, Items, JournalEntries, RollTables) that ships with a system or module. Worlds import from it. Salesforce comparison: a managed package's reference records, which an org can install and copy but which keep their own record IDs.

| Term | Meaning here | Example |
|---|---|---|
| package id | the system id from `public/system.json` `"id"` | `a5e` |
| pack name | `name` in the `packs` array | `a5e-classes` |
| collection id | `<package id>.<pack name>`. How Foundry forms it is Foundry core behavior, not in this source. The form appears in source at `src/config.ts:609` (`'a5e.a5e-adventuring-gear'`) | `a5e.a5e-classes` |
| source folder | the folder under `packs/` holding one JSON file per document. Named after the basename of the pack's `path` | `packs/classes/` |
| document id | the 16-character `_id` in each JSON file | `jaxdq1hah0d634sr` |
| UUID | `Compendium.<package>.<pack>.<DocumentType>.<id>` | `Compendium.a5e.a5e-classes.Item.jaxdq1hah0d634sr` (the herald class, `packs/classes/herald.json` `_id`) |

How a UUID string is parsed and resolved at runtime (`fromUuid`) is Foundry core behavior, not in this source. In this source, the system builds pack-entry UUIDs with `pack.getUuid(indexed._id)` (`src/utils/db/indexCompendiaFields.ts:92`), and hard-codes full UUIDs in config, for example `skillCriticalTables` (`src/config.ts:1435-1456`) and `src/config/registerExtraContentConfig.ts:7-45`.

---

## 2. The pack manifest (`public/system.json`)

`public/system.json:26-244` lists 31 packs. Every entry has only `name`, `label`, `path`, `type` and `system: "a5e"`. No entry sets `banner`, `flags`, `ownership` or per-pack `folder` keys (checked with a script). `path` always ends in `.db`, but the build writes LevelDB **directories** without that extension (section 3). That Foundry maps one to the other is Foundry core behavior, not in this source.

`packFolders` (`public/system.json:245-289`) puts the packs in two sidebar folders:

- `"A5E"` (`public/system.json:247-276`), holding the 26 `a5e-*` packs.
- `"D&D5E"` (`public/system.json:279-287`), holding the 5 `dnd5e-*` packs.

Both folders use `"sorting": "m"`, which means manual sorting (that meaning is Foundry core behavior).

| Pack name (`Compendium.a5e.<name>`) | Label | Doc type | Source folder `packs/…` | JSON files | Subtypes inside (`type`) | Most common `system.source` | Line |
|---|---|---|---|---|---|---|---|
| `a5e-monsters` | A5E Monsters | Actor | `monsters/` | 997 | npc 997 | monstrousMenagerie 677 | `public/system.json:28` |
| `a5e-adventuring-gear` | A5E Items | Item | `adventuringGear/` | 2,276 | object 2,276 | trialsAndTreasures 1,111 | `public/system.json:35` |
| `a5e-maneuvers` | A5E Maneuvers | Item | `maneuvers/` (13 subfolders) | 482 | maneuver 482 | adventurersGuide 171 | `public/system.json:42` |
| `a5e-hacking-maneuvers` | A5E Hacking Maneuvers | Item | `hackingManeuvers/` | 23 | hacking 23 | voidrunnersCodex 23 | `public/system.json:49` |
| `a5e-spells` | A5E Spells | Item | `spells/` | 895 | spell 895 | adventurersGuide 527 | `public/system.json:56` |
| `a5e-archetypes` | A5E Archetypes | Item | `archetypes/` (by class) | 343 | archetype 343 | moarComplete 55 | `public/system.json:63` |
| `a5e-classes` | A5E Classes | Item | `classes/` (+ `companions/`) | 45 | class 45 | martialArtistry 14 | `public/system.json:70` |
| `a5e-backgrounds` | A5E Backgrounds | Item | `backgrounds/` | 76 | background 76 | adventurersGuide 21 | `public/system.json:77` |
| `a5e-cultures` | A5E Cultures | Item | `cultures/` | 102 | culture 102 | adventurersGuide 35 | `public/system.json:84` |
| `a5e-destinies` | A5E Destinies | Item | `destinies/` | 25 | destiny 25 | adventurersGuide 10 | `public/system.json:91` |
| `a5e-heritages` | A5E Heritages | Item | `heritages/` | 67 | heritage 67 | moarComplete 19 | `public/system.json:98` |
| `a5e-background-features` | A5E Background Features | Item | `backgroundFeatures/` | 79 | feature 79 | adventurersGuide 21 | `public/system.json:105` |
| `a5e-class-features` | A5E Class Features | Item | `classFeatures/<class>/{baseFeatures,archetypes/<archetype>,knacks}/` (428 folders) | 4,617 | feature 4,614, archetype 2, maneuver 1 | adventurersGuide 1,019 | `public/system.json:112` |
| `a5e-culture-features` | A5E Culture Features | Item | `cultureFeatures/` | 418 | feature 416, culture 2 | adventurersGuide 137 | `public/system.json:119` |
| `a5e-destiny-features` | A5E Destiny Features | Item | `destinyFeatures/` | 75 | feature 75 | adventurersGuide 33 | `public/system.json:126` |
| `a5e-driver-features` | A5E Driver Features | Item | `driverFeatures/` | 5 | feature 5 | adventurersGuide 5 | `public/system.json:133` |
| `a5e-heritage-features` | A5E Heritage Features | Item | `heritageFeatures/` | 567 | feature 567 | moarComplete 103 | `public/system.json:140` |
| `a5e-feats` | A5E Feats | Item | `feats/` | 667 | feature 667 | multiclassersManualVol2 112 | `public/system.json:147` |
| `a5e-follower-features` | A5E Follower Features | Item | `followerFeatures/` | 57 | feature 57 | adventurersGuide 39 | `public/system.json:154` |
| `a5e-paragon-gifts` | A5E Paragon Gifts | Item | `paragonGifts/` | 177 | feature 177 | moarComplete 29 | `public/system.json:161` |
| `a5e-roll-tables` | A5E Roll Tables | RollTable | `roll-tables/` (10 folders) | 131 | (no `type`) | (no `system`) | `public/system.json:168` |
| `a5e-journals` | A5E Journals | JournalEntry | `journals/` | 3 | (no `type`) | (no `system`) | `public/system.json:175` |
| `a5e-interactions` | A5E Interactions | Item | `interactions/` (3 folders) | 62 | interaction 62 | adventurersGuide 33 | `public/system.json:182` |
| `a5e-monster-features` | A5E Monster Features | Item | `monsterFeatures/` | 44 | feature 44 | `''` (empty) 44 | `public/system.json:189` |
| `a5e-vehicles` | A5E Vehicles | Actor | `vehicles/` | 14 | vehicle 14 | adventurersGuide 14 | `public/system.json:196` |
| `a5e-miscellaneous-actors` | A5E Miscellaneous Actors | Actor | `miscActors/` | 6 | character 6 | martialArtistry 6 | `public/system.json:203` |
| `dnd5e-monsters` | D&D5E Monsters | Actor | `dnd5e-monsters/` | 324 | npc 324 | systemReferenceDocument 324 | `public/system.json:210` |
| `dnd5e-items` | D&D5E Items | Item | `dnd5e-items/` | 828 | object 823, feature 5 | systemReferenceDocument 828 | `public/system.json:217` |
| `dnd5e-class-features` | D&D5E Class Features | Item | `dnd5e-class-features/` | 235 | feature 235 | systemReferenceDocument 235 | `public/system.json:224` |
| `dnd5e-racial-features` | D&D5E Racial Features | Item | `dnd5e-racial-features/` | 18 | feature 18 | systemReferenceDocument 18 | `public/system.json:231` |
| `dnd5e-spells` | D&D5E Spells | Item | `dnd5e-spells/` | 325 | spell 325 | systemReferenceDocument 319, deepMagic1 6 | `public/system.json:238` |

How the table was made:

- **Counts** are JSON files found recursively under each folder (`glob packs/<folder>/**/*.json`), which is the same glob the build uses (`build/lib/Pack.mjs:104`).
- **Line** is the line of the pack's `"name"` in `public/system.json`.
- **`system.source`** values are product keys; resolve them with `CONFIG.A5E.products` ([10](10-config-tables.md) section 3.5).

Notes on specific packs:

- **The `dnd5e-*` packs** are 5e SRD content converted to A5E's data model, tagged `system.source: "systemReferenceDocument"`. That product is titled "Dungeons & Dragons 5th Edition System Reference Document" (`src/config/premiumContent/data.ts:877-887`). Licensing is in [15](15-licensing.md).
- **Journals** (`packs/journals/`) hold three entries, all made of `text` pages: `A5E Rules Reference` (`e2NzVLvs09JMy0TR`, 23 pages), `A5E Changelog` (`kc8M5BnvaBe7Z6v0`, 21 pages) and `A5E Foundry Reference` (`FdYZxlCzdqiEFCwy`, 2 pages). On `ready`, a GM who hasn't yet seen the current version is shown the latest changelog page (`src/hooks/ready.ts:10-41`). Rules text is in pages under `pages[].text.content` (HTML). Its links are covered in [11](11-rich-text-enrichers.md).
- **Default import packs**: `defaultActorImportCompendia` maps sheet tabs to `a5e.a5e-adventuring-gear`, `a5e.a5e-maneuvers` and `a5e.a5e-spells` (`src/config.ts:608-612`), read by `src/utils/openCompendium.ts`.

---

## 3. Source layout and build

**Concept: source-controlled JSON vs a compiled database.** Foundry v11+ loads packs from LevelDB folders, a binary key-value store that doesn't diff well in git. The system therefore keeps one pretty-printed JSON file per document in `packs/` and compiles them at build time. Salesforce comparison: SFDX source format (one file per component) vs the deployed metadata.

| Piece | What it does | Source |
|---|---|---|
| `packs/<folder>/**/*.json` | one document per file. Top-level keys are those of a Foundry document export: `_id`, `name`, `type`, `img`, `system`, `effects`, `flags`, `folder`, `_stats` (seen in `packs/classes/herald.json`). Actors embed `items[]`; journals embed `pages[]`; tables embed `results[]` | e.g. `packs/classes/herald.json` |
| File and folder names | the slugified document name (`packs/classes/herald.json`, `packs/classes/artificer-(revised).json`). Subfolders are only for organization; the build globs `**/*.json` and **flattens** everything into one pack | `build/lib/Pack.mjs:103-124` |
| `npm run build:compendia` | runs `build/buildCompendia.mjs` (`package.json:10`). `npm run build` runs it first (`package.json:8`) | `package.json:8-10` |
| `build/buildCompendia.mjs` | loads ids (`IdBuilder.loadIds()`), loads every folder in `packs/` except `packs/ids.json`, and saves each as a pack | `build/buildCompendia.mjs:14-37` |
| `build/lib/Pack.mjs` | matches the folder to the `public/system.json` entry whose `path` basename (before `.`) equals the folder name, and throws if none exists (`build/lib/Pack.mjs:13-18`). It cleans each document, keeping only `core`/`a5e` flags, setting `folder: null` except for RollTables, and deleting `ownership` and `system.schemaVersion` (`build/lib/Pack.mjs:44-78`). **It rewrites the source JSON** (`build/lib/Pack.mjs:35-42`), then writes LevelDB to `public/packs/<folder>/` (`build/lib/Pack.mjs:80-99`) | `build/lib/Pack.mjs` |
| `build/lib/LevelDB.mjs` | `classic-level` (`package.json:65`) database. Sublevel `actors`/`items`/`journal`/`tables` by document type (`build/lib/LevelDB.mjs:43-46`). Embedded documents go in their own sublevels, keyed `<parentId>.<childId>`, with the parent keeping only child ids (`build/lib/LevelDB.mjs:48-52`, `build/lib/LevelDB.mjs:96-106`). The document key is `_id` (`build/lib/LevelDB.mjs:85`) | `build/lib/LevelDB.mjs` |
| `build/lib/IdBuilder.mjs` | for any file **without** `_id`, reuses the id saved in `packs/ids.json` or generates a new 16-character alphanumeric id, writes it into the file (`build/lib/IdBuilder.mjs:56-92`), and re-saves `packs/ids.json` sorted (`build/lib/IdBuilder.mjs:101-120`) | `build/lib/IdBuilder.mjs` |
| `compendia.mjs` (repo root) | **legacy** tooling (`saveIds`, `fixIds`, `compilePacks`) that wrote NeDB-style `public/packs/<folder>.db` files with one JSON document per line (`compendia.mjs:235-301`). No `package.json` script calls it at this tag (`package.json:7-18`) | `compendia.mjs` |
| `public/packs/` | the build output. It is **empty** in the source checkout at this tag (no built packs are committed) | `public/packs/` |

### `packs/ids.json`

`packs/ids.json` is a nested lookup: pack folder → (subfolders) → file basename → `_id`. Examples:

- `ids.json["classes"]["adept"] = "wm7zgz8ck5c3e7c0"`
- `ids.json["interactions"]["basicActions"]["dash"]`

It has 31 top-level keys, one per folder.

Its purpose is to keep ids **stable** when a document file is recreated without an `_id`. The id is then restored from the file's path instead of being regenerated, so existing `Compendium.a5e…` UUIDs in users' worlds keep resolving (`build/lib/IdBuilder.mjs:64-79`; `compendia.mjs:143-228` is the legacy equivalent).

It is not authoritative: a `TODO: Delete non existent keys` (`build/lib/IdBuilder.mjs:103`) means stale entries can stay. For example, `packs/ids.json` lists 130 roll tables against 131 files, and its classFeatures count (4,460) differs from the 4,617 files. **The `_id` inside each JSON file is the truth.**

---

## 4. Mapping a UUID back to a source file

Procedure for `Compendium.a5e.<packName>.<DocType>.<id>`:

1. **Split** on `.`. Part 2 is the package (`a5e`; anything else, e.g. `world`, is not in this repo). Part 3 is the pack name. The **last** part is the `_id`. Some older references omit the document type (`Compendium.a5e.<pack>.<id>`, 4 parts; two such appear in the Herald 9 sample), so always take the last segment.
2. **Pack → folder.** Find the `public/system.json` `packs[]` entry with that `name`. The folder is `basename(path)` without `.db`, e.g. `a5e-class-features` → `packs/classFeatures.db` → `packs/classFeatures/`. Use the table in section 2.
3. **Find the file** by `_id`, not by file name (names are slugs and can collide across subfolders):
   ```sh
   grep -rl '"_id": "jaxdq1hah0d634sr"' packs/classes/
   ```
   Files are tab-indented JSON written with `JSON.stringify(…, null, '\t')` (`build/lib/Pack.mjs:38`), so `"_id": "<id>"` has exactly one space after the colon. The grep can also hit an embedded document (an item inside an actor, or a page). For a top-level match, check the `_id` at the file's top level with `jq -r ._id <file>`.
4. **Duplicates.** `packs/classFeatures/` has **7 pairs** of files that share an `_id`: the Experimental Chirurgeon archetype features under both `artificer/archetypes/experimentalChirurgeon/` and `artificerRevised/archetypes/experimentalChirurgeon/`. The LevelDB writer does a `put` per document keyed by `_id` (`build/lib/LevelDB.mjs:85`), so only one of each pair ends up in the built pack. Which one survives depends on glob order and is not determinable from source. No other pack has duplicate `_id`s (checked with a script).
5. A sample's item may have **diverged** from its pack source: it was copied at import and then migrated or edited. Treat the pack file as "the original", not as the current state.

Reverse direction (file → UUID): `Compendium.a5e.<name from system.json>.<type from system.json>.<_id from file>`. RollTable files have no `type` key; the document type comes from the manifest.

---

## 5. Premium and extra content: is anything gated?

**Concept: content flags vs access control.** Nothing in the source restricts *access* to pack content. "Premium" here means *paid third-party or EN Publishing products whose content ships inside the core packs*. Visibility is a world setting that filters the compendium index. Salesforce comparison: a list-view filter, not field-level security.

| Mechanism | Behavior | Source |
|---|---|---|
| `system.source` on each document | a product key (e.g. `adventurersGuide`, `voidrunnersCodex`, `systemReferenceDocument`) | pack JSON `system.source` |
| `CONFIG.A5E.products` | 96 product entries `{ title, url, category, abbreviation, publisher, productLine, moduleName, moduleDeprecated, … }`. 93 are `category: 'premium'`, 2 `content`, 1 `utility`. 91 are marked `moduleDeprecated: true` | `src/config/premiumContent/data.ts:56-1173` |
| "module is deprecated" | `DEPRECATED_MODULE_REASON`: "The content from this module is included in the core system packs, and the module is no longer necessary." Such modules get flagged as incompatible at `ready` | `src/config/premiumContent/data.ts:19-21`, `src/config/premiumContent/moduleIncompatibilities.ts:16-23`, `src/hooks/ready.ts:43-52` |
| `a5e.disabledCompendiaSources` | world setting, default `['voidrunnersCodex']`. Index entries whose `system.source` is in the list are **removed from the in-memory pack index** at `setup`. The documents are still in the pack | `src/settings/settings.ts:818-829`, `src/utils/db/indexCompendiaFields.ts:81-83`, `src/utils/db/indexCompendiaFields.ts:140-160`, `src/hooks/setup.ts:19` |
| VRC settings | `showVRCProficiencies` / `showVRCSpecialties` (default false) delete Voidrunner's Codex keys from config, not from packs | `src/config/registerExtraContentConfig.ts:48-167` ([10](10-config-tables.md) section 3.5) |
| `usePoSTables` | default true; points skill-critical tables at the "Paradigms of Skill" tables in `a5e-roll-tables` | `src/config/registerExtraContentConfig.ts:4-46` |
| Premium Content dialog | a settings button that lists the products | `src/hooks/renderSettings.ts:62-65` |
| `excludeFromFilters` | removes a product from the compendium source filter tree | `src/utils/prepareProductSourceTree.ts:71` |

`registerCompendiumBrowserConfig` returns `{}` and is not imported (`src/config/registerCompendiumBrowserConfig.ts:42`).

**Consequence for an external site.** A sample can legitimately reference Voidrunner's Codex or other "premium" documents. The site should resolve them like any other; the source does not hide them. Whether the site may *republish* that content is a licensing question ([15](15-licensing.md)).

---

## 6. Checked against samples

Data: the raw Foundry exports in `exports/2026-11-27-a5e-1.5.3/` (five level-9 single-class samples, A5E 1.5.3). Each embedded item's `_stats.compendiumSource` was resolved by the procedure in section 4 (match the last segment against the top-level `_id` of every file in the pack's folder). **No item has `flags.core.sourceId`** (0 of 868), so `_stats.compendiumSource` is the only provenance field. The actor documents themselves have `compendiumSource: null`.

| `compendiumSource` shape | Items | Meaning |
|---|---|---|
| `Compendium.a5e.<pack>.<Type>.<id>` | 661 | system pack (5 parts) |
| `Compendium.a5e.<pack>.<id>` | 2 | system pack, older 4-part form (Herald 9; both `a5e-adventuring-gear`) |
| `Compendium.world.<pack>…` | 19 | the world's own compendia: not in this repo |
| `Item.<id>` | 79 | copied from a world Item: not resolvable from source |
| `Actor.<id>.Item.<id>` | 40 | copied from another actor's item |
| `Scene.….Item.<id>` | 1 | copied from a token's actor |
| none (`null`) | 66 | created directly on the actor |

**Resolution of the 663 system-pack references at tag `1.5.3`: 661 / 663 (99.7%).**

| Pack | Resolved |
|---|---|
| `a5e-interactions` | 298 / 298 |
| `a5e-spells` | 120 / 120 |
| `a5e-adventuring-gear` | 103 / 103 |
| `a5e-class-features` | 100 / 100 |
| `a5e-heritage-features` | 9 / 9 |
| `a5e-classes` | 5 / 5 (all five class items; section 1 example) |
| `a5e-maneuvers` | 5 / 5 |
| `a5e-destinies` | 4 / 4 |
| `a5e-feats` | 4 / 4 |
| `a5e-archetypes` | 3 / 3 |
| `a5e-heritages` | 2 / 2 |
| `a5e-cultures` | 2 / 2 |
| `a5e-backgrounds` | 2 / 2 |
| `a5e-background-features` | 2 / 2 |
| `a5e-culture-features` | **1 / 3** |
| `dnd5e-items` | 1 / 1 |

Detail on the results:

- **Document types.** For every resolved 5-part reference, the `<Type>` segment matched the manifest `type`, and no id matched more than one file.
- **Per sample (system-pack references resolved).** Druid 9 196/196, Sorcerer 9 140/142, Herald 9 116/116, Ranger 9 113/113, Berserker 9 96/96.
- **The two misses** are both `a5e-culture-features` features in the Sorcerer 9 sample, with `system.source: adventurersGuide`. Neither the id nor the item's name exists anywhere in `packs/` at this tag, and the id appears in no other pack. Why (renamed, removed, or never published) is not determinable from source.

---

## 7. Open questions / not determinable from source

- How Foundry parses a UUID, maps a manifest `path` ending in `.db` to a LevelDB folder, and treats `packFolders.sorting` is Foundry core behavior, not in this source.
- Which of each duplicate-`_id` pair in `classFeatures` ends up in the released pack (section 4, step 4) is not determinable from source. Check a built release instead.
- Whether the released `a5e.zip` packs were built from exactly this tree is not determinable from source (`public/packs/` is empty here, and `public/system.json` `download` points at the `1.5.2` release, `public/system.json:343`; see the README note on the version mismatch).
- Why two culture-feature references in the Sorcerer 9 sample have no source file at this tag is not determinable from source (section 6).
- Pack-level migrations (`handlePackMigration`, `src/hooks/init.ts:50`, `src/hooks/init.ts:169`) may change documents after load. Covered in [12](12-migrations-and-prior-survey.md).
