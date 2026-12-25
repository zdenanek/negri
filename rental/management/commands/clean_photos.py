import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, UnidentifiedImageError

from rental.photos import has_metadata, strip_metadata


class Command(BaseCommand):
    help = "Smaže polohu a další skryté údaje z fotek, které už na webu jsou."

    def handle(self, *args, **options):
        cleaned = unchanged = 0
        for path in sorted(p for p in Path(settings.MEDIA_ROOT).rglob("*") if p.is_file()):
            name = path.relative_to(settings.MEDIA_ROOT)
            try:
                with Image.open(path) as image:
                    dirty, known = has_metadata(image), image.format in ("JPEG", "MPO", "WEBP", "PNG")
                if not dirty:
                    unchanged += 1
                    continue
                if not known:
                    self.stderr.write(f"Přeskočeno, neobvyklý formát: {name}")
                    continue
                content, _ = strip_metadata(path)
            except UnidentifiedImageError:
                self.stderr.write(f"Přeskočeno, není to obrázek: {name}")
                continue
            except (OSError, ValueError, SyntaxError) as error:
                self.stderr.write(f"Nepovedlo se: {name} ({error})")
                continue
            # Nejdřív dočasný soubor, ať při chybě nezůstane rozepsaná fotka
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_bytes(content)
            temporary.chmod(path.stat().st_mode)
            os.replace(temporary, path)
            cleaned += 1
            self.stdout.write(f"Vyčištěno: {name}")
        self.stdout.write(f"Hotovo. Vyčištěno {cleaned}, beze změny {unchanged}.")
