# 15 — Licensing

Scope: what the A5E system repo says about the licenses of its code, game content, icons and art, and what that means for this project's public site. Read at A5E tag `1.5.3` (commit `140fbef`).

> This note reports what the files say. It is **not legal advice**. Where the files leave a question open, the note says "not settled by the files" instead of guessing.

Related notes: which pack holds what is in [14](14-compendium-packs.md), and the `system.source` → product label map in [10](10-config-tables.md) section 3.5.

---

## 1. License files at a glance

| File | What it is | Lines |
|---|---|---|
| `LICENSE-MIT.md` | MIT License, "Copyright © 2022 EN Publishing Ltd." | `LICENSE-MIT.md:1-8` (holder at `LICENSE-MIT.md:2`) |
| `LICENSE-OGL.md` | Open Game License 1.0a full text, sections 1–15 | `LICENSE-OGL.md:1-54` |
| `README.md`, "Licenses" section | says which license covers which part of the repo | `README.md:93-104` |
| `README.md` badges | "Software License: MIT", "Content License: CC BY 4.0", "Content License: OGL 1.0a", "Content License: ORC" | `README.md:3-6` |
| `public/assets/icons/LICENSE.md` | per-icon attribution for game-icons.net icons | `public/assets/icons/LICENSE.md:1-21` |

`public/system.json` has **no license field**: its top-level keys are `id`, `title`, `description`, `version`, `authors`, `scripts`, `esmodules`, `styles`, `packs`, `packFolders`, `languages`, `socket`, `grid`, `primaryTokenAttribute`, `secondaryTokenAttribute`, `documentTypes`, `compatibility`, `url`, `manifest` and `download` (checked with a script).

No other license, NOTICE or credits file exists in the repo (searched for `*licen*`, `NOTICE*`, `*credits*`). The ORC badge's alt text says "License: OGL 1.0a" while its label says ORC (`README.md:6`), which is a copy-paste slip.

---

## 2. Which license covers which part

**Concept: code license vs content license.** A game system repo mixes two kinds of material:

- **software**: the TypeScript, Svelte and build scripts;
- **game content**: rules text, monster stat blocks, spell descriptions and art.

They are licensed separately. Salesforce comparison: an AppExchange package's Apex code under one license, and the data or content it ships (sample records, images) under different terms.

| Part of the repo | License the files state | Source |
|---|---|---|
| The system software (code) | MIT | `README.md:104`, `LICENSE-MIT.md:1-8` |
| "This system" as a whole | "offered and may be used under the terms of the Open Game License v1.0a and the accompanying Level Up: Advanced 5th Edition Systems Reference Document" | `README.md:95-96` |
| `public/packs/dnd5e-*` (built from `packs/dnd5e-*/`, see [14](14-compendium-packs.md)) | sourced from D&D SRD 5.1, CC-BY-4.0 | `README.md:98` |
| Pack documents with `system.source: "strangerSights"` | "used with special permission from the author", **not** an open license | `README.md:98` |
| Pack documents with `system.source: "ridingParsnip"` | ORC | `README.md:98` |
| All remaining content in `public/packs/` | OGL 1.0a | `README.md:98` |
| `public/assets/icons/` (some icons) | game-icons.net, CC-BY-3.0, attributions in that folder's `public/assets/icons/LICENSE.md` | `README.md:100`, `public/assets/icons/LICENSE.md:1` |
| The remaining images in `public/assets/` | "provided for non-commercial use by EN Publishing Inc." | `README.md:102` |

Notes on the table:

- **Counts at this tag.** `strangerSights` appears on 64 files, all in `packs/monsters/`. `ridingParsnip` appears on 1 file, also in `packs/monsters/`. (Counted with `grep -rl '"source": "<key>"' packs`.)
- **`README.md:98` names `public/packs/`**, which is the *build output* and is empty in the source checkout. The JSON sources are in `packs/`. Reading the README's rule as applying to the `packs/` sources is the natural reading, but not settled by the files.
- **The copyright holder is named inconsistently**: "EN Publishing Ltd." (`LICENSE-MIT.md:2`) vs "EN Publishing Inc." (`README.md:102`). Which entity is meant is not settled by the files.
- **Third-party content.** `README.md:43` says the A5E packs include "a great deal of third-party Level Up material licensed under the OGL". The publishers behind those products are listed in `src/config/premiumContent/data.ts:23-45` ([10](10-config-tables.md) section 3.5).
- **Files not mentioned in the README split.** Neither `public/lang/en.json` (UI and label strings) nor `public/templates/` is named in the README's split. Whether `public/lang/en.json` counts as "system software" (MIT) or as content is not settled by the files.

