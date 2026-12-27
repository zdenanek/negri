from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from authentication.notifications import notify_admin


class Command(BaseCommand):
    help = "Pošle zkušební upozornění přes ntfy."

    def handle(self, *args, **options):
        if not settings.NTFY_URL:
            raise CommandError("V .env chybí NTFY_URL.")
        if not notify_admin("Crnčí blešák: zkouška upozornění", "https://blesak.negri.cz/"):
            raise CommandError("Neposlalo se. Důvod je na řádku výš (403 a 401 znamenají špatný token nebo práva).")
        self.stdout.write("Posláno, mrkni na telefon.")
