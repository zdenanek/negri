import re

from django import forms
from django.contrib.auth.forms import PasswordChangeForm
from django.core.validators import validate_email

from .models import InvitationRequest


class OwnPasswordChangeForm(PasswordChangeForm):
    """Změna hesla, která nedovolí zadat znovu to samé."""

    def clean(self):
        data = super().clean()
        old, new = data.get("old_password"), data.get("new_password1")
        if old and new and old == new:
            self.add_error("new_password1", forms.ValidationError("Nové heslo musí být jiné než to současné."))
        return data


class InvitationRequestForm(forms.ModelForm):
    # Past na roboty: člověk pole nevidí, robot ho vyplní. Název nesmí být takový,
    # aby ho vyplnil sám prohlížeč (třeba website nebo phone)
    extra_info = forms.CharField(required=False, label="Tohle nech prázdné")

    class Meta:
        model = InvitationRequest
        fields = ["name", "contact", "message"]
        widgets = {"message": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"contact": "Sem ti pošleme pozvánku. Kontakt uvidí jen správce."}

    def clean_contact(self):
        contact = self.cleaned_data["contact"].strip()
        if "@" in contact:
            validate_email(contact)
        elif not re.fullmatch(r"\+?[\d\s()/.-]+", contact) or not 9 <= len(re.sub(r"\D", "", contact)) <= 15:
            raise forms.ValidationError("Zadej telefon (aspoň 9 číslic) nebo e-mail.")
        return contact
