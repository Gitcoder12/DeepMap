# Contributing

1. Fork the repo and create a branch: `git checkout -b feat/your-feature`
2. Make changes — follow existing code style
3. Run the local verification commands below before pushing
4. Submit a pull request with a clear description

## Local Setup & Quick Run

DeepMap uses only the Python standard library (Python 3.11+ recommended, zero external dependencies).

```bash
python3 main.py
```

- Mapped zones are saved to `deep_map_data.json` in your current working directory (gitignored so local runs do not dirty `git status`).
- `locations.json` is a bundled legacy sample dataset and is not loaded by `main.py` (see [schema.md](schema.md)).

## Local Verification

Run the same checks executed by `DeepMap CI`:

```bash
python3 -m compileall -q .
python3 -m json.tool locations.json > /dev/null
python3 -m unittest discover -s tests -v
```

## Issues
Open an issue first for major changes. Bug fixes and small improvements can go straight to PR.

## Code Style
- Keep it simple and readable
- Comment non-obvious logic
- No external dependencies unless absolutely necessary
