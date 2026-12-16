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

Born from running a real home lab — Proxmox VE, iStoreOS/OpenWrt, OpenBox
(sing-box), AdGuard Home and a NAS — where most "the proxy is broken"
incidents turned out to be DNS, fake-IP or blocklist issues one layer below.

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

## Troubleshooting guides

[`docs/troubleshooting.md`](docs/troubleshooting.md) collects the failure
modes this tool was built to detect: blocklists eating service domains,
fake-IP range mismatches between two routers, panels regenerating configs
and dropping hand-written rules, and dual-gateway setups that break on
restart.

## Development

```bash
python3 -m unittest discover -s tests -v
```

Standard library only — no dependencies to audit, runs on a router, a NAS,
or any box with Python 3.10+.

## License

MIT