---

## 3. The OGL 1.0a in this repo

**Concept: Open Game Content vs Product Identity.** The OGL splits a game product into two parts:

- **Open Game Content (OGC)**: game mechanics and anything the owner marks as open. Anyone may reuse it under the license.
- **Product Identity (PI)**: names, characters, story, art and trade dress, which the license *excludes*.

Salesforce comparison: OGC is like a public API contract you may build against; PI is like the vendor's brand and UI, which you may not copy.

The definitions are at `LICENSE-OGL.md:12` (OGC) and `LICENSE-OGL.md:14` (PI). The PI definition explicitly lists "names and descriptions of characters, spells, enchantments, personalities, teams, personas, likenesses and special abilities" and "artwork", *when clearly identified as Product Identity by the owner*.

Sections that create obligations for anyone who redistributes OGC (paraphrased; read the full text in the file):

| Section | Obligation | Line |
|---|---|---|
| 2 | affix the license notice to OGC you use | `LICENSE-OGL.md:22` |
| 6 | update the Section 15 COPYRIGHT NOTICE to include the exact copyright notice of all OGC you copy or distribute | `LICENSE-OGL.md:30` |
| 7 | do not use PI, "including as an indication as to compatibility", without a separate agreement | `LICENSE-OGL.md:32` |
| 8 | clearly indicate which portions of your work are OGC | `LICENSE-OGL.md:34` |
| 10 | include a copy of the license with every copy of OGC you distribute | `LICENSE-OGL.md:38` |
| 11 | do not market using a Contributor's name without written permission | `LICENSE-OGL.md:40` |
| 13 | the license terminates if a breach isn't cured within 30 days | `LICENSE-OGL.md:44` |

### 3.1 The Section 15 attribution the system includes

`LICENSE-OGL.md:48-54` lists exactly three notices:

1. `Open Game License v 1.0 Copyright 2000, Wizards of the Coast, Inc.` (`LICENSE-OGL.md:50`)
2. The System Reference Document notice, "Copyright 2000-2003, Wizards of the Coast, Inc.", with its author list (`LICENSE-OGL.md:52`). This is the d20 / 3.x-era SRD notice, not the 5e SRD 5.1.
3. `Foundry Virtual Tabletop © 2019, Foundry Gaming LLC` (`LICENSE-OGL.md:54`)

**Not present:**

- a Section 15 entry for the Level Up: Advanced 5th Edition SRD or any EN Publishing product;
- entries for any of the third-party OGL products whose content ships in the packs (see the publishers list in `src/config/premiumContent/data.ts:23-45`).

How the system itself meets Section 6 for those products is not settled by the files. The README instead points to the Level Up SRD's web page (`README.md:96`) and the LUSRD (`README.md:43`). Their text is not in the repo.

### 3.2 Product Identity designation

The repo contains **no Product Identity designation** and **no Open Game Content declaration**. The phrase "Product Identity" occurs only inside the license definitions. No pack document, journal or `public/lang/en.json` string carries an OGL notice either: searches across `README.md`, `public/` (excluding binary assets), `packs/journals/`, `packs/`, `lib/` and `src/` for "Open Game", "Product Identity", "Creative Commons", "copyright" and "Section 15" found nothing beyond `LICENSE-OGL.md`. (The case-insensitive matches for "OGL" in `packs/` were document ids and words such as "troglodyte".)

Which names count as PI is defined by each product owner's own designation, which is outside the repo. Not determinable from source.

---

## 4. Icons and art provenance

