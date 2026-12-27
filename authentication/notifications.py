"""Upozornění správci na telefon přes ntfy. Bez NTFY_URL v .env se nic neposílá."""
import logging
from urllib.request import Request, urlopen

from django.conf import settings

logger = logging.getLogger(__name__)


def notify_admin(message, click):
    """Pošle zprávu a vrátí, jestli se to povedlo. Chyba nikdy nesmí shodit web.

    Do zprávy nepatří jména ani kontakty, projde přes další server i telefon.
    """
    if not settings.NTFY_URL:
        return False
    headers = {"Click": click, "Content-Type": "text/plain; charset=utf-8"}
    if settings.NTFY_TOKEN:
        headers["Authorization"] = f"Bearer {settings.NTFY_TOKEN}"
    try:
        if not settings.NTFY_URL.startswith("https://"):
            raise ValueError("NTFY_URL musi zacinat https://")
        with urlopen(Request(settings.NTFY_URL, message.encode(), headers), timeout=3):
            return True
    except Exception as error:
        logger.error("Upozorneni pres ntfy se neposlalo: %s %s", type(error).__name__, getattr(error, "code", ""))
        return False
