from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True, null=True)


class OwnedItem(models.Model):
    name = models.CharField(max_length=128)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, default=3)
    description = models.TextField(blank=True)
    temporary_owner = models.ForeignKey(User, related_name='borrowed_items', null=True, blank=True, on_delete=models.SET_NULL)

    @property
    def display_name(self):
        return self.name

    def borrow(self, user):
        if self.temporary_owner is None and user != self.owner:
            self.temporary_owner = user
            self.save()

    def return_item(self):
        self.temporary_owner = None
        self.save()

    def save(self, *args, **kwargs):
        if self.owner is None:
            self.owner = User.objects.get(username='club')
        super().save(*args, **kwargs)

    class Meta:
        abstract = True


class Bike(OwnedItem):
    BIKE_TYPE_CHOICES = (
        ("MTBF", "Mountain Bike Full Suspension"),
        ("MTBH", "Mountain Bike Hard Tail"),
        ("MTBE", "Mountain E-Bike"),
        ("GRVL", "Gravel Bike"),
        ("ROAD", "Road Bike"),
        ("OTHR", "Other Bike"),
    )

    brand = models.CharField(max_length=64, blank=True)
    model = models.CharField(max_length=64, blank=True)
    year = models.IntegerField(default=2010)
    color = models.CharField(max_length=64, blank=True)
    type = models.CharField(max_length=4, choices=BIKE_TYPE_CHOICES, default="MTBF")
    image = models.ImageField(upload_to="bikes/", blank=True, null=True)
    available = models.BooleanField(default=True)
    temporary_owner = models.ForeignKey(
        User, related_name="+", null=True, blank=True, on_delete=models.SET_NULL
    )

    @property
    def display_name(self):
        # Formulář u kola pole name nevyplňuje, jen značku a model
        return f"{self.brand} {self.model}".strip() or self.name

    def __str__(self):
        return f"{self.brand} {self.model}, vlastník: {self.owner}"


class Part(OwnedItem):
    name = models.CharField(max_length=64)
    size = models.CharField(max_length=16, blank=True)
    material = models.CharField(max_length=32)
    color = models.CharField(max_length=64, blank=True)
    image = models.ImageField(upload_to='parts/', blank=True, null=True)
    available = models.BooleanField(default=True)
    temporary_owner = models.ForeignKey(User, related_name='+', null=True, blank=True, on_delete=models.SET_NULL)

class Equipment(OwnedItem):
    name = models.CharField(max_length=64)
    size = models.CharField(max_length=16, blank=True)
    material = models.CharField(max_length=32, blank=True)
    color = models.CharField(max_length=64, blank=True)
    available = models.BooleanField(default=True)
    image = models.ImageField(upload_to='equipment/', blank=True, null=True)
    temporary_owner = models.ForeignKey(User, related_name='+', null=True, blank=True, on_delete=models.SET_NULL)