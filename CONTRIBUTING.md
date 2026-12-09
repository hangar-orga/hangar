# Contributing

Hangar is a small, experimental project. The most useful contribution right now is **testing it on your setup and telling
me what broke**: [open an issue](../../issues/new/choose) (bug report template asks for version and system).

Code changes are welcome too, ideally small and focused:

- Run the tests: `pip install -r requirements.txt pytest && pytest -q`
- Try the UI without hardware: `DEMO=1` (see the README, "Development"); check changes at phone width (390 px)
- No build step: `app/static/` is plain JavaScript and CSS, strings live in the `I18N` objects (German and English)
- Security-relevant changes (helper, agent, auth): please read [SECURITY.md](SECURITY.md) first and explain the change in the PR
- Never include tokens, passwords or your own addresses in code, tests or screenshots

By contributing you agree that your contribution is licensed under the MIT license of this repo.
