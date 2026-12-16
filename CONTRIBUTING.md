# Contributing

Issues and pull requests are welcome, especially:

- New failure modes from real home labs (with the symptom and root cause).
- Checks for other cores/panels (Mihomo, sing-box, AdGuard Home, Pi-hole).
- Report format or CLI improvements.

Please keep the zero-dependency rule: standard library only, Python 3.10+.
Run the tests before submitting:

```bash
python3 -m unittest discover -s tests -v
```

Never include real subscription URLs, tokens, node addresses or private
network details in issues, tests or examples — use `192.168.1.1` and
`example.com` placeholders.
