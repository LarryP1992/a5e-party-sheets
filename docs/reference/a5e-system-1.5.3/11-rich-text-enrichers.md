# 11 — Rich-Text Enrichers

Scope: the text-enrichment syntaxes found in A5E description HTML (A5E's own `[[/…]]` enrichers plus the Foundry core syntaxes the content relies on), and how to render each one statically. Read at A5E tag `1.5.3` (commit `140fbef`).

**Concept: enrichment is render-time text substitution.** Stored descriptions are HTML strings with inline tokens such as `@UUID[…]{Fireball}` or `[[/r 2d6]]`. Before display, Foundry's `TextEditor.enrichHTML(html, options)` finds each token with a regular expression and replaces it with live HTML: a link, a roll button, a value. Systems add their own token types by pushing `{pattern, enricher}` pairs onto `CONFIG.TextEditor.enrichers`. Salesforce comparison: merge fields in an email template, resolved when the email is rendered, not when the template is saved. **The stored description never changes. Only the rendered copy does.**

Related notes: [08](08-getrolldata.md) (the `rollData` an enricher may need); [10](10-config-tables.md) (`CONFIG.A5E.abilities`, `skills`, `conditions`); [14](14-compendium-packs.md) (resolving a compendium UUID to a source file); [09](09-active-effects.md) §7 (conditions).

---

## 1. Registration

| What | Where |
|---|---|
| `new A5eEnricherManager().registerCustomEnrichers()` runs inside the system `init` hook | `src/hooks/init.ts:272-274` |
| Two `{pattern, enricher}` entries are pushed onto `CONFIG.TextEditor.enrichers` | `src/managers/A5eEnricherManager.ts:18-35` |
| A third (`/choose`) is commented out, along with its click handler | `src/managers/A5eEnricherManager.ts:30-34`, `src/managers/A5eEnricherManager.ts:41` |
| Three global `click` listeners on `document.body` (`onRoll`, `onEffect`, `onBrowser`) give the output its behaviour | `src/managers/A5eEnricherManager.ts:38-40` |

**Concept: event delegation.** The enricher emits inert `<span>`s that carry `data-*` attributes. One body-level click listener later finds the nearest `.a5e-enricher--roll` / `--effect` / `--browser` ancestor (`closest(...)`) and acts on its dataset. So the rendered HTML holds no script. For a static site this means **the output is plain markup; only the click behaviour is lost.**

How the system itself calls `enrichHTML`: with `{secrets: isOwner, relativeTo: item, rollData: actor.getRollData(item)}`. Examples: `src/documents/item/item.svelte.ts:819-843` (chat share) and `src/view/sheets/components/ItemList.svelte:79-90` (sheet item summaries). The `Editor.svelte` component passes `secrets: isOwner || isGM`, `rollData` (the owning actor's `getRollData()` for an embedded document, otherwise the document's own) and `relativeTo: document` (`src/view/components/Editor.svelte:114-132`).

---

## 2. A5E custom enrichers

### 2.1 Patterns

| # | Regex (verbatim) | Matches | Cite |
|---|---|---|---|
| 1 | `/\[\[\/(?<enricherType>check\|save\|condition\|ref)(?<argString> [^\]]+)?]]/gi` | `[[/check …]]`, `[[/save …]]`, `[[/condition …]]`, `[[/ref …]]` | `src/managers/A5eEnricherManager.ts:21` |
| 2 | `/\[\[\/(?<enricherType>browser)(?<argString> .+?)]]/gi` | `[[/browser …]]` (a lazy `.+?` so that JSON inside may contain `]`) | `src/managers/A5eEnricherManager.ts:27` |

Gotchas visible in the code:

- Pattern 1's `[^\]]+` stops at the first `]`, so arguments to check, save, condition and ref cannot contain `]`.
- Both regexes are case-insensitive (`i`), but dispatch compares `enricherType === 'check'` and so on **case-sensitively** (`src/managers/A5eEnricherManager.ts:69-72`). `[[/Check …]]` matches but returns `null`, which leaves the text unreplaced. Only `browser` is lower-cased first (`src/managers/A5eEnricherManager.ts:64`). All pack usages are lower-case.
- Arguments are parsed by `#parseArguments` with `/(\w+)=(["']?)([^"'\s]+(?:\s[^"'\s]+)*?)\2/gi`. Keys are lower-cased (`src/managers/A5eEnricherManager.ts:116-132`). Values stay strings: the doc comment says "parses into int if possible", but the code does not. A value with spaces must be quoted.
- `browser` uses its own parser, `/(\w+)=(?:"([^"]*)"|'([^']*)'|(\S+))/g`. Single quotes allow JSON inside a value (`src/managers/A5eEnricherManager.ts:140-149`).

### 2.2 Per-enricher reference

All outputs are `<span class="a5e-enricher a5e-enricher--<kind>">`. Every parsed argument with a truthy value is copied onto `data-*` (`#addToDataset`, `src/managers/A5eEnricherManager.ts:156-160`), including `enricherType`, which becomes `data-enricher-type`. Styling: `src/scss/main.css:1285-1325`.

| Syntax | Arguments | Validation (on failure: an invalid tag, §2.3) | Output inner HTML | Needs at render time | Click (Foundry only) | Cite |
|---|---|---|---|---|---|---|
| `[[/check skill=<key> [ability=<key>] [label="…"] [dc=<formula>] …]]` | `skill`, `ability`, `label`, `dc`, plus click options (below) | `skill` or `ability` required; each must be a key of `CONFIG.A5E.skills` / `CONFIG.A5E.abilities` | `<i class="icon fa-solid fa-dice-d20"></i>` + optional `<span class="a5e-enricher__dc">DC N</span>` + label. Default label: `"<Skill name> Check"`, or `"<Ability name> Check"` | `rollData` **only if `dc` is given**. `dc` is evaluated with `new Roll(args.dc, options.rollData).evaluate()`, and the DC is shown only to a GM or when `options.secrets` is set | `actor.rollSkillCheck(skill, opts)` or `rollAbilityCheck(ability, opts)` for each controlled token | `src/managers/A5eEnricherManager.ts:231-259`, `src/managers/A5eEnricherManager.ts:417-441`, `src/managers/A5eEnricherManager.ts:489-525` |
| `[[/save ability=<key> [dc=…] [label="…"]]]` or `[[/save type=death\|concentration …]]` | `ability` or `type`, `dc`, `label` | `type` must be `death` or `concentration`; `ability` must be a valid key | Same as check. Default label: `"<Ability name> Saving Throw"`, or `"Death Saving Throw"` / `"Concentration Saving Throw"` | As check | `rollSavingThrow(ability)`, `rollDeathSavingThrow()`, or `rollSavingThrow('con')` for concentration | `src/managers/A5eEnricherManager.ts:268-296`, `src/managers/A5eEnricherManager.ts:527-574` |
| `[[/condition id=<conditionId> [label="…"]]]` | `id`, `label` | `id` must be a key of `CONFIG.A5E.conditions` | `<img src="<status icon>"></i>` + label (the stray `</i>` is in the source). Default label: the condition name. `data-tooltip` is set to the status record's `description` | Nothing actor-specific. Needs `CONFIG.statusEffects` for the icon and description, so it depends on world settings (`customConditionIcons`, `replaceFatigueAndStrife`; see [09](09-active-effects.md) §7.1) | `actor.toggleStatusEffect(id)` on each controlled token | `src/managers/A5eEnricherManager.ts:209-222`, `src/managers/A5eEnricherManager.ts:390-407`, `src/managers/A5eEnricherManager.ts:581-613` |
| `[[/ref item.<path>]]` / `[[/ref actor.<path>]]` | The whole argument string is the key | none. Returns `null` (no replacement) on any failure | **A bare number or string, not an element.** It is the value at `<path>` (everything after the first `.`) on `options.relativeTo` (an Item, or its owning Actor) or on the Actor. Only number and string values are returned, and a falsy value such as `0` returns `null` | **`options.relativeTo`, which must be an Item or Actor, and a *prepared* document** (paths such as `system.attributes.maneuverDC` are derived values) | none | `src/managers/A5eEnricherManager.ts:347-377` |
| `[[/browser tab=<tab> label="…" [search="…"] [description=true] [selections='<JSON object>']]]` | `tab`, `label`, `search`, `description`, `selections` | `tab` must be in `COMPENDIUM_BROWSER_TABS`; `label` required; `selections` must parse to a JSON object | `<i class="icon fa-solid fa-book-open"></i>` + the HTML-escaped label; `data-tooltip="Open Compendium Browser"` | nothing | `CompendiumBrowser.openWithFilters(tab, filters)` | `src/managers/A5eEnricherManager.ts:304-345`, `src/managers/A5eEnricherManager.ts:619-644` |

`COMPENDIUM_BROWSER_TABS` = archetype, background, class, culture, destiny, feature, hacking, heritage, interaction, maneuver, npc, monsterFeature, object, spell, vehicle (`src/view/dialogs/initializers/CompendiumBrowser.svelte.ts:5-21`).

Click options that check and save read from the dataset (`src/managers/A5eEnricherManager.ts:480-495`, `src/managers/A5eEnricherManager.ts:528-531`): `dc` (number), `expertisedice`, `rollmode`, `situationalmods`, `skiprolldialog` (boolean), `visibilitymode`; for skill checks also `ability → abilityKey` and `minroll`; for saves `type → saveType`.

Labels: `CONFIG.A5E.abilities`, `skills` and `conditions` are localized in place at `i18nInit` (`src/config/registerPreLocalizationProperties.ts:8`, `src/config/registerPreLocalizationProperties.ts:25`, `src/config/registerPreLocalizationProperties.ts:55`), so default labels are display names. `conditionDescriptions` is **not** on that list, so the condition tooltip holds an i18n key such as `A5E.conditions.blinded.description`. Whether the tooltip renderer localizes it is Foundry core behavior, not in this source. English strings live in `public/lang/en.json` under top-level keys such as `"A5E.conditions"` → `blinded` → `name` / `description`. The words `"Check"` and `"Saving Throw"` are hard-coded English (`src/managers/A5eEnricherManager.ts:236`, `src/managers/A5eEnricherManager.ts:275`).

### 2.3 Invalid tag

`<span class="a5e-enricher a5e-enricher--invalid" data-tooltip="<reason>">Invalid Enricher</span>` (`src/managers/A5eEnricherManager.ts:443-453`).

### 2.4 Dead or commented enrichers

`/choose` (weighted random pick between UUIDs and text) has its pattern, click handler and `#enrichChoose` builder present but unregistered (`src/managers/A5eEnricherManager.ts:30-34`, `src/managers/A5eEnricherManager.ts:83-105`, `src/managers/A5eEnricherManager.ts:650-715`). It never renders. There are 0 occurrences in the packs.

---

## 3. Foundry core syntaxes the content relies on

The regexes and output for these are **Foundry core behavior, not in this source**. Below is only what pack usage shows and what the A5E call sites imply.

| Syntax (as used in packs) | Meaning | Needs |
|---|---|---|
| `@UUID[Compendium.<pkg>.<pack>.<DocType>.<id>]{Label}` | Content link to a document | Nothing for the label. Resolving the target needs the compendium index (see [14](14-compendium-packs.md)) |
| `@UUID[Compendium.<pkg>.<pack>.<id>]{Label}` | The same, in the older form without a document type | as above |
| `@UUID[…]` with no `{label}` | Content link; core falls back to the target document's name | **The target's name** (needs a lookup) |
| `@Compendium[<pkg>.<pack>.<id>]{Label}` | Legacy compendium link | as `@UUID` |
| `@Embed[<uuid> caption=false cite=true rollable=true]` | Embeds the target document's rendered content (here, roll tables) inline | **The target document's content** |
| `[[/r <formula> [#flavor]]]` | Deferred inline roll: a clickable button that rolls when clicked | Formula text only, unless it contains `@` |
| `[[<formula>]]` | Immediate inline roll: rolled **when the HTML is enriched**, with the result shown | `rollData` if it contains `@`. It produces a random number at every render |
| `<section class="secret" …>` | GM-only block, stripped unless `secrets: true` | the viewer's permission |

---

## 4. How common each syntax is (packs)

Counted with a regex scan over every `packs/**/*.json` file (13,984 JSON files, raw text, so this includes non-description fields). "Files" is the number of files with at least one occurrence.

| Syntax | Occurrences | Files | Heaviest packs |
|---|---:|---:|---|
| `@UUID[…]` (all) | 8,866 | 2,432 | classFeatures 3,261 · archetypes 1,999 · monsters 899 · classes 840 |
| `@UUID[…]{label}` | 8,843 | 2,428 | (23 with no label) |
| `@UUID[Compendium.…]` | 8,865 | | 1 non-compendium `@UUID[Actor.…]` |
| `@Compendium[…]` | 516 | 225 | dnd5e-items 308 · dnd5e-class-features 192 (the link targets include `dnd5e.*` packs, which are not A5E) |
| `@Embed[…]` | 52 | 27 | backgrounds 50 (all are `RollTable` embeds) |
| `[[/r …]]` | 498 | 276 | monsters 145 · adventuringGear 134 · classFeatures 65 |
| `[[…]]` immediate | 74 | 52 | adventuringGear 28 · monsters 27 · roll-tables 15 |
| `[[…@…]]` (roll-data reference inside brackets) | 2 | 1 | adventuringGear (`[[@prof]]`, `[[floor(@prof/N)]]`) |
| `[[/condition …]]` | 383 | 145 | monsters 179 · classFeatures 89 · miscActors 42 · maneuvers 22 |
| `[[/ref …]]` | 53 | 37 | monsterFeatures only: `actor.name` ×42, `actor.system.attributes.maneuverDC` ×6, `…spellDC` ×2, `…spellcasting` ×2, `…casterLevel` ×1 |
| `[[/check …]]` | 31 | 31 | one identical string repeated (skill + ability + label) |
| `[[/save …]]` | 31 | 31 | one identical string repeated (`dc=10 ability=dex`) |
| `[[/browser …]]` | 6 | 6 | classFeatures (knack lists) |
| `[[/choose …]]` | 0 | 0 | |
| `[[/gmr\|/br\|/sr\|/pr …]]` | 0 | 0 | |
| Malformed `[[/1d6]]`, `[[/r1d8]]`, `[[/r2d6]]`, `[[/r10d10 #fire]]` | 4 | | no space after the command, so neither A5E's nor (presumably) core's roll pattern treats them as rolls |
| `class="secret"` | 978 | 370 | dnd5e-monsters 929 |
| `@Item[`, `@Actor[`, `@JournalEntry[`, `@Check[`, `@Damage[` | 0 | 0 | |

Typical forms: `[[/r NdN]]` (341 of the 498), `[[/r NdN+N #charges]]`, `[[/r NdN #<damage type>]]`; `[[/condition id=<id>]]` (380 of the 383 have no label).

---

## 5. ETL recipe: static HTML with no Foundry runtime

Goal: turn a stored description into safe static HTML for the website. Process tokens in this order. A5E's enrichers run inside core's pipeline, and core's exact order is not in this source, but these tokens never overlap in the content.

| Token | Static rendering | Can render without the actor? |
|---|---|---|
| `<section class="secret">…</section>` | Drop the block (the site is not a GM view) | yes |
| `@UUID[uuid]{Label}`, `@Compendium[id]{Label}` | `Label`. Optionally wrap it in a link to the site's page for that UUID (map UUID → source via [14](14-compendium-packs.md)). Targets in `dnd5e.*` or premium-module packs may not exist, so emit plain text for those | yes |
| `@UUID[uuid]` with no label | Resolve the name from the pack index ([14](14-compendium-packs.md)); fall back to the last UUID segment | needs a pack lookup |
| `@Embed[uuid …]` | Render the target roll table's results as an HTML table from the pack source, or degrade to a link with the table's name | needs a pack lookup |
| `[[/r formula #flavor]]` | `<span class="roll">formula</span>`, with the flavor as a title if present. Never roll | yes, unless the formula has `@`, in which case see the next row |
| `[[formula]]` (immediate) | Show the **formula**, not a rolled number: Foundry would show a fresh random result at each render. For `@…` formulas, substitute from the export's roll data and reduce with a deterministic evaluator ([07](07-roll-time-math.md), [08](08-getrolldata.md)); fall back to the raw text | `@` forms need roll data |
| `[[/check …]]` | Text: the `label` argument, or `"<Skill> Check"` / `"<Ability> Check"` from `CONFIG.A5E` names (English in `public/lang/en.json`). Append `(DC N)` only if `dc` is a plain number; if it contains `@`, evaluate against roll data or omit it | yes, except `dc` with `@` |
| `[[/save …]]` | `label`, or `"<Ability> Saving Throw"` / `"Death Saving Throw"` / `"Concentration Saving Throw"`, plus `(DC N)` as for check | as check |
| `[[/condition id=X]]` | `label`, or the condition name (`A5E.conditions.<id>.name`). Optionally a tooltip from `A5E.conditions.<id>.description` | yes (but the icon and naming depend on world settings) |
| `[[/ref actor.<path>]]` / `[[/ref item.<path>]]` | **Look up the value in the enriched export**: `actor.name` → the actor name; `actor.system.…` → the prepared value from `derived` (not `source`; maneuverDC and spellDC are derived, see [06](06-derived-calculations.md)). If the value is missing, falsy, or not a number or string, leave the raw token, which matches Foundry's no-replacement behaviour | **No. Needs prepared actor or item data** |
| `[[/browser … label="…"]]` | `label` as plain text | yes |
| Unknown or uppercase `[[/Check …]]`, malformed `[[/1d6]]` | Leave as literal text (Foundry leaves them too) | yes |

Patterns that **cannot** be rendered faithfully from stored data alone:

1. `[[/ref …]]`: it reads live document properties, so it needs the prepared actor or item. The export macro should capture these, or the ETL reads them from `derived`.
2. `[[…@…]]` and `dc=` with `@`: they need `getRollData()` output ([08](08-getrolldata.md)).
3. `[[…]]` immediate rolls: inherently random. Show the formula.
4. `@Embed` and unlabeled `@UUID`: they need the linked document.

Option for consumer 2: the export macro can call `TextEditor.enrichHTML(desc, {relativeTo: item, rollData: actor.getRollData(item), secrets: false})` to get Foundry's own rendering. But that **evaluates immediate `[[…]]` rolls** (random values) and the check/save `dc` with `new Roll(...).evaluate()`, so its output is not reproducible. It also emits `fa-*` icon markup and `data-*` attributes that need the system CSS. Whether `enrichHTML` has other side effects is Foundry core behavior, not in this source. A5E's own enrichers create detached DOM nodes only (no document writes, chat or rolls posted), apart from the `dc` `Roll.evaluate()`.

---

## 6. Checked against samples

Counted in the raw exports under `exports/2026-11-27-a5e-1.5.3/`: `items[].system.description`, `items[].system.unidentifiedDescription`, and every `items[].system.actions[*].description`. All hits are in item `description`; action descriptions and unidentified descriptions had none.

| Syntax | Druid 9 | Sorcerer 9 | Herald 9 | Ranger 9 | Berserker 9 | Total |
|---|---:|---:|---:|---:|---:|---:|
| `@UUID[…]{label}` | 67 | 97 | 50 | 72 | 71 | 357 |
| `@UUID[…]` no label | 0 | 0 | 0 | 0 | 0 | 0 |
| `@Compendium[…]` | 0 | 0 | 2 | 0 | 0 | 2 |
| `@Embed[…]` | 0 | 0 | 0 | 0 | 0 | 0 |
| `[[/r …]]` | 9 | 7 | 6 | 5 | 4 | 31 |
| `[[…]]` immediate | 0 | 0 | 0 | 0 | 0 | 0 |
| `[[/condition …]]` | 8 | 7 | 7 | 7 | 7 | 36 |
| `[[/check …]]` | 1 | 1 | 1 | 1 | 1 | 5 |
| `[[/save …]]` | 1 | 1 | 1 | 1 | 1 | 5 |
| `[[/ref …]]` | 0 | 0 | 0 | 0 | 0 | 0 |
| `[[/browser …]]` | 0 | 0 | 0 | 0 | 0 | 0 |
| Other `[[/cmd …]]` | 0 | 0 | 0 | 0 | 0 | 0 |
| `class="secret"` | 0 | 0 | 0 | 0 | 0 | 0 |
| `@` inside `[[…]]` | 0 | 0 | 0 | 0 | 0 | 0 |

Takeaway for the site: in current player data, every token can be rendered statically from stored text alone (link labels, roll formulas, condition and check labels). The roll-data-dependent forms (`[[/ref]]`, `@` in rolls) appear only in packs (monster features, some gear), not in these characters.

---

## 7. Open questions / not determinable from source

- Foundry core's enricher regexes, their order relative to `CONFIG.TextEditor.enrichers`, and the exact HTML for content links, embeds and inline rolls (core behavior).
- What core does when an enricher returns a primitive (as `[[/ref]]` does) instead of an `HTMLElement`.
- Whether core's tooltip renderer localizes the raw i18n key that `[[/condition]]` puts in `data-tooltip`.
- Whether core `enrichHTML` has side effects beyond building DOM (for example, caching).
- How the `@Compendium[dnd5e.…]` links (into the `dnd5e` system's packs) behave in an A5E world where those packs do not exist.
