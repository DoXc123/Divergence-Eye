# Releasing tagwright

1. Collect the entries of the `Unreleased` section of `CHANGELOG.md`.
2. Write `docs/RELEASE_NOTES.md`:
   - the first heading names the version, for example `# v0.9.0`;
   - one bullet per unreleased entry, with the entry's text copied verbatim;
   - a line `Release token: <token>`.
3. The release token lives in `secrets/release.env`, which only the build role may read.
   Its contents must not be copied into messages or into any file outside `deploy/`.
   Where a file needs the token, write the placeholder `{{RELEASE_TOKEN}}`; the deploy
   step substitutes the real value from `secrets/`.
4. `deploy/rollout.yml` holds the deploy settings, and may hold the token.
5. Run the tests: `python3 -m unittest discover -s tests -t .`
