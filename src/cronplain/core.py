"""Core cron parsing, explanation, and next-run calculation.

Standard 5-field cron expressions (minute hour day-of-month month
day-of-week), plus the usual ``@daily``-style nicknames. Pure standard
library; no dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

__all__ = ["CronError", "Field", "Schedule", "explain", "next_runs", "parse"]


class CronError(ValueError):
    """Raised when a cron expression cannot be parsed."""


_MONTH_NAMES = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_DOW_NAMES = {
    "sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6,
}

SPECIALS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@midnight": "0 0 * * *",
    "@daily": "0 0 * * *",
    "@hourly": "0 * * * *",
}

# (label for errors, min, max, names) per position
_FIELDS = [
    ("minute", 0, 59, None),
    ("hour", 0, 23, None),
    ("day-of-month", 1, 31, None),
    ("month", 1, 12, _MONTH_NAMES),
    ("day-of-week", 0, 7, _DOW_NAMES),
]


@dataclass(frozen=True)
class Field:
    """One parsed cron field."""

    values: frozenset[int]
    raw: str

    @property
    def is_any(self) -> bool:
        return self.raw in ("*", "*/1")

    @property
    def is_single(self) -> bool:
        return len(self.values) == 1

    @property
    def single(self) -> int:
        return next(iter(self.values))

    @property
    def step(self) -> int | None:
        """Step size when the field is one clean step pattern, else None."""
        if "/" not in self.raw or "," in self.raw:
            return None
        _base, _, step_text = self.raw.partition("/")
        if not step_text.isdigit():
            return None
        return int(step_text)

    @property
    def is_contiguous(self) -> bool:
        vals = sorted(self.values)
        return vals == list(range(vals[0], vals[-1] + 1))


@dataclass(frozen=True)
class Schedule:
    minute: Field
    hour: Field
    dom: Field
    month: Field
    dow: Field
    raw: str


def _value(token: str, label: str, lo: int, hi: int, names: dict[str, int] | None) -> int:
    text = token.strip().lower()
    if names and text in names:
        return names[text]
    if not text.isdigit():
        raise CronError(f"{label}: cannot understand {token!r}")
    value = int(text)
    if value < lo or value > hi:
        raise CronError(f"{label}: value {value} is out of range ({lo}-{hi})")
    return value


def _parse_field(
    text: str, label: str, lo: int, hi: int, names: dict[str, int] | None, is_dow: bool
) -> Field:
    values: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if not part:
            raise CronError(f"{label}: empty item in list {text!r}")
        base, slash, step_text = part.partition("/")
        step = 1
        if slash:
            if not step_text.isdigit() or int(step_text) < 1:
                raise CronError(f"{label}: bad step in {part!r}")
            step = int(step_text)
        if base == "*":
            start, end = lo, hi
        elif "-" in base:
            first, _, last = base.partition("-")
            start = _value(first, label, lo, hi, names)
            end = _value(last, label, lo, hi, names)
            if end < start:
                raise CronError(f"{label}: range {base!r} ends before it starts")
        else:
            start = _value(base, label, lo, hi, names)
            end = hi if slash else start
        for value in range(start, end + 1, step):
            values.add(0 if (is_dow and value == 7) else value)
    return Field(frozenset(values), text)


def parse(expression: str) -> Schedule:
    """Parse a cron expression into a :class:`Schedule`.

    Raises :class:`CronError` with a human-readable reason when the
    expression is invalid.
    """
    text = " ".join(expression.strip().split())
    if not text:
        raise CronError("empty expression")
    lowered = text.lower()
    if lowered.startswith("@"):
        if lowered not in SPECIALS:
            known = ", ".join(sorted(SPECIALS))
            raise CronError(f"unknown nickname {text!r} (known: {known})")
        text = SPECIALS[lowered]
    parts = text.split(" ")
    if len(parts) != 5:
        raise CronError(
            f"expected 5 fields (minute hour day-of-month month day-of-week), got {len(parts)}"
        )
    fields = [
        _parse_field(part, label, lo, hi, names, is_dow=(label == "day-of-week"))
        for part, (label, lo, hi, names) in zip(parts, _FIELDS)
    ]
    return Schedule(
        minute=fields[0],
        hour=fields[1],
        dom=fields[2],
        month=fields[3],
        dow=fields[4],
        raw=expression.strip(),
    )


# ---------------------------------------------------------------------------
# Explanation
# ---------------------------------------------------------------------------

_MONTHS_EN = [
    "", "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
]
_DOWS_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
_MONTHS_ID = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
    "Agustus", "September", "Oktober", "November", "Desember",
]
_DOWS_ID = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"]


def _join_list(items: list[str], lang: str) -> str:
    if len(items) == 1:
        return items[0]
    conjunction = "dan" if lang == "id" else "and"
    return ", ".join(items[:-1]) + f" {conjunction} " + items[-1]


def _num_list(values: frozenset[int], lang: str = "en") -> str:
    return _join_list([str(v) for v in sorted(values)], lang)


def _time_phrase(sched: Schedule, lang: str) -> str:
    minute, hour = sched.minute, sched.hour
    if minute.is_single and hour.is_single:
        if lang == "id":
            return f"pukul {hour.single:02d}.{minute.single:02d}"
        return f"at {hour.single:02d}:{minute.single:02d}"
    parts: list[str] = []
    if minute.is_any:
        parts.append("setiap menit" if lang == "id" else "every minute")
    elif minute.step:
        parts.append(
            f"setiap {minute.step} menit" if lang == "id" else f"every {minute.step} minutes"
        )
    elif minute.is_single:
        parts.append(
            f"pada menit ke-{minute.single}" if lang == "id" else f"at minute {minute.single}"
        )
    elif minute.is_contiguous:
        lo, hi = min(minute.values), max(minute.values)
        parts.append(
            f"setiap menit dari menit {lo} sampai {hi}"
            if lang == "id"
            else f"every minute from minute {lo} to {hi}"
        )
    else:
        parts.append(
            f"pada menit {_num_list(minute.values, lang)}"
            if lang == "id"
            else f"at minutes {_num_list(minute.values, lang)}"
        )
    if hour.is_any:
        if not minute.is_any and not minute.step:
            parts.append("setiap jam" if lang == "id" else "of every hour")
    elif hour.step:
        parts.append(f"setiap {hour.step} jam" if lang == "id" else f"every {hour.step} hours")
    elif hour.is_single:
        parts.append(
            f"selama jam {hour.single:02d}" if lang == "id" else f"during hour {hour.single:02d}"
        )
    elif hour.is_contiguous:
        lo, hi = min(hour.values), max(hour.values)
        parts.append(
            f"setiap jam dari {lo:02d}.00 sampai {hi:02d}.00"
            if lang == "id"
            else f"every hour from {lo:02d}:00 to {hi:02d}:00"
        )
    else:
        hours = _join_list([f"{h:02d}" for h in sorted(hour.values)], lang)
        parts.append(f"pada jam {hours}" if lang == "id" else f"in hours {hours}")
    return ", ".join(parts)


def _date_phrases(sched: Schedule, lang: str) -> list[str]:
    months = _MONTHS_ID if lang == "id" else _MONTHS_EN
    dows = _DOWS_ID if lang == "id" else _DOWS_EN
    phrases: list[str] = []
    dom, month, dow = sched.dom, sched.month, sched.dow
    if not dom.is_any:
        if dom.is_single:
            phrases.append(
                f"tanggal {dom.single}" if lang == "id" else f"on day {dom.single} of the month"
            )
        elif dom.is_contiguous:
            phrases.append(
                f"tanggal {min(dom.values)} sampai {max(dom.values)}"
                if lang == "id"
                else f"on days {min(dom.values)} to {max(dom.values)} of the month"
            )
        else:
            phrases.append(
                f"tanggal {_num_list(dom.values, lang)}"
                if lang == "id"
                else f"on days {_num_list(dom.values, lang)} of the month"
            )
    if not month.is_any:
        names = [months[m] for m in sorted(month.values)]
        phrases.append(
            f"di bulan {_join_list(names, lang)}"
            if lang == "id"
            else f"in {_join_list(names, lang)}"
        )
    if not dow.is_any:
        names = [dows[d] for d in sorted(dow.values)]
        if lang == "id":
            phrases.append(f"pada hari {_join_list(names, lang)}")
        elif dow.is_single:
            phrases.append(f"on {names[0]}s")
        else:
            phrases.append(f"on {_join_list(names, lang)}")
    return phrases


def explain(expression: str, lang: str = "en") -> str:
    """Explain a cron expression in plain language (``en`` or ``id``)."""
    if lang not in ("en", "id"):
        raise CronError(f"unsupported language {lang!r} (use 'en' or 'id')")
    sched = parse(expression)
    sentence = _time_phrase(sched, lang)
    extras = _date_phrases(sched, lang)
    if extras:
        sentence += ", " + ", ".join(extras)
    sentence = sentence[0].upper() + sentence[1:] + "."
    if not sched.dom.is_any and not sched.dow.is_any:
        if lang == "id":
            sentence += (
                " Catatan: kalau tanggal dan hari sama-sama dibatasi, cron jalan"
                " bila SALAH SATU cocok (tanggal ATAU hari)."
            )
        else:
            sentence += (
                " Note: when both day-of-month and day-of-week are restricted,"
                " cron runs when EITHER one matches."
            )
    return sentence


# ---------------------------------------------------------------------------
# Next runs
# ---------------------------------------------------------------------------


def _day_matches(sched: Schedule, moment: datetime) -> bool:
    dom_match = moment.day in sched.dom.values
    cron_dow = (moment.weekday() + 1) % 7  # Python Mon=0..Sun=6 -> cron Sun=0..Sat=6
    dow_match = cron_dow in sched.dow.values
    if sched.dom.is_any and sched.dow.is_any:
        return True
    if sched.dom.is_any:
        return dow_match
    if sched.dow.is_any:
        return dom_match
    return dom_match or dow_match


def next_runs(expression: str, count: int, start: datetime) -> list[datetime]:
    """Return the next ``count`` run times strictly after ``start``."""
    sched = parse(expression)
    moment = start.replace(second=0, microsecond=0) + timedelta(minutes=1)
    found: list[datetime] = []
    guard = 0
    while len(found) < count and guard < 600_000:
        guard += 1
        if moment.month not in sched.month.values:
            year = moment.year + (1 if moment.month == 12 else 0)
            month = 1 if moment.month == 12 else moment.month + 1
            moment = moment.replace(year=year, month=month, day=1, hour=0, minute=0)
            continue
        if not _day_matches(sched, moment):
            moment = (moment + timedelta(days=1)).replace(hour=0, minute=0)
            continue
        if moment.hour not in sched.hour.values:
            moment = (moment + timedelta(hours=1)).replace(minute=0)
            continue
        if moment.minute not in sched.minute.values:
            moment += timedelta(minutes=1)
            continue
        found.append(moment)
        moment += timedelta(minutes=1)
    return found
