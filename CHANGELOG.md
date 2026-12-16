# Changelog

## 0.2.0 — 2026-12-17

The closed-loop release: from a one-shot checker to build → break → fix →
maintain.

- `preflight` command: verify a service's domains against your
  ad-blocking DNS before installing; suggests single-domain allowlists.
- `chains` command: validate multi-router gateway chains (gateway + its
  DNS + fake-IP range consistency).
- `guardian` command: idempotently re-apply ad-blocking rule-sets and
  REJECT rules after panel deploys; dry-run, backup, atomic write, loud
  failure on missing rule files.
- `diagnose <symptom>`: evidence → likely cause → suggested action for
  internet-down, one-site, ads-back, one-chain and service-install.
- `--history` JSONL run history with change-only diffs (new failures,
  recoveries) for daily cron/systemd use.
- Docs: from-zero-to-closed-loop journey (English + detailed Chinese),
  11-incident log, maintenance guide with cron/systemd examples,
  architecture overview.
- Test suite grows from 19 to 32 tests.

## 0.1.0 — 2026-12-17

- First public release.
- Hand-rolled DNS A-record client (standard library only) that queries a
  specific server directly.
- Detects ad-blocking interception (`0.0.0.0` answers) for normal domains
  and confirms expected blocking for ad/tracker domains.
- Flags fake-IP answers (`198.18.0.0/15` by default, configurable).
- TCP and HTTP reachability checks.
- Text, Markdown and JSON reports; exit code 1 on any failure for cron use.
- Troubleshooting guide covering blocklist, fake-IP, panel-regeneration
  and dual-gateway failure modes.
