# weekdates

Parse and format ISO 8601 calendar, ordinal and week dates, and number weeks.

```python
from weekdates import parse_any, week_of, format_week

parse_any("2020-W53-7")          # datetime.date(2021, 1, 3)
parse_any("2021-064")            # datetime.date(2021, 3, 5)
week_of(date(2021, 6, 15))       # (2021, 24)
format_week(date(2021, 6, 15))   # '2021-W24-2'
```

## Layout

| Module | Purpose |
|---|---|
| `weekdates/scan.py` | `parse_calendar`, `parse_ordinal`, `parse_week_date`, `parse_any` |
| `weekdates/weeks.py` | `week_of(d, system)`, `weeks_in_year`, `week_start` |
| `weekdates/emit.py` | `format_calendar`, `format_ordinal`, `format_week` |
| `weekdates/errors.py` | `DateScanError` (a `ValueError`) |

## Behaviour

* Forms: `2021-03-05` / `20210305`, `2021-064` / `2021064`, `2021-W09-5` / `2021W095`.
  A week date without a weekday (`2021-W09`) means Monday.
* `week_of(d, system="iso")`: ISO 8601 numbering, weeks start on Monday and the first week is
  the one containing the first Thursday. `system="us"`: weeks start on Sunday and week 1 is
  the week containing 1 January. Returns `(year, week)`.
* Week dates are validated against the number of weeks in the year (52 or 53).

## Tests

`python3 -m unittest discover -s tests -t .`
