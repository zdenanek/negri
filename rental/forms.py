from django import forms
from django.contrib.auth.models import User

from django.utils import timezone

from .models import Bike, Equipment, Loan, Part


class BikeForm(forms.ModelForm):
    class Meta:
        model = Bike
        fields = ['brand', 'model', 'year', 'color', 'type', 'image', 'description', 'available']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

class PartForm(forms.ModelForm):
    class Meta:
        model = Part
        fields = ['name', 'size', 'material', 'color', 'image', 'description', 'available']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['name', 'size', 'material', 'color', 'image', 'description', 'available']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}

# class OwnerChangeForm(forms.ModelForm):
#     owner = forms.ModelChoiceField(queryset=User.objects.all(), required=True)
#     class Meta:
#         model = Bike
#         fields = ['owner']

class OwnerUpdateForm(forms.Form):
    new_owner = forms.ModelChoiceField(label="Nový majitel", queryset=User.objects.all(), required=True)

    def __init__(self, *args, **kwargs):
        self.instance = kwargs.pop('instance', None)
        super().__init__(*args, **kwargs)

    def save(self):
        if self.instance:
            self.instance.owner = self.cleaned_data['new_owner']
            self.instance.save()
        return self.instance


class LoanRequestForm(forms.ModelForm):
    class Meta:
        model = Loan
        fields = ["start", "end", "note"]
        # type="date" potřebuje datum ve formátu ISO, ne českém
        widgets = {
            "start": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "end": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("start", "end"):
            self.fields[name].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean(self):
        data = super().clean()
        start, end = data.get("start"), data.get("end")
        if not start or not end:
            return data
        if start < timezone.localdate():
            self.add_error("start", "Tenhle den už byl.")
        elif end < start:
            self.add_error("end", "Vrácení nemůže být dřív než půjčení.")
        else:
            loans = self.instance.item.loans
            if loans.blocking(start, end).exists():
                raise forms.ValidationError("V tomhle termínu už to má někdo zamluvené. Zkus jiný.")
            if loans.filter(
                borrower=self.instance.borrower, status=Loan.Status.REQUESTED, start__lte=end, end__gte=start
            ).exists():
                raise forms.ValidationError("O tenhle termín už sis řekl, čeká se na majitele.")
        return data
