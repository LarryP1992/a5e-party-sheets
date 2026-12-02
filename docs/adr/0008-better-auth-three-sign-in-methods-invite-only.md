# 0008 — Better Auth for shipping, hand-rolled auth as a learning detour; invite-only Users

**Status:** accepted · **Date:** 2026-12-01 · **Related:** [0007](0007-permissions-two-roles-plus-grants.md) (the auth layer feeds `can()`; removal closes streams), [0006](0006-golden-tests-adventurers-guide-only-answer-key.md) (Playwright paths sign in through a test-only session helper)

## Context

The site is the party's live character sheet: a handful of players, invite-only Campaigns, real-time streams that must close when access ends (ADR 0007). The developer is learning web development through this project and wants to understand what auth involves. Auth.js is in maintenance mode; Lucia, Arctic and Oslo are deprecated; hosted providers (WorkOS, Clerk, Auth0) would keep users and sessions out of our database. Better Auth ships often and has had several security advisories in 2026.

## Decision

- Ship with **Better Auth**, pinned exactly (1.7.29 at time of writing, never below 1.7.16), with security advisories applied within a week and minor upgrades only once stable with an upgrade guide.
- **Three Sign-in methods: Discord, Google, Password.** One person is one User: methods link only on a verified email; a Password requires email verification before use. Passwords are hashed with scrypt, 12–128 chars, breached passwords rejected.
- **Users are created only by accepting an Invite** (plus a one-time Site admin bootstrap). Sign-up is otherwise disabled on every method.
- **Database sessions, 30-day sliding, cookie cache off**, so revocation is immediate; streams are tracked by session and closed on sign-out, revocation, expiry or removal.
- Site admin and Site grants live in site-owned tables; Better Auth's tables are never hand-edited.
- Before Better Auth goes in, the developer builds auth by hand on a throwaway branch (sessions, Argon2id password, magic link, Discord OAuth), time-boxed to about two weeks.

## Consequences

- We own a password store, so the site must send email (verification, reset, new-method notices) through a transactional provider and needs its own domain.
- Upgrades are deliberate work: regenerate the schema, migrate, sign in by hand with each method.
- Every request reads the session row; negligible at this scale, and it is what makes removal instant.
- Locked-out players recover only through reset or another Sign-in method; there is no admin back door.
- The detour code is never merged; its value is understanding, not reuse.
