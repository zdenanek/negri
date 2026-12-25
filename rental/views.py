from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
# from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .club_calendar import CalendarUnavailable, upcoming_events
from .forms import BikeForm, EquipmentForm, LoanRequestForm, OwnerUpdateForm, PartForm
from .models import Bike, Equipment, Loan, Part

ITEM_MODELS = {"bike": Bike, "part": Part, "equipment": Equipment}


def get_item(model_type, item_id):
    if model_type not in ITEM_MODELS:
        raise Http404
    return get_object_or_404(ITEM_MODELS[model_type], pk=item_id)


class OwnerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Pustí dál jen vlastníka položky nebo superuživatele."""

    def test_func(self):
        return self.request.user == self.get_object().owner or self.request.user.is_superuser


class ItemListView(ListView):
    """Společný seznam pro bajky, díly i vybavení, liší se jen texty a obrázkem."""

    template_name = "rental/item_list.html"
    context_object_name = "items"


class BikeListView(ItemListView):
    queryset = Bike.objects.select_related("owner").prefetch_related("loans")
    extra_context = {"kind": "bike", "title": "Bajky", "placeholder": "rental/images/bicycle-pictogram.svg"}

class BikeDetailView(DetailView):
    model = Bike
    template_name = "rental/bike_detail.html"


# def bike_create(request):
#     if request.method == 'POST':
#         form = BikeForm(request.POST, request.FILES)
#         if form.is_valid():
#             bike = form.save(commit=False)
#             bike.owner = request.user
#             bike.save()
#             return redirect('bike-list')
#     else:
#         form = BikeForm()
#     return render(request, 'rental/bike_form.html', {'form': form})
#
#
# def bike_update(request, pk):
#     bike = get_object_or_404(Bike, pk=pk)
#     if request.method == 'POST':
#         form = BikeForm(request.POST, request.FILES, instance=bike)
#         if form.is_valid():
#             form.save()
#             return redirect('bike-list')
#     else:
#         form = BikeForm(instance=bike)
#     return render(request, 'rental/bike_form.html', {'form': form})


class BikeCreateView(LoginRequiredMixin, CreateView):
    model = Bike
    form_class = BikeForm
    template_name = "rental/bike_form.html"
    success_url = "/rental/bike-list/"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class BikeUpdateView(OwnerRequiredMixin, UpdateView):
    model = Bike
    form_class = BikeForm
    template_name = "rental/bike_form.html"
    success_url = "/rental/bike-list/"


class BikeDeleteView(OwnerRequiredMixin, DeleteView):
    model = Bike
    template_name = 'rental/bike_confirm_delete.html'
    success_url = reverse_lazy('bike-list')


# @login_required
# def update_bike_owner(request, bike_id):
#     bike = get_object_or_404(Bike, id=bike_id)
#
#     if request.user == bike.owner or request.user.is_superuser:
#         if request.method == "POST":
#             form = OwnerChangeForm(request.POST, instance=bike)
#             if form.is_valid():
#                 form.save()
#                 messages.success(request, "Majitel úspěšně změněn.")
#                 return redirect("bike-list")
#         else:
#             form = OwnerChangeForm(instance=bike)
#         return render(request, "rental/update_owner.html", {"form": form, "bike": bike})
#     else:
#         messages.error(request, "Pro změnu vlastníka tohoto bajku nemáš oprávnění.")
#         return redirect("bike-list")

def update_owner(request, model_type, item_id):
    item = get_item(model_type, item_id)

    if request.user != item.owner and not request.user.is_superuser:
        return redirect('home')

    if request.method == "POST":
        form = OwnerUpdateForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Majitel položky {item.display_name} změněn.")

            if model_type == 'bike':
                redirect_url = reverse('bike-list')
            elif model_type == 'part':
                redirect_url = reverse('part-list')
            elif model_type == 'equipment':
                redirect_url = reverse('equipment-list')
            else:
                redirect_url = reverse('home')

            return redirect(redirect_url)
    else:
        form = OwnerUpdateForm(instance=item)

    return render(request, "rental/update_owner.html", {"form": form, "item": item, "model_type": model_type})

class PartListView(ItemListView):
    queryset = Part.objects.select_related("owner").prefetch_related("loans")
    extra_context = {"kind": "part", "title": "Díly", "placeholder": "rental/images/Cycling-Icons-Set.svg"}

class PartDetailView(DetailView):
    model = Part
    template_name = "rental/part_detail.html"

class PartCreateView(LoginRequiredMixin, CreateView):
    model = Part
    form_class = PartForm
    template_name = "rental/part_form.html"
    success_url = "/rental/part-list/"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class PartUpdateView(OwnerRequiredMixin, UpdateView):
    model = Part
    form_class = PartForm
    template_name = "rental/part_form.html"
    success_url = "/rental/part-list/"


class PartDeleteView(OwnerRequiredMixin, DeleteView):
    model = Part
    template_name = 'rental/part_confirm_delete.html'
    success_url = reverse_lazy('part-list')


class EquipmentListView(ItemListView):
    queryset = Equipment.objects.select_related("owner").prefetch_related("loans")
    extra_context = {"kind": "equipment", "title": "Vybavení", "placeholder": "rental/images/tools-silhouette-000000-original.svg"}

class EquipmentDetailView(DetailView):
    model = Equipment
    template_name = "rental/equipment_detail.html"

class EquipmentCreateView(LoginRequiredMixin, CreateView):
    model = Equipment
    form_class = EquipmentForm
    template_name = "rental/equipment_form.html"
    success_url = "/rental/equipment-list/"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class EquipmentUpdateView(OwnerRequiredMixin, UpdateView):
    model = Equipment
    form_class = EquipmentForm
    template_name = "rental/equipment_form.html"
    success_url = "/rental/equipment-list/"


class EquipmentDeleteView(OwnerRequiredMixin, DeleteView):
    model = Equipment
    template_name = 'rental/equipment_confirm_delete.html'
    success_url = reverse_lazy('equipment-list')


@login_required
def calendar_view(request):
    try:
        events, failed = upcoming_events(), False
    except CalendarUnavailable:
        events, failed = [], True
    return render(request, 'calendar.html', {'events': events, 'failed': failed})


class BorrowedItemsListView(ListView):
    template_name = "rental/borrowed_items_list.html"
    context_object_name = "loans"

    def get_queryset(self):
        return Loan.objects.running().with_items().order_by("end")


@login_required
def loan_request(request, model_type, item_id):
    item = get_item(model_type, item_id)
    list_url = f"{model_type}-list"
    if item.owner == request.user:
        messages.error(request, "Tohle je tvoje, to si půjčovat nemusíš.")
        return redirect(list_url)
    if not item.available:
        messages.error(request, f"{item.display_name} teď není k mání.")
        return redirect(list_url)

    form = LoanRequestForm(request.POST or None, instance=Loan(item=item, borrower=request.user))
    if request.method == "POST" and form.is_valid():
        loan = form.save()
        return redirect(f"{reverse('loans')}?nova={loan.pk}")
    return render(request, "rental/loan_request.html", {"form": form, "item": item, "list_url": list_url})


@login_required
def loans(request):
    of_owner = Loan.objects.of_owner(request.user).with_items()
    mine = Loan.objects.filter(borrower=request.user).with_items()
    # Hned po odeslání žádosti stránka výrazně připomene, ať se kamarád majiteli ozve
    new_id = request.GET.get("nova", "")
    new_loan = None
    if new_id.isdecimal():
        new_loan = mine.filter(pk=new_id, status=Loan.Status.REQUESTED).first()
    loans_url = request.build_absolute_uri(reverse("loans"))
    closed = [Loan.Status.REJECTED, Loan.Status.CANCELLED, Loan.Status.RETURNED]
    return render(request, "rental/loans.html", {
        "new_loan": new_loan,
        "loans_url": loans_url,
        "waiting": of_owner.filter(status=Loan.Status.REQUESTED),
        "lent": of_owner.filter(status=Loan.Status.APPROVED),
        "mine": mine.exclude(status__in=closed),
        "history": (of_owner | mine).filter(status__in=closed).order_by("-pk")[:20],
    })


@login_required
@require_POST
@transaction.atomic
def loan_action(request, pk, action):
    loan = get_object_or_404(Loan.objects.select_for_update(), pk=pk)
    decides = request.user == loan.item.owner or request.user.is_superuser
    if not decides and not (action == "cancel" and request.user == loan.borrower):
        raise PermissionDenied

    name = loan.item.display_name
    error = None
    if action == "approve" and loan.is_waiting:
        if loan.end < timezone.localdate():
            error = "Termín už uplynul, potvrdit ho nejde."
        elif loan.conflicts().exists():
            error = f"{name}: v tomhle termínu už je potvrzený někdo jiný."
        else:
            loan.status, text = Loan.Status.APPROVED, "půjčení potvrzeno"
    elif action == "reject" and loan.is_waiting:
        loan.status, text = Loan.Status.REJECTED, "žádost odmítnuta"
    elif action == "cancel" and loan.can_be_cancelled:
        loan.status, text = Loan.Status.CANCELLED, "zrušeno"
    elif action == "return" and loan.is_running:
        loan.status, text = Loan.Status.RETURNED, "vráceno"
        loan.returned_on = timezone.localdate()
    else:
        error = "Tohle už nejde, stav se mezitím změnil."

    if error:
        messages.error(request, error)
    else:
        loan.save()
        messages.success(request, f"{name}: {text}.")
    return redirect("loans")


def offer(request):
    """Veřejný seznam věcí, které jsou teď k mání, pro stránku na blogu negri.cz.

    Majitele ani výpůjčky neobsahuje, ty vidí jen přihlášení.
    """
    items = []
    for kind, model in ITEM_MODELS.items():
        list_url = request.build_absolute_uri(reverse(f"{kind}-list"))
        for item in model.objects.filter(available=True).prefetch_related("loans"):
            if item.current_loan:
                continue
            items.append({
                "name": item.display_name,
                "kind": model._meta.verbose_name,
                "specs": [str(value) for _, value in item.specs],
                "image": request.build_absolute_uri(item.image.url) if item.image else None,
                "url": f"{list_url}#{kind}-{item.pk}",
            })
    response = JsonResponse({"items": items}, json_dumps_params={"ensure_ascii": False})
    # Data jsou veřejná a bez přihlášení, číst je proto smí jakákoli stránka
    response["Access-Control-Allow-Origin"] = "*"
    response["Cache-Control"] = "public, max-age=300"
    return response
