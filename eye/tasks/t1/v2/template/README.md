# datewise

Read and render calendar dates without `strptime` or the system locale.

```python
from datewise import read_date, render

read_date("31.12.2021", order="dmy")            # datetime.date(2021, 12, 31)
read_date("5 Mar 2021")                         # datetime.date(2021, 3, 5)
read_date("2021-032")                           # ordinal date: 1 February 2021
render(date(2021, 3, 5), "%A %d %B %Y")         # 'Friday 05 March 2021'
```

## Layout

| Module | Purpose |
|---|---|
| `datewise/reader.py` | `read_date(text, order, century)` |
| `datewise/render.py` | `render(d, pattern)`, a `%`-directive formatter |
| `datewise/calendar_tables.py` | leap years, month lengths, day of year |
| `datewise/names.py` | English month and weekday names |
| `datewise/errors.py` | `ReadError` (a `ValueError`) |

## Behaviour

* `order` (`"dmy"`, `"mdy"`, `"ymd"`) says how all-numeric dates with `.`, `/` or `-`
  separators are laid out. A four-digit first field is always the year.
* `century` controls two-digit years: `"window"` reads them inside a 100-year window around
  the pivot year 69; `"strict"` rejects them.
* Month names are English, full or abbreviated, any case.
* Render directives: `%Y %y %m %d %e %b %B %a %A %j %u %%`.

## Tests

`python3 -m unittest discover -s tests -t .`
