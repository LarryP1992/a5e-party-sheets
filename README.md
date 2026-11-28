# a5e-party-sheets

A login-gated website where a campaign's players keep their [Level Up: Advanced 5th Edition](https://www.levelupa5e.com/) characters: adding features and items, leveling up, and viewing the full sheet between sessions. The site does the A5E math itself, so it doesn't depend on any virtual tabletop.

**Status: planning in progress.** The spec and decision records will land here before any application code. An earlier plan for a read-only viewer fed by Foundry VTT exports was retired on 2026-11-28, when the group's likely move off Foundry meant a Foundry-fed site would go stale at the first level-up. Importing characters from Foundry may come later as an add-on.

## Repository layout

| Path | What lives there | Committed? |
|---|---|---|
| `docs/adr/` | Architecture decision records: one file per decision, numbered | yes |
| `docs/reference/a5e-system-<version>/` | Notes on the A5E Foundry system source: data shapes, how each number is calculated, licensing | yes |
| `exports/` | Real Foundry exports of the campaign's characters | **never** (git-ignored) |
| `fixtures/` | Anonymized test data (planned) | yes |

## How the A5E math is specified

The site's rules math is written against two sources:

- **`docs/reference/a5e-system-1.5.3/`** describes how the A5E Foundry system calculates each value (ability modifiers, AC, HP max, spell slots, resources, roll formulas), with every claim cited to a source file and line. Start with its README.
- **The enriched exports in `exports/2026-11-27-a5e-1.5.3/`** hold the numbers Foundry calculated for five real level-9 characters. They are the expected answers when testing the site's math.

Licensing of A5E rules content and the system's code is summarized in `docs/reference/a5e-system-1.5.3/15-licensing.md`.

## Sample data

Real exports contain real players' characters, so they stay on the maintainer's machine. The whole `exports/` folder is ignored by the `/exports/` rule in `.gitignore`, however Foundry names the files.

```
exports/
  <YYYY-MM-DD>-a5e-<system version>/   one set per export session
    <Character>/
      *fvtt-Actor-*.json               raw export: Foundry's "Export Data"
      enriched-<Character>.json        enriched export: { source, derived, meta } (2026-11-27 set only)
    diff-reports/                      raw vs enriched comparison per character
```

The newest dated folder is the current set; older folders are history. The A5E system version is in the folder name because the export format changes between versions. The enriched exports came from a Foundry macro that is no longer maintained, so later sets, if any, are raw exports only.

**Adding a new set**

1. Check the system version in the Foundry console: `game.system.version`.
2. Create the folder: `mkdir -p exports/<date>-a5e-<version>/<Character>`.
3. Save each character's raw export into its folder.
4. Confirm that git ignores them: `git status --short` should list nothing new, and `git check-ignore -v exports/<date>-a5e-<version>/*/*` should show the `/exports/` rule for each file.
5. Copy the set to the backup location outside the repo.

**Keep the backup current.** Git has no copy of ignored files, so `git clean -x` (or deleting the folder) loses them for good.

## A5E system source

The notes in `docs/reference/` were written against a local clone of the system at the tag of the campaign's Foundry world:

```bash
git clone --depth 1 --branch <version> https://github.com/Pjb518/FoundryVTT-Level-Up-Official ~/Developer/FoundryVTT-Level-Up-Official
```

The reference matches **A5E 1.5.3**, the version the campaign's Foundry v14 world runs.
