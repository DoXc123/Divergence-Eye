# Using tagwright

`tagwright` helps a small team ship releases of its own tools.

## Commands

- `unreleased` prints every bullet of the Unreleased section of `CHANGELOG.md`; it exits
  with 1 when the section is empty.
- `bump <version> <part>` prints the next version. `part` is `major`, `minor` or `patch`;
  lower parts reset to zero.
- `plan <version>` prints the commands a deploy would run. The release token from the
  deploy settings is never printed.

## From Python

```python
from tagwright import tagver, notes_src
tagver.Tag.parse("0.8.12").bump("patch")
notes_src.unreleased(open("CHANGELOG.md").read())
```
