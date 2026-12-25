from datetime import datetime
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from . import club_calendar

SECRET = "https://calendar.google.com/calendar/ical/x/private-TAJNE/basic.ics"

ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//test//CS
X-WR-TIMEZONE:Europe/Prague
BEGIN:VEVENT
UID:minula
DTSTART:20270101T080000Z
DTEND:20270101T090000Z
SUMMARY:Minulá akce
END:VEVENT
BEGIN:VEVENT
UID:beskydy
DTSTART;VALUE=DATE:20270430
DTEND;VALUE=DATE:20270503
SUMMARY:Beskydy
LOCATION:Ostravice & okolí
DESCRIPTION:Sraz <b>v 9</b><br>Mapa: https://mapy.cz/x <script>alert(1)</script>
END:VEVENT
BEGIN:VEVENT
UID:zrusena
DTSTART:20270201T080000Z
DTEND:20270201T090000Z
STATUS:CANCELLED
SUMMARY:Zrušená akce
END:VEVENT
BEGIN:VEVENT
UID:leto
DTSTART:20270701T160000Z
DTEND:20270701T180000Z
SUMMARY:Letní vyjížďka
END:VEVENT
BEGIN:VEVENT
UID:ctvrtky
DTSTART;TZID=Europe/Prague:20270107T180000
DTEND;TZID=Europe/Prague:20270107T200000
RRULE:FREQ=WEEKLY;COUNT=4
EXDATE;TZID=Europe/Prague:20270121T180000
SUMMARY:Čtvrteční kolečko
END:VEVENT
BEGIN:VEVENT
UID:ctvrtky
RECURRENCE-ID;TZID=Europe/Prague:20270114T180000
DTSTART;TZID=Europe/Prague:20270115T190000
DTEND;TZID=Europe/Prague:20270115T200000
SUMMARY:Přesunuté kolečko
END:VEVENT
END:VCALENDAR
""".replace("\n", "\r\n").encode()

NOW = timezone.make_aware(datetime(2027, 1, 5, 12, 0))


class ParseTests(TestCase):
    def setUp(self):
        self.events = club_calendar.parse(ICS, NOW)

    def one(self, title):
        return next(event for event in self.events if event["title"] == title)

    def test_order_recurrence_and_cancelled(self):
        self.assertEqual(
            [(event["title"], event["start"].strftime("%d.%m. %H:%M")) for event in self.events],
            [
                ("Čtvrteční kolečko", "07.01. 18:00"), ("Přesunuté kolečko", "15.01. 19:00"),
                ("Čtvrteční kolečko", "28.01. 18:00"), ("Beskydy", "30.04. 00:00"),
                ("Letní vyjížďka", "01.07. 18:00"),
            ],
        )

    def test_all_day_event_ends_on_last_day(self):
        event = self.one("Beskydy")
        self.assertTrue(event["all_day"] and event["more_days"])
        self.assertEqual((event["end"].day, event["until"].day), (2, 3))

    def test_description_is_plain_text(self):
        self.assertEqual(self.one("Beskydy")["description"], "Sraz v 9\nMapa: https://mapy.cz/x alert(1)")


@override_settings(CALENDAR_ICAL_URL=SECRET)
@patch("django.utils.timezone.now", return_value=NOW)
class CalendarPageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = User.objects.create_user("tom", password="x")
        self.client.force_login(self.user)
        self.url = reverse("calendar")

    def test_page(self, now):
        with patch.object(club_calendar, "urlopen", side_effect=lambda *a, **k: BytesIO(ICS)) as web:
            page = self.client.get(self.url)
            self.client.get(self.url)
        self.assertEqual(web.call_count, 1)
        self.assertContains(page, "Leden 2027")
        self.assertContains(page, "pátek 30. 4.")
        self.assertContains(page, "neděle 2. 5.")
        self.assertContains(page, "čtvrtek 7. 1., 18:00 až 20:00")
        self.assertContains(page, "query=Ostravice%20%26%20okol%C3%AD")
        self.assertContains(page, 'href="https://mapy.cz/x"')
        self.assertNotContains(page, "TAJNE")
        self.assertNotContains(page, "Zrušená")

    def test_only_after_login(self, now):
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), f"{reverse('login')}?next={self.url}")

    def test_outage_shows_message_then_last_copy(self, now):
        with patch.object(club_calendar, "urlopen", side_effect=OSError(SECRET)):
            with self.assertLogs(club_calendar.logger) as logs:
                page = self.client.get(self.url)
        self.assertContains(page, "nepovedlo načíst")
        self.assertNotIn("TAJNE", "".join(logs.output))

        with patch.object(club_calendar, "urlopen", side_effect=lambda *a, **k: BytesIO(ICS)):
            self.client.get(self.url)
        cache.delete(club_calendar.FRESH_KEY)
        with patch.object(club_calendar, "urlopen", side_effect=OSError), self.assertLogs(club_calendar.logger):
            self.assertContains(self.client.get(self.url), "Beskydy")

    def test_garbage_and_missing_setting(self, now):
        with patch.object(club_calendar, "urlopen", side_effect=lambda *a, **k: BytesIO(b"<html>")):
            with self.assertLogs(club_calendar.logger):
                self.assertContains(self.client.get(self.url), "nepovedlo načíst")
        with self.settings(CALENDAR_ICAL_URL=""):
            self.assertContains(self.client.get(self.url), "ještě není napojený")