| Asset | Count at this tag | Provenance stated | Source |
|---|---|---|---|
| `public/assets/icons/*.svg`: charmed, concentration, confused, corruption, d20, dazzled, doomed, encumbered, enervated, fatigue, fixated, grappled, hungover, incapacitated, inebriated, petrified, rattled, slowed, strife | 19 | game-icons.net, CC BY 3.0. Creators are named per icon (Lorc, Skoll, Delapouite, Cathelineau), with a link to each original | `public/assets/icons/LICENSE.md:1-21` |
| `public/assets/icons/circle1.svg` … `circle10.svg` | 10 | **none stated**: not in the icons `public/assets/icons/LICENSE.md`. Whether `README.md:102` ("remaining images … EN Publishing") covers them is not settled by the files | `public/assets/icons/` |
| `public/assets/*.webp` (monster tokens and item images at the folder root) and the subfolders `announcements/`, `backgrounds/`, `github/`, `referenceJournal/` | 187 `.webp` at the root, plus the subfolders | "provided for non-commercial use by EN Publishing Inc.", with a download link to a Monstrous Menagerie token pack | `README.md:102` |
| `img` paths starting `icons/…` on pack documents (13,172 of the pack JSON files) | — | Foundry VTT's own core icon library. Its license is Foundry core behavior, not in this source | e.g. `packs/classes/herald.json` `img` |

One link in `public/assets/icons/LICENSE.md:11` is malformed Markdown (the `(` is missing before the URL); the attribution text itself is intact.

---

## 5. Trademarks and names

- **"Level Up: Advanced 5th Edition"** is the system's `title` (`public/system.json:3`) and appears in the README heading (`README.md:1`, `README.md:14`). Product titles in config include "Level Up: Adventurer's Guide" and "Level Up: Adventures in ZEITGEIST" (`src/config/premiumContent/data.ts:86`, `src/config/premiumContent/data.ts:97`).
- **EN Publishing** is named as the MIT copyright holder (`LICENSE-MIT.md:2`), as an image provider (`README.md:102`), and as a publisher key (`src/config/premiumContent/data.ts:28`).
- **No trademark notices.** The repo contains no ™ or ® marks and no notice saying which names are trademarks (searched across the areas listed in 3.2). "EN World" does not appear.
- Under OGL Section 7, PI may not be used "as an indication as to compatibility" (`LICENSE-OGL.md:32`), and under Section 11, Contributor names may not be used for marketing (`LICENSE-OGL.md:40`). Whether "Level Up" or "A5E" are PI is not settled by the files.

---

## 6. Practical consequences for this project's public site

The site is a public, read-only character-sheet viewer, and its repo is public. Each row says what the files permit and what remains open. **Not legal advice.**

| What the site might reuse | What the files say | Practical reading |
|---|---|---|
| **Code or numeric tables copied from A5E source** (e.g. `SPELL_SLOT_TABLE` for consumer 3) | MIT: use, copy, modify and publish are permitted on condition that "the above copyright notice and this permission notice shall be included in all copies or substantial portions" (`LICENSE-MIT.md:4-6`) | Keep the MIT notice (with "Copyright © 2022 EN Publishing Ltd.") alongside any copied code or tables, e.g. in a third-party notices file. The mechanics themselves are also within the OGL's OGC definition (`LICENSE-OGL.md:12`) |
| **Label strings from `public/lang/en.json`** ("Strength", "Perception", condition names…) | not named in the README's license split (section 2) | Not settled by the files. The cautious approach covers both readings: include the MIT notice (`public/lang/en.json` ships with the software) **and** treat game-term labels as OGC under the OGL obligations below |
| **Rules text from packs** (spell, feature, item descriptions under `system.description`) | OGL 1.0a for most. CC-BY-4.0 for `dnd5e-*`. ORC for `ridingParsnip`. **Special permission, not transferable, for `strangerSights`** (`README.md:98`) | If displayed: include the full OGL text (s.10), state which portions are OGC (s.8), and add a Section 15 with the copyright notices of each source product (s.6). The repo's own Section 15 lacks those notices (3.1), so they must come from the original products: not in the repo. Don't republish `strangerSights` text, since the permission was given to the system. For CC-BY-4.0 content, give the attribution that the SRD 5.1 itself specifies; that wording is in the SRD document linked from `README.md:98`, not in the repo |
| **Names of spells, features, monsters** | the OGL's PI definition can cover "names and descriptions of … spells … special abilities" when the owner designates them (`LICENSE-OGL.md:14`). No designation is in the repo (3.2) | Not settled by the files. Showing a character's own item and spell names is the core function of the site; check the Level Up SRD's PI statement (outside this repo) before relying on it |
| **Icons from `public/assets/icons/` (game-icons.net)** | CC BY 3.0, with creator and source link per icon (`public/assets/icons/LICENSE.md:1-21`) | Reusable with attribution: creator, link to the original, license name and link. CC BY 3.0's exact attribution rules are in the license itself, not in the repo |
| **`circle*.svg` icons** | provenance not stated (section 4) | Don't reuse without clarifying |
| **Token and item art in `public/assets/`** | "for non-commercial use" (`README.md:102`). No redistribution or hosting grant is stated | Not settled by the files whether a public, free site may host these. The cautious option is not to host them |
| **`img` paths in exports** | 753 of the 868 items in the samples use `icons/…` (Foundry core), 106 an http(s) URL, 9 other paths (section 7). Foundry's icon license is not in this source | Don't copy Foundry core icons into the site from the files alone. Use the site's own icons or attributed game-icons.net icons |
| **"Level Up", "A5E", "EN Publishing" names** | no trademark notice in the repo. OGL s.7 and s.11 restrict PI-as-compatibility claims and marketing with Contributor names | Describe the data factually ("exported from the A5E system for Foundry VTT"), use no logos, and imply no endorsement |
| **Player-written text in exports** (biographies, notes) | not covered by any license in the A5E repo | Governed by this project's own privacy rules (`CLAUDE.md`), not by A5E's licenses |

