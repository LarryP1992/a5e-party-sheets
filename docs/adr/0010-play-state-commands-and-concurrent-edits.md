# 0010 — Play-state commands and concurrent edits

**Status:** accepted · **Date:** 2026-12-04 · **Amends:** [0003](0003-character-write-model-store-choices-derive-numbers.md) (play-state columns; one version counter), [0007](0007-permissions-two-roles-plus-grants.md) (opening a Trade) · **Related:** [0005](0005-rules-engine-pure-module-one-cell-per-number.md) (used amounts, `evaluate`, `rest`), [0009](0009-one-always-on-container-sse-on-railway.md) (Live updates, refetch on reconnect)

## Context

At the table several people change one Character at the same moment: the GM deals damage while the player spends a slot, another Member applies Bless, a Stand-in or a second GM edits too. Writing "field = value" from a browser loses updates. Limits (slots left, attunement) can be raced past. Phones drop connections and retry. Play state keeps no history, yet mistakes ("−70 HP") need a quick fix. The site runs as one instance (ADR 0009), and the developer is learning web development, so the model must be simple to build and to test.

## Decision

- Play state changes only through **named commands** (Take damage, Heal, Gain temp HP, spend/restore, toggles, Rest, inventory, coins). Counters change by **server-side deltas** clamped to 0..max; toggles are idempotent; play-state commands never check versions.
- Each command runs in a transaction that **locks the Character's `play_state` row** (`FOR UPDATE`), runs `evaluate` to check limits (Rule blocks), applies the deltas, increments `version`, writes `change_log`, then broadcasts.
- **One `character.version`**: every write increments it; Live updates carry it; build edits are optimistically locked on it, and a stale build edit is rejected and reloaded, never merged.
- Every command carries a client-generated **idempotency key**, stored unique on its `change_log` row; a repeat is a no-op.
- **No optimistic UI** and **no offline queue** at launch. Clients run one refetch at a time and drop stale versions.
- **Undo** is held by the browser: the exact reverse deltas of the user's own last command, as reported by the server. Nothing is stored for it.
- Columns: `play_state` (damage taken, temp HP, exertion spent, death saves, inspiration) and `play_counter(character_id, counter_key, used)` for slots, hit dice and resource uses; `active_effect` with content or boon changes, caster, concentration, level, duration, applied/ended by and at.
- Active effects end by hand, on lost concentration (new concentration effect or 0 HP, across all targets) or through the rest preview; no clocks. Ended effects are marked `ended_at`, restorable from the Sheet for 30 days, then purged.
- **Trade**: a shared window between two Characters; any change clears both Accepts; Accept is checked against the Trade's `revision`; the swap locks both Characters in id order; Decline moves nothing; one open Trade per Character, 15-minute idle close, no Undo. Any Member who may edit a Character's play state may open a Trade with any Character in the Campaign (amends 0007).

## Consequences

- No lost updates and no raced limits, at the cost of a row lock per command; fine at one instance and six people. Multi-Character commands (concentration, Trade) must lock in id order.
- Commands, not field edits, are the API for play state: every new play-state feature is a new command with its delta, clamp, limit check and Undo shape.
- Build edits can be refused by an unrelated play-state change; accepted because play pauses for level-ups.
- Every screen waits a round trip for its own edits; an optimistic UI or offline queue would be a later change with its own conflict rules.
- Concurrency is proven by integration tests against real Postgres; Playwright only proves propagation and reconnect.
