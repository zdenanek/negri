from django import forms
from django.contrib.auth.models import User

from .models import Bike, Part, Equipment


class BikeForm(forms.ModelForm):
    class Meta:
        model = Bike
        fields = ['brand', 'model', 'year', 'color', 'type', 'image', 'available']

class PartForm(forms.ModelForm):
    class Meta:
        model = Part
        fields = ['name', 'size', 'material', 'color', 'image', 'available']

class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['name', 'size', 'material', 'color', 'image', 'available']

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
