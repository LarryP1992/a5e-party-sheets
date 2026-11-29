# Diagram generator

Python scripts that generate the project's data-model and write-path diagrams as Obsidian Excalidraw files (`.md`), plus an SVG preview of each. The diagrams follow the [Salesforce Architects diagramming standards](https://architect.salesforce.com/docs/architect/reference-diagrams/guide/data-model-notation): cards list every column with its Postgres type and keys, and relationships are elbow arrows bound to both cards with native cardinality arrowheads. The diagrams are generated rather than hand-drawn so a schema change is a one-line edit followed by a re-run.

Standard library only; Python 3.9+.

| Script | Diagram |
|---|---|
| `erd_build.py` | Character write model, 1 of 2: Build (Character, Build step, Build choice, inventory, spellbooks) |
| `erd_play.py` | Character write model, 2 of 2: Play and records (play state, active effects, overrides, change log, character source) |
| `write_path.py` | Character write path: how one save reaches the database and every open Sheet |
| `erdkit.py` | Shared card, relationship and key helpers, and **every table's column list** (`R_CHARACTER`, `R_BUILD_STEP`, …) |
| `lib.py` | Excalidraw element builder, Obsidian file writer, SVG preview and layout checker |

## Usage

```sh
mkdir -p tools/diagrams/out
python3 tools/diagrams/erd_build.py tools/diagrams/out/build
python3 tools/diagrams/erd_play.py tools/diagrams/out/play
python3 tools/diagrams/write_path.py tools/diagrams/out/write-path
```

Each run writes `<name>.md` (open in Obsidian with the Excalidraw plugin) and `<name>.svg` (a quick preview), and prints `no problems` or a list of layout problems: a line crossing a card, overlapping labels, or a label sitting on a card. Fix every reported problem before publishing. On macOS, `qlmanage -t -s 2600 -o tools/diagrams/out tools/diagrams/out/build.svg` renders a PNG of the preview.

`out/` is git-ignored. Copy the `.md` files into the planning vault's `drafts/` folder, replacing the existing diagrams with the same names.

## Changing the schema

- **Add, remove or retype a column:** edit the table's `R_…` list in `erdkit.py`. Each row is `(mark, column, type, keys)`: mark `#` for a column that identifies the row, `•` otherwise; keys like `"PK"`, `"FK character · null"`, `"UK"`.
- **Add a table or relationship:** add a `card(...)` and `rel(...)` call to the diagram script, then re-run until the checker reports no problems. Parents go above or left of their children.

## Rules the output must keep

These come from the Obsidian Excalidraw skill the files were designed with:
- Excalifont (`fontFamily: 5`), no text under 14 px.
- No `"`, `(` or `)` in any text; `lib.py` asserts this.
- An empty `## Text Elements` section.
