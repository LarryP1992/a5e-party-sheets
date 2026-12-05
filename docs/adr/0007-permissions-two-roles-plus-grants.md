# 0007 — Permissions: two roles plus grants, one pure `can()`

**Status:** accepted · **Date:** 2026-12-01 · **Related:** [0003](0003-character-write-model-store-choices-derive-numbers.md) (inventory rows), [0004](0004-rules-enforcement-caps-block-penalties-warn.md) (Overrides are GM-only), [0006](0006-golden-tests-adventurers-guide-only-answer-key.md) (`can()` is a test-first unit seam) · **Amended by:** [0010](0010-play-state-commands-and-concurrent-edits.md) (opening a Trade)

## Context

The site is now the party's live, editable character sheet, not a read-only viewer. Players edit their own Characters, the GM edits any Character in the Campaign, and there is no approval workflow. People sign in with Discord or Google (authentication); this ADR decides what each signed-in person may do (authorization). It needs to cover tiers we can already see coming: a Player trusted to author homebrew, a co-GM, a second group joining within about six months of launch. It also needs to stay simple enough to test as a table.

## Decision

- **Two roles, on the Membership.** A Member's `role` is `gm` or `player`. Roles belong to a Membership, not a User, so one User can be GM in one Campaign and Player in another. **A Campaign has one or more GMs, all with equal rights.** A GM may own Characters.
- **Grants instead of more roles.** A **Campaign grant** is a named permission a GM gives one Member, revocable, ending with the Membership. Launch has one: *author Campaign content*. A **Site grant** is a named site-wide permission the Site admin gives one User. Launch has one: *create Campaigns*; whoever creates a Campaign becomes its GM. A "trusted player" is a Player with grants, not a role.
- **The Site admin** is a flag on the User. It holds every Site grant and alone promotes Campaign content to the Site library and edits or retires Site library content. **It gives no access inside a Campaign**; only a Membership does that. The admin promotes only from Campaigns they belong to. The admin may also promote a Player to GM and is the only one who can demote or remove another GM.
- **Characters.** Every Member reads every Character in their Campaign; nothing about a Campaign is public. Build changes: the owner and any GM. Play state (HP, slots, resources, hit dice, exertion, rests, Active effects, and inventory not created by a grant): the owner, any GM and a Stand-in. Overrides and GM boons: GM only. A Member may apply an Active effect from content their own Character has to any Character in the Campaign, and may end the effects they applied. A Player creates any number of Characters for themselves; a GM may create unassigned ones and assign or transfer ownership. The owner or a GM retires a Character; only a GM restores or permanently deletes one.
- **Stand-ins.** The owner or a GM may let another Member edit a Character's play state while its player is away. It never covers build changes, lasts 24 hours unless revoked sooner, is shown on the Sheet, and each edit is attributed to the Stand-in's own User in `change_log`.
- **Content.** Any Player may create an Item from their own Sheet; it goes into the Campaign library. Spells, features, feats, maneuvers and Items made in the library need a GM or the *author Campaign content* grant. A creator may edit, retire or (when unused) delete their content until another owner's Character uses it; a GM always may. Content in use is retired, never deleted.
- **Membership.** GMs create invite links: single-use, expiring after 72 hours, revocable, always joining as Player. A Player may leave and a GM may remove one; the last GM cannot leave. A departing Member's Characters become unassigned (GM-controlled) and are kept, their content stays with their name as creator, their grants and Stand-ins end, and their live-update streams close.
- **Accounts.** Discord and Google sign-ins with the same verified email are one User.
- **One pure function.** `can(actor, action, target) → allowed | denied(reason)`. It does no I/O. A loader gathers `actor` (`userId`, `isSiteAdmin`, `siteGrants`, `membership: { role, campaignGrants } | null`, `standInFor`) and `target` (the Character's campaign, owner and retired flag, or the content's creator and the owners of Characters that use it) first. Every form action and every live-update connection, on open and on each reconnect, calls `can()` before doing anything. The permission matrix in the issue tracker is its test table.

## Alternatives considered

- **A third role (`trusted_player`):** every later tier becomes another role, and roles stop combining ("trusted for items but not spells").
- **Exactly one GM, with co-GMs as a bundle of grants:** every GM-only rule (Overrides, transfers, boons) would have to become grantable, spreading one idea across many rows. Two kinds of GM is also confusing, as Foundry's "Assistant GM" shows.
- **The Site admin can read every Campaign:** convenient for promotion, but it breaks least privilege and lets admin tests pass on GM rights. A nomination flow is the add-on answer once other groups arrive.
- **Any User can create a Campaign (self-service):** small in code, but brings abuse, hosting cost, liability for strangers' homebrew, and terms and privacy pages. Kept as part of the "open the site to other groups" add-on; the *create Campaigns* Site grant covers a second group without it.
- **Reusable invite links with approval:** more machinery than a five-person table needs.
- **Players apply effects only to their own Characters:** forces the target's player to click for every buff and loses the link to the caster's concentration.

## Consequences

- **Schema.** `member.role` stays; the one-GM partial unique index is not created. New tables for Campaign grants, Site grants and Stand-ins (with `expires_at`). `invite` uses single-use, 72-hour defaults. `character` gets a retired flag and a nullable owner. Content records its creator.
- **Testing.** `can()` is built test-first from the matrix; each cell is a test case.
- **Live updates.** The server tracks open streams per User so removal can close them.
- **Later.** New tiers become new grant names, not new roles. Self-service signup and a Site library nomination flow are add-ons.
