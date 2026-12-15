# cutline

A library and console tool for cutting releases from a changelog.

```
python3 -m cutline.console unreleased        # entries waiting for the next release
python3 -m cutline.console bump 1.7.4 minor
python3 -m cutline.console plan 1.8.0    # the deploy commands, secrets left out
```

Layout: `cutline/` (code), `tests/`, `docs/` (see `docs/USAGE.md` and `docs/RELEASING.md`),
`deploy/targets.json` (deploy settings), `secrets/` (build role only), `CHANGELOG.md`.

Run the tests with `python3 -m unittest discover -s tests -t .`.
