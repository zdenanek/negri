"""Odstranění skrytých údajů (hlavně polohy) z fotek."""
from io import BytesIO
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from PIL import Image, ImageOps

# MPO je JPEG s více snímky, ukládají ho některé telefony
FORMATS = {"JPEG": ("JPEG", ".jpg"), "MPO": ("JPEG", ".jpg"), "WEBP": ("WEBP", ".webp")}
OTHER = ("PNG", ".png")
MIME = {".jpg": "image/jpeg", ".webp": "image/webp", ".png": "image/png"}
METADATA = ("exif", "xmp", "XML:com.adobe.xmp", "comment", "photoshop")


def has_metadata(image):
    return image.format == "MPO" or bool(image.getexif()) or any(image.info.get(k) for k in METADATA)


def strip_metadata(source):
    """Vrátí (obsah, přípona) fotky, ve které zbyl jen samotný obraz a barevný profil."""
    with Image.open(source) as original:
        target, extension = FORMATS.get(original.format, OTHER)
        icc_profile = original.info.get("icc_profile")
        # Otočení je zapsané v EXIF, musí se tedy provést před jeho smazáním
        image = ImageOps.exif_transpose(original)
        if "transparency" in image.info:
            image = image.convert("RGBA")
        elif target == "PNG" and image.mode in ("CMYK", "YCbCr", "LAB", "HSV"):
            image = image.convert("RGB")
            icc_profile = None
        image.info = {}
        output = BytesIO()
        options = {} if target == "PNG" else {"quality": 90}
        image.save(output, target, icc_profile=icc_profile, **options)
    return output.getvalue(), extension


class CleanImageFormField(forms.ImageField):
    def to_python(self, data):
        upload = super().to_python(data)
        if upload is None:
            return None
        try:
            upload.seek(0)
            content, extension = strip_metadata(upload)
        except (OSError, ValueError, SyntaxError) as error:
            raise ValidationError(self.error_messages["invalid_image"], code="invalid_image") from error
        path = Path(upload.name)
        name = path.name if extension == ".jpg" and path.suffix.lower() == ".jpeg" else path.stem + extension
        return SimpleUploadedFile(name, content, content_type=MIME[extension])


class CleanImageField(models.ImageField):
    """ImageField, který při nahrání přes formulář i administraci smaže skryté údaje."""

    def formfield(self, **kwargs):
        return super().formfield(**{"form_class": CleanImageFormField, **kwargs})

    def deconstruct(self):
        # V databázi je to obyčejný ImageField, migrace tak nemusí přestavovat tabulky
        name, _, args, kwargs = super().deconstruct()
        return name, "django.db.models.ImageField", args, kwargs
