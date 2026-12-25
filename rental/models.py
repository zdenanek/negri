from django.db import models
from django.contrib.auth.models import User

from .photos import CleanImageField


class UserProfile(models.Model):
    user = models.OneToOneField(User, verbose_name="uživatel", on_delete=models.CASCADE)
    profile_picture = CleanImageField("profilová fotka", upload_to='profiles/', blank=True, null=True)


class OwnedItem(models.Model):
    name = models.CharField("název", max_length=128)
    owner = models.ForeignKey(User, verbose_name="majitel", on_delete=models.CASCADE, default=3)
    description = models.TextField("popis", blank=True)
    temporary_owner = models.ForeignKey(User, verbose_name="půjčeno komu", related_name='borrowed_items', null=True, blank=True, on_delete=models.SET_NULL)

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
        ("MTBF", "Celopéro"),
        ("MTBH", "Hardtail"),
        ("MTBE", "Horské elektrokolo"),
        ("GRVL", "Gravel"),
        ("ROAD", "Silnička"),
        ("OTHR", "Jiné kolo"),
    )

    brand = models.CharField("značka", max_length=64, blank=True)
    model = models.CharField("model", max_length=64, blank=True)
    year = models.IntegerField("ročník", default=2010)
    color = models.CharField("barva", max_length=64, blank=True)
    type = models.CharField("typ", max_length=4, choices=BIKE_TYPE_CHOICES, default="MTBF")
    image = CleanImageField("fotka", upload_to="bikes/", blank=True, null=True)
    available = models.BooleanField("k mání", default=True)
    temporary_owner = models.ForeignKey(
        User, verbose_name="půjčeno komu", related_name="+", null=True, blank=True, on_delete=models.SET_NULL
    )

    @property
    def display_name(self):
        # Formulář u kola pole name nevyplňuje, jen značku a model
        return f"{self.brand} {self.model}".strip() or self.name

    class Meta:
        verbose_name = "bajk"
        verbose_name_plural = "bajky"

    def __str__(self):
        return f"{self.brand} {self.model}, vlastník: {self.owner}"


class Part(OwnedItem):
    name = models.CharField("název", max_length=64)
    size = models.CharField("rozměr", max_length=16, blank=True)
    material = models.CharField("materiál", max_length=32)
    color = models.CharField("barva", max_length=64, blank=True)
    image = CleanImageField("fotka", upload_to='parts/', blank=True, null=True)
    available = models.BooleanField("k mání", default=True)
    temporary_owner = models.ForeignKey(User, verbose_name="půjčeno komu", related_name='+', null=True, blank=True, on_delete=models.SET_NULL)
    class Meta:
        verbose_name = "díl"
        verbose_name_plural = "díly"

    def __str__(self):
        return self.name


class Equipment(OwnedItem):
    name = models.CharField("název", max_length=64)
    size = models.CharField("rozměr", max_length=16, blank=True)
    material = models.CharField("materiál", max_length=32, blank=True)
    color = models.CharField("barva", max_length=64, blank=True)
    available = models.BooleanField("k mání", default=True)
    image = CleanImageField("fotka", upload_to='equipment/', blank=True, null=True)
    temporary_owner = models.ForeignKey(User, verbose_name="půjčeno komu", related_name='+', null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "vybavení"
        verbose_name_plural = "vybavení"

    def __str__(self):
        return self.name
