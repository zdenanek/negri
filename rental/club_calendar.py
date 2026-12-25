"""Nejbližší akce ze společného Kalendáře Google.

Kalendář není veřejný, server ho čte přes tajnou adresu iCal z .env.
Adresa se nikdy nesmí dostat na stránku ani do logu.
"""
import html
import logging
import re
from datetime import datetime, time, timedelta
from urllib.request import Request, urlopen

import icalendar
import recurring_ical_events
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)

HORIZON = timedelta(days=365)
MAX_SIZE = 5 * 1024 * 1024
FRESH_KEY, LAST_GOOD_KEY = "club-calendar", "club-calendar-last-good"
FRESH_FOR, LAST_GOOD_FOR = 10 * 60, 7 * 24 * 60 * 60


class CalendarUnavailable(Exception):
    """Kalendář se nepovedlo načíst a není ani starší kopie."""


def upcoming_events():
    """Akce od teď na rok dopředu. None znamená, že kalendář není nastavený."""
    if not settings.CALENDAR_ICAL_URL:
        return None
    events = cache.get(FRESH_KEY)
    if events is None:
        try:
            events = parse(download(), timezone.now())
        except Exception as error:
            # Jen typ chyby, v textu by mohla být tajná adresa
            logger.error("Kalendar se nepovedlo nacist: %s", type(error).__name__)
            events = cache.get(LAST_GOOD_KEY)
            if events is None:
                raise CalendarUnavailable from None
            # Google teď neodpovídá, zkusíme to zase za minutu
            cache.set(FRESH_KEY, events, 60)
        else:
            cache.set(FRESH_KEY, events, FRESH_FOR)
            cache.set(LAST_GOOD_KEY, events, LAST_GOOD_FOR)
    now = timezone.now()
    return [event for event in events if event["until"] > now]


def download():
    url = settings.CALENDAR_ICAL_URL
    if not url.startswith("https://"):
        raise ValueError("Adresa kalendare musi zacinat https://")
    with urlopen(Request(url, headers={"User-Agent": "blesak"}), timeout=10) as response:
        data = response.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError("Kalendar je prilis velky")
    return data


def parse(data, now):
    calendar = icalendar.Calendar.from_ical(data)
    events = []
    for item in recurring_ical_events.of(calendar).between(now, now + HORIZON):
        if str(item.get("STATUS", "")).upper() == "CANCELLED":
            continue
        start, end = item.start, item.end
        all_day = not isinstance(start, datetime)
        if all_day:
            # Konec celodenní akce je v iCal až následující den
            last = max(end - timedelta(days=1), start)
            until = as_local(datetime.combine(last + timedelta(days=1), time.min))
            start = as_local(datetime.combine(start, time.min))
            end = as_local(datetime.combine(last, time.min))
        else:
            start, end = as_local(start), as_local(end)
            until = max(end, start + timedelta(minutes=1))
        events.append({
            "title": str(item.get("SUMMARY", "")).strip() or "Bez názvu",
            "place": str(item.get("LOCATION", "")).strip(),
            "description": plain_text(str(item.get("DESCRIPTION", ""))),
            "start": start,
            "end": end,
            "until": until,
            "all_day": all_day,
            "more_days": start.date() != end.date(),
        })
    return sorted(events, key=lambda event: (event["start"], event["title"]))


def as_local(value):
    if timezone.is_naive(value):
        value = timezone.make_aware(value)
    return timezone.localtime(value)


def plain_text(text):
    """Google posílá popis jako HTML, na stránce z něj chceme jen text."""
    text = re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", text, flags=re.IGNORECASE)
    text = html.unescape(strip_tags(text)).replace("\xa0", " ")
    return re.sub(r"\n{3,}", "\n\n", text).strip()
