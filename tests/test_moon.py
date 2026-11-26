from datetime import datetime, timedelta, timezone

import pytest

import moon


@pytest.mark.parametrize("expected, phase", [
    (datetime(2025, 1, 13, 22, 27, tzinfo=timezone.utc), "full"),
    (datetime(2025, 1, 29, 12, 36, tzinfo=timezone.utc), "new"),
    (datetime(2024, 4, 8, 18, 21, tzinfo=timezone.utc), "new"),
])
def test_phase_times_match_published(expected, phase):
    events = moon._events_around(expected)
    actual = min((e for p, e in events if p == phase), key=lambda e: abs(e - expected))
    assert abs(actual - expected) < timedelta(minutes=2)


def test_today_full_moon_shows_local_time():
    now = datetime(2025, 1, 13, 22, 10, tzinfo=timezone.utc)  # Jan 14 00:10 local
    assert moon.format_moon_line("ru", now=now, tz_offset=2) == "🌕 Полнолуние сегодня в 00:27"


def test_full_moon_passed_earlier_today_still_shown():
    now = datetime(2025, 1, 13, 23, 30, tzinfo=timezone.utc)
    assert moon.format_moon_line("en", now=now, tz_offset=0) == "🌕 Full moon today at 22:27"


def test_days_to_nearest_full_moon():
    now = datetime(2025, 1, 8, 12, 0, tzinfo=timezone.utc)
    assert moon.format_moon_line("ru", now=now, tz_offset=1) == "🌔 До полнолуния 5 дн."


def test_days_to_nearest_new_moon():
    now = datetime(2025, 1, 26, 12, 0, tzinfo=timezone.utc)
    assert moon.format_moon_line("en", now=now, tz_offset=0) == "🌘 New moon in 3 days"


def test_timezone_shifts_today():
    # New moon 2025-01-29 12:36 UTC is on Jan 30 local at UTC+12
    now = datetime(2025, 1, 29, 13, 0, tzinfo=timezone.utc)
    assert moon.format_moon_line("en", now=now, tz_offset=12) == "🌑 New moon today at 00:36"
