# Changelog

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
