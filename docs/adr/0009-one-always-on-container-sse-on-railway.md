# 0009 — One always-on container with in-process SSE, on Railway Hobby

**Status:** accepted · **Date:** 2026-12-01 · **Related:** [0001](0001-sveltekit-over-nextjs.md) (SvelteKit has no native WebSockets), [0007](0007-permissions-two-roles-plus-grants.md) (subscribing is a permission; removal closes streams), [0008](0008-better-auth-three-sign-in-methods-invite-only.md) (streams keyed by session; the site sends email)

## Context

The site is the party's live character sheet: six people, a few hours a week, plus mid-week level-ups. A change to a Character must reach every open Sheet without a refresh. A cold start or sleeping database at the table is a visible failure. Characters live only in this database. Budget: keep cost low, but never pick a less stable, less secure or harder option because it is cheaper. Serverless hosts can't hold streams cheaply (Vercel Hobby caps at 300 s and bills memory while open), so serverless would need a managed real-time vendor (Ably). Fly.io's new free plan and $4 Postgres pause when idle and are days old.

## Decision

- One always-on SvelteKit `adapter-node` container, **one replica**, on **Railway Hobby**, with Railway Postgres on the private network. Live updates are **server-sent events broadcast in-process**; events carry `{characterId, version}` and clients refetch through `load`.
- Deploys: push to `main` → CI must pass (Railway "Wait for CI") → build from the repo `Dockerfile` → pre-deploy `drizzle-kit migrate` → switch on `/healthz`. Migrations are expand/contract. The content seed is a separate manual command.
- Streams: 25 s heartbeat, server-closed at ~14 min (Railway cuts at 15), 10 s draining with a `reconnect` event on SIGTERM, `node build` as PID 1, refetch on every reconnect.
- Config from environment variables validated at startup; client IP from `X-Real-IP`.
- Backups: a nightly Railway cron service `pg_dump`s over the private network, encrypts with `age`, and uploads to Backblaze B2 (30 days). The private key is held only by the GM. One practice restore before launch.
- Custom .com on Cloudflare DNS; Postmark for transactional email. Local + CI + production only.

## Consequences

- About $5/month. No SLA. A $20 hard usage limit and an uptime monitor stand in for one.
- No fan-out layer to learn or run, but **more than one instance would break broadcasts**. Ably (or Redis pub/sub) is the documented replacement if that ever changes.
- Every deploy and every 15 minutes drops streams, so reconnect-and-refetch is mandatory, not optional.
- Railway Hobby appears to lack built-in DB backups; the B2 job is the only backup and must be monitored and restore-tested.
- Railway Config as Code is deprecated (read until 2027-01-01), so settings are dashboard-only and documented in `docs/deploy.md`.
- Leaving Railway is cheap: Dockerfile, plain Postgres dumps, DNS elsewhere.
