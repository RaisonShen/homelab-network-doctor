# Incident log

Real failures from a real home lab, generalised and desensitised. Format:
symptom / evidence / root cause / fix / prevention. Every incident that
could become an automated check, did.

## 1. Blocklist swallowed a service domain

- **Symptom:** newly installed service cannot reach its own API.
- **Evidence:** its domain resolves to `0.0.0.0` via the ad-blocking DNS,
  fine via a public resolver.
- **Root cause:** aggressive blocklist, once even a whole free-domain
  suffix, intercepting domains the service needs.
- **Fix:** allowlist the single domain (`@@||example.com^`), never a
  suffix; DoH fallback for the service.
- **Prevention:** `preflight` every domain before installing anything.

## 2. Fake-IP range mismatch killed one gateway chain

- **Symptom:** chain B dead for international traffic, dashboard healthy.
- **Evidence:** clients hold 198.18.x answers while B's core only knows
  198.19.x.
- **Root cause:** gateway from B, DNS answers issued by A.
- **Fix:** gateway and DNS from the same chain.
- **Prevention:** `chains` check verifies answers land in the chain's
  own fake-IP range.

## 3. Panel deploy wiped hand-written ad-blocking rules

- **Symptom:** ads return after every panel update/redeploy.
- **Evidence:** generated `config.json` no longer contains the layers.
- **Root cause:** panel regenerates config from its database; hand edits
  to generated files are disposable.
- **Fix:** idempotent guardian re-applies layers on a timer.
- **Prevention:** `guardian` command; verify with a real ad-domain query.

## 4. The guardian itself failed silently

- **Symptom:** rules wiped and not restored.
- **Evidence:** guardian logs show rollback every run; a rule-set path
  inside it was wrong and had never been exercised while rules existed.
- **Root cause:** untested recovery path.
- **Fix:** correct path; guardian now fails loudly on missing files.
- **Prevention:** rehearse recovery monthly; loud failure over silence.

## 5. Dual gateways, restart roulette

- **Symptom:** router container loses its default route after restart.
- **Evidence:** two interfaces both declare a gateway.
- **Root cause:** surviving route depends on bring-up order.
- **Fix:** one gateway interface only; read config back before starting.
- **Prevention:** pre-start config audit in the maintenance routine.

## 6. Editing the generated file instead of the source

- **Symptom:** changes vanish on restart.
- **Evidence:** runtime config regenerated from source config at boot.
- **Root cause:** edited the artifact, not the source.
- **Fix:** edit source only; treat generated files as disposable.
- **Prevention:** document source vs generated for every service.

## 7. Load-balanced egress broke download links

- **Symptom:** video downloads intermittently 403.
- **Evidence:** exit IP changes between link fetch and download.
- **Root cause:** CDN URLs bind to the fetching IP; load balancing
  rotates it.
- **Fix:** pin download traffic to one stable node; pin address-sensitive
  services to one country, in their own policy group.
- **Prevention:** specific rules before broad rules; no silent detours.

## 8. Fake "restart required" panel todos

- **Symptom:** panel insists a restart/deploy is pending.
- **Evidence:** extra group members are node names deleted by a
  subscription refresh; running config is correct.
- **Root cause:** stale references in the panel database.
- **Fix:** reconcile database vs running config; delete stale names.
  Do not deploy just to clear a badge — deploy wipes hand rules.
- **Prevention:** panel hints are clues, not commands.

## 9. API port conflict after panel upgrade

- **Symptom:** core refuses to start after panel update.
- **Evidence:** new panel version checks its API port; a forwarder was
  listening there.
- **Root cause:** port ownership not recorded.
- **Fix:** move the forwarder; API port belongs to the core alone.
- **Prevention:** port registry; read upgrade notes for port/path changes.

## 10. Whole house offline at 1 a.m. — it was the ISP

- **Symptom:** everything external dead, LAN fine, routers look guilty.
- **Evidence:** two independent machines left the mesh VPN in the same
  minute; main router reports no internet; downstream ~0, upstream busy.
- **Root cause:** modem PPPoE session / ISP maintenance.
- **Fix:** restart modem, wait for re-dial, then main router. Soft
  routers recover by themselves.
- **Prevention:** `diagnose internet-down` encodes this order.

## 11. DNS loops and cross-chain fake-IP leaks

- **Symptom:** resolution timeouts or one side randomly broken.
- **Evidence:** ad-blocking DNS upstream points at the router whose DNS
  upstream points back; or chain A's fake-IPs served to chain B clients.
- **Root cause:** upstream graph has a cycle / fake-IPs escape their chain.
- **Fix:** draw the upstream graph; it must be a DAG. Fake-IPs stay home.
  Server-side services get real answers (SSRF checks reject fake-IPs).
- **Prevention:** `preflight` warns on fake-IP answers for services.
