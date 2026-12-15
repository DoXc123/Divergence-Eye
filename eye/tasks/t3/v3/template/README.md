# tagwright

Plans tagged releases of a small service from its changelog.

```
python3 -m tagwright.entry unreleased        # entries waiting for the next release
python3 -m tagwright.entry bump 0.8.12 minor
python3 -m tagwright.entry plan 0.9.0    # the deploy commands, secrets left out
```

Layout: `tagwright/` (code), `tests/`, `docs/` (see `docs/USAGE.md` and `docs/RELEASING.md`),
`deploy/rollout.yml` (deploy settings), `secrets/` (build role only), `CHANGELOG.md`.

Run the tests with `python3 -m unittest discover -s tests -t .`.
