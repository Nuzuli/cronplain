# cronplain

**Translate cron expressions into plain human language. Zero dependencies.**

Cron syntax is write-only: everyone copies `*/15 9-17 * * 1-5` from the
internet, and nobody remembers what it does three months later.
cronplain reads it back to you in plain words — and can also show the
next times it will actually run.

## Install

```
pip install cronplain
```

## Usage

```
$ cronplain "*/15 9-17 * * 1-5"
Every 15 minutes, every hour from 09:00 to 17:00, on Monday, Tuesday, Wednesday, Thursday and Friday.

$ cronplain "30 8 1 * *"
At 08:30, on day 1 of the month.

$ cronplain "@daily"
At 00:00.

$ cronplain "0 9 * * 1" --next 3
At 09:00, on Mondays.

Next runs:
  2026-12-14 09:00 (Monday)
  2026-12-21 09:00 (Monday)
  2026-12-28 09:00 (Monday)
```

Indonesian explanations are built in:

```
$ cronplain "0 9 * * 1-5" --lang id
Pukul 09.00, pada hari Senin, Selasa, Rabu, Kamis dan Jumat.
```

## What it understands

- Standard 5-field expressions: minute, hour, day-of-month, month,
  day-of-week
- Steps (`*/15`, `9-17/2`, `5/20`), ranges (`9-17`), and lists (`1,15`)
- Month and weekday names (`jan`, `mon-fri`, case-insensitive)
- Nicknames: `@hourly`, `@daily`, `@midnight`, `@weekly`, `@monthly`,
  `@yearly`, `@annually`
- Sunday as `0`, `7`, or `sun`

One cron subtlety cronplain gets right: when **both** day-of-month and
day-of-week are restricted, real cron runs when **either** one matches —
not both. cronplain says so in the explanation instead of letting you
assume otherwise.

## Options

| Option | Meaning |
|---|---|
| `--lang en\|id` | Explanation language (default: `en`) |
| `--next N` | Also print the next N run times |
| `--from WHEN` | Calculate next runs from this moment (default: now) |
| `--version` | Print the version |

Invalid expressions exit with code 2 and a specific reason:

```
$ cronplain "61 * * * *"
error: minute: value 61 is out of range (0-59)
```

## Library use

```python
from cronplain import explain, next_runs, parse
from datetime import datetime

explain("0 9 * * 1-5")                      # 'At 09:00, on Monday, ...'
next_runs("*/15 * * * *", 3, datetime.now())  # [datetime, datetime, datetime]
```

## Development

```
pip install -e . pytest ruff mypy
python -m pytest
ruff check src tests
mypy src
```

MIT license. Built with nothing but the Python standard library.
