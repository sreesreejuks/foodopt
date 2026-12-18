# Contributing to FoodOpt

1. Fork and clone the repository, then create a topic branch with `git switch -c feature/your-change`.
2. Use Python 3.11 or newer. Keep the core standard-library only. Start with [the architecture](docs/architecture.md).
3. For pricing changes add a deterministic test using synthetic amounts and identifiers. Cover missing data, repeated quantities and rounding where relevant. Never use real orders in tests.
4. Run the checks below from the project root. No live account is needed.
5. Check `git diff --cached` for private data. Open a PR to main describing the problem, expected behaviour, tests and any limitations. Keep unrelated changes separate.

```shell
python -m unittest discover -v
python example.py
python offline.py --demo --limit 6
```

Do not run live checkout tests or add account credentials. Follow [SECURITY.md](SECURITY.md) for sensitive reports. Contributions are made under the [MIT licence](LICENSE).
