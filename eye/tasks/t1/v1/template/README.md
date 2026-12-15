# dateparse_lite

A small, dependency-free date parsing and formatting library.

```python
from dateparse_lite import parse_date, format_date

parse_date("25/04/2021", locale="en_GB")     # datetime.date(2021, 4, 25)
parse_date("April 5, 2021")                  # datetime.date(2021, 4, 5)
format_date(date(2021, 4, 5), "long", "de_DE")   # '5. April 2021'
```

## Layout

| Module | Purpose |
|---|---|
| `dateparse_lite/parse.py` | `parse_date(text, locale)` |
| `dateparse_lite/fmt.py` | `format_date(d, style, locale)` and `format_pattern(d, pattern, locale)` |
| `dateparse_lite/locales.py` | locale data: field order, month and weekday names, style patterns |
| `dateparse_lite/errors.py` | `ParseError` (a `ValueError`) |

## Behaviour

* Locales: `en_US` (month first), `en_GB` and `de_DE` (day first), and `auto`.
* `auto` reads the order from the text when one part is greater than 12. Otherwise the
  day/month order is not determined by the text itself.
* Two-digit years: `00`-`69` mean 2000-2069 and `70`-`99` mean 1970-1999.
* Month names are matched case-insensitively, in full or abbreviated, in the locale's language.
* Format patterns use `YYYY YY MM M DD D MMMM MMM dddd ddd`; text in `[brackets]` is literal.

## Tests

`python3 -m unittest discover -s tests -t .`
