# HomeLab Network Doctor

[简体中文](README.zh-CN.md)

A zero-dependency Python tool that answers the question every home-lab owner
asks at 1 a.m.: **"the internet is down — but which layer is actually broken?"**

It checks, in one report:

- **DNS answers from a specific server** — your router, your AdGuard Home,
  your ISP — not whatever the OS happens to use. A hand-rolled DNS client
  (standard library only) asks each server directly.
- **Ad-blocking interception** — a normal domain resolving to `0.0.0.0`
  means a blocklist is swallowing a domain some service needs. The report
  says so, and suggests allowlisting that single domain instead of turning
  ad-blocking off.
- **Fake-IP mismatches** — OpenClash answers from `198.18.0.0/16`, sing-box
  commonly from `198.19.0.0/16`. A fake-IP is fine for the core that issued
  it, but a second router, or a service with SSRF checks, will reject it.
  The report flags it before you spend an hour guessing.
- **TCP reachability** of gateways, panels and services.
- **HTTP reachability**, distinguishing "site returned 403" (network is
  fine) from "cannot connect at all".
- **Gateway-chain consistency** (`chains`) — for multi-router labs, each
  chain's DNS answers must land in that chain's own fake-IP range.
- **Pre-install safety** (`preflight`) — check a service's domains against
  your blocklist *before* installing it.
- **Self-healing guardian** (`guardian`) — panels that regenerate the core
  config wipe hand-written ad-blocking rules on every deploy; the guardian
  re-applies them idempotently, with backup and atomic writes.
- **Change-only history** (`--history`) — daily runs diff against the last
  one; you hear about new failures and recoveries, not a wall of green.
- **Symptom-first diagnosis** (`diagnose`) — evidence → likely cause →
  suggested action, never a bare verdict.

Born from running a real home lab — Proxmox VE, iStoreOS/OpenWrt, OpenBox
(sing-box), AdGuard Home and a NAS — where most "the proxy is broken"
incidents turned out to be DNS, fake-IP or blocklist issues one layer below.
The whole journey, every incident and the maintenance loop it produced are
documented in [`docs/from-zero-to-closed-loop.md`](docs/from-zero-to-closed-loop.md)
([中文详细版](docs/from-zero-to-closed-loop.zh-CN.md)),
the [incident log](docs/incidents.md) and the
[maintenance guide](docs/maintenance.md).

## Quick start

No installation needed beyond Python 3.10+:

```bash
git clone https://github.com/RaisonShen/homelab-network-doctor.git
cd homelab-network-doctor
PYTHONPATH=src python3 -m homelab_network_doctor \
  --dns 192.168.1.1 --host example.com --blocked-host doubleclick.net
```

Or install it:

```bash
pip install .
homelab-network-doctor --dns 192.168.1.1 --host example.com
```

Example output:

```text
[OK  ] DNS 192.168.1.1 -> example.com: 93.184.216.34
[OK  ] DNS 192.168.1.1 -> doubleclick.net: blocked as expected (0.0.0.0)
[WARN] DNS 192.168.1.1 -> api.example.com: 198.18.0.5 is a fake-IP. ...
[FAIL] DNS 192.168.1.1 -> cdn.example.com: resolved to 0.0.0.0: an
       ad-blocking DNS list is intercepting this domain. ...

2 ok, 1 warning(s), 1 failure(s)
```

Exit code is `1` when any check fails, so it drops straight into cron,
systemd timers or a monitoring script.

## Config file

```bash
homelab-network-doctor example-config > config.json
# edit config.json: your DNS servers, hostnames, services
homelab-network-doctor --config config.json --format markdown --output report.md
```

See [`examples/config.example.json`](examples/config.example.json).
Reports can be `text`, `markdown` or `json`.

## The full loop

```bash
# before installing any service: will your own DNS break it?
homelab-network-doctor preflight --dns 192.168.1.1 --domain api.example.com

# are both gateway chains self-consistent?
homelab-network-doctor chains --config config.json

# panel deploy wiped the ad-blocking rules again? heal it
homelab-network-doctor guardian --config-file /opt/open-box/etc/config.json \
  --rule-set adblock=/opt/open-box/etc/adblock.srs --dry-run

# something is wrong and you only know the symptom
homelab-network-doctor diagnose one-chain --config config.json

# daily check, reporting only what changed
homelab-network-doctor --config config.json --history history.jsonl
```

## Documentation

- [From zero to a closed loop](docs/from-zero-to-closed-loop.md)
  ([中文](docs/from-zero-to-closed-loop.zh-CN.md)) — how this lab was
  built, what broke, and the maintenance loop that came out of it
- [Incident log](docs/incidents.md) — 11 real failures, evidence first
- [Maintenance guide](docs/maintenance.md) — daily/weekly/monthly rhythm,
  cron and systemd examples
- [Architecture](docs/architecture.md) — principles and module map
- [Troubleshooting](docs/troubleshooting.md) — failure-mode quick reference

## Development

```bash
python3 -m unittest discover -s tests -v
```

Standard library only — no dependencies to audit, runs on a router, a NAS,
or any box with Python 3.10+.

## License

MIT
