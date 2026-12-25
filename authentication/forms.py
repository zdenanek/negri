from django import forms
from django.contrib.auth.forms import PasswordChangeForm


class OwnPasswordChangeForm(PasswordChangeForm):
    """Změna hesla, která nedovolí zadat znovu to samé."""

    def clean(self):
        data = super().clean()
        old, new = data.get("old_password"), data.get("new_password1")
        if old and new and old == new:
            self.add_error("new_password1", forms.ValidationError("Nové heslo musí být jiné než to současné."))
        return data
