# Long-term maintenance loop

The goal is boring: problems surface as one-line changes, fixes are
verified on a real client, and every incident becomes a check.

## Daily (automated)

Run the full check with history, alert only on change:

```bash
homelab-network-doctor --config config.json --history history.jsonl
```

Exit code is 1 when any check fails. The history diff prints
`NEW FAILURE` / `recovered` lines; identical green output stays quiet.

Cron example (08:30 daily, log kept):

```cron
30 8 * * *  cd /opt/homelab-network-doctor && PYTHONPATH=src python3 -m homelab_network_doctor --config config.json --history history.jsonl >> doctor.log 2>&1
```

systemd examples live in [`examples/systemd/`](../examples/systemd/).

## Guardian (automated, every few minutes)

If a panel regenerates your core config, keep the ad-blocking layers
self-healing:

```cron
*/2 * * * *  homelab-network-doctor guardian \
  --config-file /opt/open-box/etc/config.json \
  --rule-set adblock=/opt/open-box/etc/adblock.srs \
  --rule-set geosite-category-ads-all=/opt/open-box/etc/geosite-category-ads-all.srs
```

After a guardian change: validate with the core (`sing-box check`),
restart it, then re-run the doctor and confirm an ad domain is blocked.

## Before installing any service

```bash
homelab-network-doctor preflight --dns 192.168.1.1 \
  --domain api.example.com --domain cdn.example.com
```

Blocked means allowlist that single domain first. Fake-IP means give the
service real DNS if it does server-side requests.

## Weekly (5 minutes, human)

- Skim the week's history diffs; any flapping check gets investigated.
- Confirm both gateway chains pass (`chains` command) and test one real
  client on each chain.
- Check panel/core updates are available; read notes for port, path or
  config-generation changes before upgrading.

## Monthly (30 minutes, human)

- **Rehearse recovery:** remove the ad-blocking layers in a copy of the
  config, run the guardian, confirm it restores and reports. A guardian
  that has never fired is a guardian that does not work.
- Review blocklist allowlist entries; remove ones no longer needed.
- Prune config backups (keep the last ~20).
- Rotate anything that looks like a credential in configs you share.

## When something breaks

1. Note the symptom; run `diagnose <symptom> --config config.json`.
2. Read evidence first, cause second, action third. Change **one** thing.
3. Back up before the change; read the config back after it.
4. Verify on a real client on the affected chain — dashboard green is
   not proof.
5. Log the incident in `docs/incidents.md` format and, if possible, add
   a check so it can never surprise you twice.

## Change discipline

- Source files are edited; generated files are not.
- Specific routing rules before broad ones; a domain belongs to its own
  policy group and must not be intercepted by a wider rule.
- Address-sensitive services pin to one country and stay there.
- Every port has a recorded owner.
- No real IPs, nodes, tokens or subscription URLs in git — placeholders
  in examples, real values only in your local config.
