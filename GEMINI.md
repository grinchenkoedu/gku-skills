# gku-skills — notes for Antigravity

See [CLAUDE.md](CLAUDE.md) for the full repository rules, eval suites, and conventions.

## Antigravity-specific commands

- **Rebuild native Antigravity plugin from `plugins/gku/`**: `python3 scripts/build-agy.py`
- **Verify `agy-plugins/gku/` is up to date**: `python3 scripts/build-agy.py --check`
- **Validate native Antigravity plugin**: `agy plugin validate agy-plugins/gku --strict`
- **Run all eval suites**: `bash evals/run-all.sh`

Edit canonical skills under `plugins/gku/` and regenerate `agy-plugins/gku/` with
`python3 scripts/build-agy.py` — never hand-edit generated files in `agy-plugins/gku/` alone.
