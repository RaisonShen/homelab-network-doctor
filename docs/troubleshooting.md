# Troubleshooting home-lab network failures

Failure modes collected from running Proxmox VE + iStoreOS/OpenWrt +
OpenBox (sing-box) + AdGuard Home at home. Each one looked like "the proxy
is broken" and turned out to be something else.

## 1. A service domain resolves to 0.0.0.0

**Symptom:** a newly installed service cannot reach its own API/CDN, while
everything else works.

**Cause:** your ad-blocking DNS (AdGuard Home with a big blocklist) is
intercepting a domain the service needs. Aggressive lists sometimes block
whole suffixes, including free-domain suffixes a small service may live on.

**Fix:** check the domain against your DNS first
(`homelab-network-doctor --dns <your-dns> --host <domain>`). If it returns
`0.0.0.0`, allowlist **that single domain** (e.g. `@@||example.com^` in
AdGuard user rules) — never allowlist a whole suffix. Alternatively give
the service a DoH fallback so it does not depend on LAN DNS.

**Rule of thumb:** before installing any service, resolve every domain it
needs through your ad-blocking DNS.

## 2. Two routers, two fake-IP ranges

**Symptom:** router A works, router B (or the `.3` gateway) has no
international connectivity, yet its own dashboard looks healthy.

**Cause:** the DNS handed to clients returns fake-IPs from router A's
range (`198.18.0.0/16`, OpenClash) while router B's core only recognises
its own range (`198.19.0.0/16`, sing-box). B receives addresses it never
issued and cannot map back to domains.

**Fix:** each gateway chain must be self-consistent: clients using gateway
B must also use DNS that answers with B's fake-IP range (or real IPs).
Do not mix "gateway from B, DNS from A".

## 3. Panel regenerates config and drops hand-written rules

**Symptom:** ad-blocking or routing rules you added by hand vanish after a
panel update or redeploy.

**Cause:** panels such as OpenBox regenerate the core config
(`config.json`) from their own database on every deploy. Anything edited
directly into the generated file is disposable by design.

**Fix:** keep hand-written rules in a small idempotent "guardian" script
that re-applies them after each deploy (back up, patch, validate with the
core's own `check`, restart, then verify with a real DNS query). Run it on
a timer so a redeploy heals itself within minutes.

## 4. Dual gateways break a container on restart

**Symptom:** a router container/VM works until it restarts, then has no
default route or the wrong one.

**Cause:** two network interfaces both declaring a gateway. The surviving
default route depends on interface bring-up order.

**Fix:** exactly one interface carries the gateway; the other is
address-only. Verify by reading the config back before starting the
container, not after it fails.

## 5. "Internet down" but LAN is fine

**Symptom:** every device shows connected, the router admin page loads,
but nothing external opens. Traffic counters show tiny downstream and
larger upstream — devices shouting into a dead line.

**Cause:** usually the modem's PPPoE session or the ISP line, not your
routers. Two independent machines disappearing from a mesh VPN in the same
minute points at their shared uplink.

**Fix:** restart the modem first, wait for it to re-dial, then the main
router. Do not touch the soft-routers; they recover on their own once the
uplink returns.
