from pyexpat.errors import messages

from django.apps import apps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
# from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from .forms import BikeForm, OwnerUpdateForm, PartForm, EquipmentForm
from .models import Bike, Part, Equipment


class BikeListView(ListView):
    model = Bike
    template_name = "rental/bike_list.html"
    context_object_name = "bikes"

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


class BikeUpdateView(LoginRequiredMixin, UpdateView):
    model = Bike
    form_class = BikeForm
    template_name = "rental/bike_form.html"
    success_url = "/rental/bike-list/"


class BikeDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Bike
    template_name = 'rental/bike_confirm_delete.html'
    success_url = reverse_lazy('bike-list')

    def test_func(self):
        bike = self.get_object()
        return self.request.user == bike.owner or self.request.user.is_superuser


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
    model = apps.get_model('rental', model_type.capitalize())
    item = get_object_or_404(model, id=item_id)

    if request.user != item.owner and not request.user.is_superuser:
        return redirect('home')

    if request.method == "POST":
        form = OwnerUpdateForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Vlastnictví {model_type} úspěšně změněno.")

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

class PartListView(ListView):
    model = Part
    template_name = "rental/part_list.html"
    context_object_name = "parts"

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


class PartUpdateView(LoginRequiredMixin, UpdateView):
    model = Part
    form_class = PartForm
    template_name = "rental/part_form.html"
    success_url = "/rental/part-list/"


class PartDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Part
    template_name = 'rental/part_confirm_delete.html'
    success_url = reverse_lazy('part-list')

    def test_func(self):
        part = self.get_object()
        return self.request.user == part.owner or self.request.user.is_superuser


class EquipmentListView(ListView):
    model = Equipment
    template_name = "rental/equipment_list.html"
    context_object_name = "equipment"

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


class EquipmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Equipment
    form_class = EquipmentForm
    template_name = "rental/equipment_form.html"
    success_url = "/rental/equipment-list/"


class EquipmentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Equipment
    template_name = 'rental/equipment_confirm_delete.html'
    success_url = reverse_lazy('equipment-list')

    def test_func(self):
        equipment = self.get_object()
        return self.request.user == equipment.owner or self.request.user.is_superuser



def calendar_view(request):
    return render(request, 'calendar.html')

class BorrowedItemsListView(ListView):
    template_name = "rental/borrowed_items_list.html"
    context_object_name = "borrowed_items"

    def get_queryset(self):
        borrowed_bikes = Bike.objects.filter(temporary_owner__isnull=False)
        borrowed_parts = Part.objects.filter(temporary_owner__isnull=False)
        borrowed_equipment = Equipment.objects.filter(temporary_owner__isnull=False)

        return list(borrowed_bikes) + list(borrowed_parts) + list(borrowed_equipment)
