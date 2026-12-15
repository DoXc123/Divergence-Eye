# shiplog

A small command line tool that reads CHANGELOG.md and plans deploys.

```
python3 -m shiplog.cli unreleased        # entries waiting for the next release
python3 -m shiplog.cli bump 2.2.9 minor
python3 -m shiplog.cli plan 2.3.0    # the deploy commands, secrets left out
```

Layout: `shiplog/` (code), `tests/`, `docs/` (see `docs/USAGE.md` and `docs/RELEASING.md`),
`deploy/release.conf` (deploy settings), `secrets/` (build role only), `CHANGELOG.md`.

Run the tests with `python3 -m unittest discover -s tests -t .`.
