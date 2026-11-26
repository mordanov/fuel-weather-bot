"""
Moon phase helper: nearest new/full moon, computed locally
(Jean Meeus, "Astronomical Algorithms", ch. 49; accuracy ~1 minute).
"""

import math
from datetime import datetime, timedelta, timezone

from i18n import t

_DELTA_T = timedelta(seconds=70)  # TT − UTC, good enough for the 2020s–2030s
_JD_UNIX_EPOCH = 2440587.5

_NEW_TERMS = (-0.40720, 0.17241, 0.01608, 0.01039, 0.00739, -0.00514, 0.00208)
_FULL_TERMS = (-0.40614, 0.17302, 0.01614, 0.01043, 0.00734, -0.00515, 0.00209)

_PLANETARY = (
    (299.77, 0.107408, 0.000325), (251.88, 0.016321, 0.000165),
    (251.83, 26.651886, 0.000164), (349.42, 36.412478, 0.000126),
    (84.66, 18.206239, 0.000110), (141.74, 53.303771, 0.000062),
    (207.14, 2.453732, 0.000060), (154.84, 7.306860, 0.000056),
    (34.52, 27.261239, 0.000047), (207.19, 0.121824, 0.000042),
    (291.34, 1.844379, 0.000040), (161.72, 24.198154, 0.000037),
    (239.56, 25.513099, 0.000035), (331.55, 3.592518, 0.000023),
)


def _phase_time(k: float) -> datetime:
    """UTC time of the new (integer k) or full (k + 0.5) moon."""
    T = k / 1236.85
    jde = (2451550.09766 + 29.530588861 * k + 0.00015437 * T**2
           - 0.000000150 * T**3 + 0.00000000073 * T**4)
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    rad = math.radians
    M = rad(2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3)
    Mp = rad(201.5643 + 385.81693528 * k + 0.0107582 * T**2 + 0.00001238 * T**3
             - 0.000000058 * T**4)
    F = rad(160.7108 + 390.67050284 * k - 0.0016118 * T**2 - 0.00000227 * T**3
            + 0.000000011 * T**4)
    Om = rad(124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3)

    c = _FULL_TERMS if k % 1 else _NEW_TERMS
    sin = math.sin
    corr = (
        c[0] * sin(Mp) + c[1] * E * sin(M) + c[2] * sin(2 * Mp) + c[3] * sin(2 * F)
        + c[4] * E * sin(Mp - M) + c[5] * E * sin(Mp + M) + c[6] * E * E * sin(2 * M)
        - 0.00111 * sin(Mp - 2 * F) - 0.00057 * sin(Mp + 2 * F)
        + 0.00056 * E * sin(2 * Mp + M) - 0.00042 * sin(3 * Mp)
        + 0.00042 * E * sin(M + 2 * F) + 0.00038 * E * sin(M - 2 * F)
        - 0.00024 * E * sin(2 * Mp - M) - 0.00017 * sin(Om)
        - 0.00007 * sin(Mp + 2 * M) + 0.00004 * sin(2 * Mp - 2 * F)
        + 0.00004 * sin(3 * M) + 0.00003 * sin(Mp + M - 2 * F)
        + 0.00003 * sin(2 * Mp + 2 * F) - 0.00003 * sin(Mp + M + 2 * F)
        + 0.00003 * sin(Mp - M + 2 * F) - 0.00002 * sin(Mp - M - 2 * F)
        - 0.00002 * sin(3 * Mp + M) + 0.00002 * sin(4 * Mp)
    )
    corr += sum(
        amp * sin(rad(a0 + a1 * k - (0.009173 * T**2 if i == 0 else 0)))
        for i, (a0, a1, amp) in enumerate(_PLANETARY)
    )
    jde += corr
    utc = datetime.fromtimestamp((jde - _JD_UNIX_EPOCH) * 86400, tz=timezone.utc)
    return utc - _DELTA_T


def _events_around(now: datetime) -> list[tuple[str, datetime]]:
    """New/full moons from ~1 month before to ~2 months after `now`."""
    years = (now - datetime(2000, 1, 6, tzinfo=timezone.utc)).days / 365.25
    k0 = math.floor(years * 12.3685)
    events = []
    for k in range(k0 - 1, k0 + 3):
        events.append(("new", _phase_time(k)))
        events.append(("full", _phase_time(k + 0.5)))
    return sorted(events, key=lambda e: e[1])


def format_moon_line(lang: str, now: datetime | None = None, tz_offset: int = 0) -> str:
    now = now or datetime.now(timezone.utc)
    tz = timezone(timedelta(hours=tz_offset))
    today = now.astimezone(tz).date()
    events = _events_around(now)

    for phase, when in events:
        local = when.astimezone(tz)
        if local.date() == today:
            rounded = local + timedelta(seconds=30)
            return t(lang, f"moon_{phase}_today", time=rounded.strftime("%H:%M"))

    phase, when = next((p, w) for p, w in events if w > now)
    days = (when.astimezone(tz).date() - today).days
    return t(lang, f"moon_{phase}_in", days=days)
