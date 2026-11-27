# a5e-party-sheets

A read-only, login-gated website where players review their [Level Up: Advanced 5th Edition](https://www.levelupa5e.com/) character sheets between sessions. The GM uploads enriched Foundry VTT actor exports after each session; every upload is an immutable snapshot and the latest one is displayed.

**Status: planning in progress** The build-ready spec and decision records are being assembled and will land here before any application code.

## Repository layout

| Path | What lives there | Committed? |
|---|---|---|
| `docs/adr/` | Architecture decision records: one file per decision, numbered | yes |
| `docs/reference/a5e-system-<version>/` | Notes on the A5E Foundry system source: data shapes, formulas, roll data | yes |
| `exports/` | Real Foundry exports of the campaign's characters | **never** (git-ignored) |
| `fixtures/` | Anonymized test data for the import pipeline (planned) | yes |

The Foundry export macro and its diff script are prototypes on the `prototype/enriched-export` branch, under `prototypes/`.

## Sample data

Real exports contain real players' characters, so they stay on the maintainer's machine. The whole `exports/` folder is ignored by the `/exports/` rule in `.gitignore`, however Foundry names the files.

```
exports/
  <YYYY-MM-DD>-a5e-<system version>/   one set per export session
    <Character>/
      *fvtt-Actor-*.json               raw export: Foundry's "Export Data"
      enriched-<Character>.json        enriched export: the macro's { source, derived, meta }
```

The newest dated folder is the current set; older folders are kept as history. Putting the A5E system version in the folder name matters because the export format changes between system versions.

**Adding a new set**

1. Check the system version in the Foundry console: `game.system.version`.
2. Create the folder: `mkdir -p exports/<date>-a5e-<version>/<Character>`.
3. Save each character's raw and enriched exports into its folder.
4. Confirm that git ignores them: `git status --short` should list nothing new, and `git check-ignore -v exports/<date>-a5e-<version>/*/*` should show the `/exports/` rule for each file.
5. Copy the set to the backup location outside the repo.

**Keep the backup current.** Git has no copy of ignored files, so `git clean -x` (or deleting the folder) loses them for good.

## A5E system source

The notes in `docs/reference/` are written against a local clone of the system at the tag that matches the live Foundry world:

```bash
git clone --depth 1 --branch <version> https://github.com/Pjb518/FoundryVTT-Level-Up-Official ~/Developer/FoundryVTT-Level-Up-Official
```

The live world currently runs **A5E 1.5.3** on Foundry v14.