**Possible attribution bundle for the site** (a planning aid; not settled by the files):

1. The MIT notice for any copied A5E code or tables.
2. The OGL 1.0a full text, with a Section 15 holding the notices of every product whose text is displayed, plus an OGC identification statement.
3. The SRD 5.1 CC-BY-4.0 attribution if any `dnd5e-*` content is shown.
4. Per-icon CC BY 3.0 credits for any game-icons.net icons used.

---

## 7. Checked against samples

Data: the raw exports in `exports/2026-11-27-a5e-1.5.3/` (five level-9 single-class samples, A5E 1.5.3; 868 embedded items in total). Items were bucketed by the README's rules (`README.md:98`):

| Bucket | Items | How decided |
|---|---|---|
| OGL 1.0a (a product `system.source` other than the special cases) | 730 | `system.source` resolves in `products` ([10](10-config-tables.md) section 6) |
| `homebrew` source (world-made content, no system license applies) | 7 | `system.source: "homebrew"` |
| empty `system.source`: license not determinable from the item | 130 | `system.source: ""` |
| CC-BY-4.0 (`dnd5e-*` pack origin) | 1 | `_stats.compendiumSource` in `Compendium.a5e.dnd5e-items` |
| `strangerSights` (special permission) | 0 | — |
| `ridingParsnip` (ORC) | 0 | — |

The most common sources are `adventurersGuide` (509 items), `trialsAndTreasures` (104) and `roadWorthyPursuits` (57), all EN Publishing / OGL per the README.

Item `img` origins: 753 `icons/…` (Foundry core), 106 http(s) URLs, 9 other (world uploads).

---

## 8. Open questions / not settled by the files

- Whether `public/lang/en.json` and `public/templates/` count as MIT "software" or as OGL content is not settled by the files.
- Where the Section 15 notices for the Level Up SRD and the third-party OGL products are recorded is not settled by the files; they are not in `LICENSE-OGL.md` (3.1).
- Which names are Product Identity is not settled by the files: there is no designation in the repo (3.2).
- The provenance of `public/assets/icons/circle1.svg`–`circle10.svg` is not stated.
- Whether "non-commercial use" of EN Publishing images (`README.md:102`) includes hosting them on a free public site is not settled by the files.
- Whether the README's `public/packs/` wording is meant to cover the `packs/` sources is not settled by the files.
- Whether "EN Publishing Ltd." and "EN Publishing Inc." are the same entity is not settled by the files.
- The license that covers Foundry core icons (`icons/…`) is Foundry core behavior, not in this source.
- This note is not legal advice.
