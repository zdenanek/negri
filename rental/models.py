from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from .photos import CleanImageField


class UserProfile(models.Model):
    user = models.OneToOneField(User, verbose_name="uživatel", on_delete=models.CASCADE)
    profile_picture = CleanImageField("profilová fotka", upload_to='profiles/', blank=True, null=True)


class OwnedItem(models.Model):
    name = models.CharField("název", max_length=128)
    owner = models.ForeignKey(User, verbose_name="majitel", on_delete=models.CASCADE, default=3)
    description = models.TextField(
        "poznámka", blank=True, help_text="Třeba co k tomu patří nebo na co si dát pozor. Uvidí ji jen přihlášení."
    )
    loans = GenericRelation("rental.Loan")

    @property
    def display_name(self):
        return self.name

    @property
    def specs(self):
        """Vyplněné údaje na kartu jako dvojice (popisek, hodnota)."""
        labels = (("Rozměr", "size"), ("Materiál", "material"), ("Barva", "color"))
        return [(label, getattr(self, name)) for label, name in labels if getattr(self, name)]

    @property
    def current_loan(self):
        """Výpůjčka, která právě běží (i když už měla být vrácená)."""
        return next((loan for loan in self.loans.all() if loan.is_running), None)

    @property
    def upcoming_loans(self):
        """Potvrzené výpůjčky, které teprve začnou."""
        return sorted((loan for loan in self.loans.all() if loan.is_upcoming), key=lambda loan: loan.start)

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

    @property
    def display_name(self):
        # Formulář u kola pole name nevyplňuje, jen značku a model
        return f"{self.brand} {self.model}".strip() or self.name

    @property
    def specs(self):
        specs = [("Ročník", self.year), ("Typ", self.get_type_display()), ("Barva", self.color)]
        return [(label, value) for label, value in specs if value]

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

    class Meta:
        verbose_name = "vybavení"
        verbose_name_plural = "vybavení"

    def __str__(self):
        return self.name


class LoanQuerySet(models.QuerySet):
    def with_items(self):
        return self.select_related("borrower").prefetch_related("item__owner")

    def of_owner(self, user):
        """Výpůjčky věcí, které patří uživateli."""
        condition = Q(pk__in=[])
        for model in (Bike, Part, Equipment):
            condition |= Q(
                content_type=ContentType.objects.get_for_model(model),
                object_id__in=model.objects.filter(owner=user).values("pk"),
            )
        return self.filter(condition)

    def running(self):
        return self.filter(status=Loan.Status.APPROVED, start__lte=timezone.localdate())

    def blocking(self, start, end):
        """Potvrzené výpůjčky, které se s termínem kryjí."""
        today = timezone.localdate()
        overlap = Q(end__gte=start)
        if start <= today:
            # Co mělo být vrácené a není, to dnes pořád někdo má
            overlap |= Q(end__lt=today)
        return self.filter(overlap, status=Loan.Status.APPROVED, start__lte=end)


class Loan(models.Model):
    """Žádost o půjčení a z ní vzniklá výpůjčka."""

    class Status(models.TextChoices):
        REQUESTED = "requested", "čeká na potvrzení"
        APPROVED = "approved", "potvrzeno"
        REJECTED = "rejected", "odmítnuto"
        CANCELLED = "cancelled", "zrušeno"
        RETURNED = "returned", "vráceno"

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, related_name="+")
    object_id = models.PositiveBigIntegerField()
    item = GenericForeignKey()
    borrower = models.ForeignKey(User, verbose_name="kdo si půjčuje", related_name="loans", on_delete=models.CASCADE)
    start = models.DateField("od")
    end = models.DateField("do")
    note = models.CharField("vzkaz majiteli", max_length=200, blank=True)
    status = models.CharField("stav", max_length=10, choices=Status, default=Status.REQUESTED)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    returned_on = models.DateField("vráceno dne", null=True, blank=True)

    objects = LoanQuerySet.as_manager()

    class Meta:
        ordering = ["start", "pk"]
        verbose_name = "výpůjčka"
        verbose_name_plural = "výpůjčky"
        indexes = [models.Index(fields=["content_type", "object_id"])]
        constraints = [models.CheckConstraint(condition=Q(end__gte=F("start")), name="loan_end_after_start")]

    def __str__(self):
        return f"{self.item.display_name}, {self.borrower}, {self.start:%d. %m. %Y}"

    @property
    def is_running(self):
        return self.status == self.Status.APPROVED and self.start <= timezone.localdate()

    @property
    def is_upcoming(self):
        return self.status == self.Status.APPROVED and self.start > timezone.localdate()

    @property
    def is_overdue(self):
        return self.is_running and self.end < timezone.localdate()

    @property
    def is_waiting(self):
        return self.status == self.Status.REQUESTED

    @property
    def can_be_cancelled(self):
        return self.is_waiting or self.is_upcoming

    def conflicts(self):
        return Loan.objects.filter(
            content_type=self.content_type, object_id=self.object_id
        ).exclude(pk=self.pk).blocking(self.start, self.end)
