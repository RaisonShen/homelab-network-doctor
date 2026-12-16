# Architecture

```text
                 ┌────────────────────────────────────────────┐
                 │            homelab-network-doctor          │
                 │                                            │
  config.json ──►│  checks    DNS / TCP / HTTP per target     │
                 │  chains    gateway+DNS consistency         │
                 │  preflight install-time domain safety      │
                 │  diagnose  symptom -> evidence/cause/action│
                 │  history   JSONL runs, change-only diffs   │
                 │  guardian  idempotent config self-healing  │
                 └────────────────────────────────────────────┘
                        │ read-only            │ opt-in write
                        ▼                      ▼
              routers / AdGuard / NAS    sing-box config.json
              (queries only)             (backup + atomic replace)
```

## Principles

1. **Zero dependencies.** Standard library only, Python 3.10+. The DNS
   client is hand-rolled because the point is asking a *specific* server,
   not the OS resolver.
2. **Read-only by default.** Only `guardian` writes, and only when you
   run it without `--dry-run`. It backs up first and replaces atomically.
3. **Evidence before verdict.** Reports state what was observed;
   diagnosis separates evidence, likely cause and suggested action.
4. **Change-only alerting.** History diffs surface new failures and
   recoveries; steady green stays silent.
5. **Desensitised by construction.** Examples use placeholder addresses.
   Real topology lives in your local `config.json`, never in the repo.
6. **Idempotent repair.** The guardian can run every two minutes forever;
   on a healthy config it changes nothing and says so.

## Modules

| Module | Job |
| --- | --- |
| `dns.py` | Minimal DNS A-record client + answer classification |
| `checks.py` | DNS/TCP/HTTP checks with human explanations |
| `chains.py` | Gateway-chain (gateway + its DNS) consistency |
| `preflight.py` | Pre-install domain safety vs your blocklist |
| `guardian.py` | Re-apply ad-blocking layers after panel deploys |
| `history.py` | Append runs, diff against previous |
| `diagnose.py` | Symptom-first evidence/cause/action |
| `report.py` | Text / Markdown / JSON rendering |
| `cli.py` | Command line wiring |
