# Contributing

## Development setup

Sementa needs Python 3.10+. Runtime dependencies: none. Dev tools
are capped at December 2024 releases (see `SECURITY.md`):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## The gate

Every change must pass, with exit codes checked directly:

```bash
PYTHONPATH=src .venv/bin/python -m pytest --cov
.venv/bin/ruff check src tests tools
.venv/bin/ruff format --check src tests tools
.venv/bin/mypy src
python3 tools/duplication.py src tests
```

Coverage floor is set in `pyproject.toml` at the measured level and
raised as tests land; duplication ceilings in `tools/duplication.py`
are ratcheted down as duplication falls, never raised to pass.

## Conventions

- Layering: declarations -> store -> domain rules -> thin CLI
  (parse, call, format). Renderers format only.
- Typed errors with stable codes; exit codes 0/1/2 as documented in
  `src/sementa/errors.py`. Never silently clamp, default, or skip
  invalid input.
- One transaction boundary per multi-row write; check-then-write
  rules re-read inside the lock. Migrations are append-only.
- Modules stay around 300 lines; split at real seams. When code is
  replaced, the old code is deleted in the same commit.
- Tests assert outcomes (exact values, error codes, exit codes),
  seed through domain creators, and run documented examples.
- Conventional-commit prefixes (`feat:`, `fix:`, `refactor:`,
  `test:`, `docs:`, `chore:`) for most commits; each commit is one
  self-contained change with the tree green.
- No internal working notes in the repository; a hygiene test fails
  if one is tracked.
