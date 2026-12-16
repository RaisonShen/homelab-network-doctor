# From zero to a closed maintenance loop

The full story (Chinese, detailed): [从零到闭环](from-zero-to-closed-loop.zh-CN.md).
This page is the English summary.

## Starting point

Three requirements: the whole house online (fast domestic, working
international), ads blocked without breaking real services, and — when
something breaks — knowing which layer failed instead of guessing.

The shape that emerged is a common home-lab pattern: a main router, two
soft-routers as mutually backing-up gateway chains (OpenClash-style with
fake-IP 198.18/16, sing-box-style with 198.19/16), a dedicated
ad-blocking DNS, NAS and small services, and clients that switch chains
by picking a saved Wi-Fi profile. One chain can be broken while the
house keeps working on the other.

## Problems actually hit, in order

1. **Blocklists swallowing service domains** — once a whole free-domain
   suffix. Fix: allowlist single domains only. Became the `preflight`
   command: check every domain before installing a service.
2. **Fake-IP range mismatch** — chain B dead while its dashboard looked
   healthy, because clients held chain A's fake-IPs. Became `chains`.
3. **Panel deploys wiping hand-written rules** — config regenerated from
   the panel database on every deploy. Became the idempotent `guardian`.
4. **The guardian failing silently** — a wrong file path, never
   exercised until the day it mattered. Guardian now fails loudly;
   recovery is rehearsed monthly.
5. **Dual-gateway restart roulette**, **editing generated files**,
   **load-balanced egress breaking CDN links**, **fake panel todos**,
   **API port conflicts after upgrades**, **1 a.m. ISP outages that look
   like router failure**, and **DNS upstream loops**. Each is written up
   in the [incident log](incidents.md) with evidence and prevention.

## The closed loop

```text
scheduled check -> diff vs last run -> report only changes
      ^                                        |
      |                                        v
record to history <- verify on real client <- one backed-up change
```

Daily automated checks with change-only reporting, preflight before
installs, a self-healing guardian on a timer, weekly chain verification,
monthly recovery rehearsal, and every incident logged and — where
possible — turned into an automated check. Details:
[maintenance.md](maintenance.md). Design: [architecture.md](architecture.md).
