# 0011 — Content library: JSONB documents, live references, site-owned overlays

**Status:** accepted · **Date:** 2026-12-04 · **Amends:** [0003](0003-character-write-model-store-choices-derive-numbers.md) (content references are live, never pinned), [0007](0007-permissions-two-roles-plus-grants.md) (promotion moves the row) · **Related:** [0004](0004-rules-enforcement-caps-block-penalties-warn.md) (drift, corrections), [0005](0005-rules-engine-pure-module-one-cell-per-number.md) (loader, conditions, stable effect ids), [0006](0006-golden-tests-adventurers-guide-only-answer-key.md) (Content sweep), [0009](0009-one-always-on-container-sse-on-railway.md) (seed is a separate command)

## Context

The site owns A5E's rules math, so it needs the rules content: 12,618 non-monster documents (~28 MiB stripped) fetched from a pinned upstream tag, plus Campaign homebrew that may be promoted to the Site library. About 41% of the documents are third-party or untagged and can't be shown until their licenses are vetted. The pack data needs fixes the site must not write into the fetched documents. Characters refer to content by its pack `_id` (ADR 0003). Descriptions carry Foundry link and enricher syntax. One developer, learning web development, maintains it.

## Decision

- **One `content` table.** The stripped document is JSONB; a few filter columns (`type`, `source_key`, `level`, `classes`, `feature_type`, `tradition`, `school`) are derived from it on every write. Primary key: the pack `_id`; homebrew gets a generated id of the same shape. Grants and effects stay inside the document.
- **Content sources.** Every product is a `content_source` row (license, notice text, vetting, `enabled`). All packs are seeded; only SRD sources start enabled; untagged content is "provenance unknown", disabled. Each Campaign picks from the enabled sources (`campaign_source`), which limits what is offered, never what a Character already has.
- **Live references.** Characters reference content by id only; changes apply on the next `evaluate`, and choices made illegal are grandfathered and flagged (ADR 0004). Every change first copies the old row to `content_revision`.
- **Corrections overlay.** `upstream_body` is never edited; `body` = upstream + `correction` rows, rebuilt on seed and on saving a correction. Everything reads `body`. Conditions and progression steps are site-owned tables keyed by content id.
- **Re-seed.** `pnpm content:seed --tag <tag>`: a dry-run report by default, `--apply` in one transaction; upsert by id; content gone upstream is retired, never deleted; an in-use grant or effect id missing upstream stops the apply. Re-running is a no-op.
- **Descriptions.** Converted and sanitized to site HTML when seeded or saved; `[[/ref]]` and link visibility are resolved when the page is shown.
- **Homebrew and promotion.** Homebrew is `content` with `scope = campaign` and records `derived_from`. Promotion (Site admin only) moves the row to `scope = site`, keeping its id, under a Site homebrew source (amends 0007).
- **Status.** `active`, `retired` (no new picks), `draft` (reserved for the content-import workflow, with `import_batch_id`). Seeded content is never deleted; homebrew only while unused, enforced by foreign keys.

## Consequences

- Fixing a converter or a correction is a rebuild over stored rows, with no refetch. Upstream changes are reviewed in a report before they land.
- Live references mean an upstream or homebrew change can alter existing Sheets; the revision table, the drift flag and the dry run are the safety net. Pinning would have put a version on every reference and several versions in the loader.
- Grant and effect ids are now a hard contract with upstream; a re-seed that breaks one cannot apply without a mapping.
- Licensing is enforced by data (`enabled`), so `/legal` and the Content sweep follow the enabled sources automatically.
- The content-import workflow gets its states (`draft`, `import_batch_id`) and machinery (report, diff, revisions) without new tables now.
