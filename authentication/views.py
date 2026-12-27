from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import PasswordChangeView, PasswordResetConfirmView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import InvitationRequestForm, OwnPasswordChangeForm
from .models import Invitation, InvitationRequest, PasswordChangeRequired
from .notifications import notify_admin

# Víc nevyřízených žádostí najednou nepřijmeme, ať databázi nezaplaví roboti
MAX_WAITING_REQUESTS = 30


@transaction.atomic
def register_view(request, token):
    # select_for_update: jednu pozvánku nesmí použít dva lidi najednou
    invitation = Invitation.objects.select_for_update().filter(token=token).first()
    if invitation is None or not invitation.is_valid:
        return render(request, 'authentication/invitation_invalid.html', status=404)

    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        invitation.used_by = user
        invitation.used_at = timezone.now()
        invitation.save()
        # Kontakt ze žádosti už není k ničemu potřeba
        InvitationRequest.objects.filter(invitation=invitation).delete()
        login(request, user)
        messages.success(request, f'Vítej mezi Crnci, {user.username}!')
        return redirect('home')
    return render(request, 'authentication/register.html', {'form': form})


def login_view(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', '')
            if url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect(settings.LOGIN_REDIRECT_URL)
        else:
            messages.error(request, "Tos zadal nějak blbě, kámo, buď jméno, nebo heslo.")
    return render(request, 'authentication/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')


def password_forgotten(request):
    return render(request, 'authentication/password_forgotten.html')


class OwnPasswordChangeView(PasswordChangeView):
    form_class = OwnPasswordChangeForm
    template_name = 'authentication/password_change.html'
    success_url = reverse_lazy('home')

    def get_context_data(self, **kwargs):
        required = PasswordChangeRequired.objects.filter(user=self.request.user).exists()
        return super().get_context_data(required=required, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        PasswordChangeRequired.objects.filter(user=self.request.user).delete()
        messages.success(self.request, 'Heslo je změněné.')
        return response


class PasswordResetLinkView(PasswordResetConfirmView):
    """Nastavení nového hesla z jednorázového odkazu, který vytvoří správce."""

    template_name = 'authentication/password_reset.html'
    success_url = reverse_lazy('home')
    post_reset_login = True

    def form_valid(self, form):
        response = super().form_valid(form)
        PasswordChangeRequired.objects.filter(user=self.user).delete()
        messages.success(self.request, 'Nové heslo platí a rovnou jsme tě přihlásili.')
        return response


def invitation_request(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = InvitationRequestForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        waiting = InvitationRequest.objects.filter(invitation=None)
        # Robotovi ani při opakované žádosti nic neprozrazujeme, odpověď je vždy stejná
        ignore = form.cleaned_data['extra_info'] or waiting.filter(contact__iexact=form.cleaned_data['contact']).exists()
        if not ignore and waiting.count() >= MAX_WAITING_REQUESTS:
            form.add_error(None, 'Teď tu čeká moc žádostí. Zkus to prosím za pár dní.')
        else:
            if not ignore:
                form.save()
                notify_admin(
                    'Crnčí blešák: nová žádost o pozvánku',
                    request.build_absolute_uri(reverse('invitation-requests')),
                )
            return redirect('invitation-request-sent')
    return render(request, 'authentication/invitation_request.html', {'form': form})


def invitation_request_sent(request):
    return render(request, 'authentication/invitation_request_sent.html')


@login_required
def invitation_requests(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    requests = list(InvitationRequest.objects.select_related('invitation'))
    for item in requests:
        if item.invitation:
            item.link = request.build_absolute_uri(item.invitation.get_absolute_url())
    return render(request, 'authentication/invitation_requests.html', {
        'waiting': [item for item in requests if not item.invitation],
        'invited': [item for item in requests if item.invitation],
    })


@login_required
@require_POST
@transaction.atomic
def invitation_request_action(request, pk, action):
    if not request.user.is_superuser:
        raise PermissionDenied
    item = get_object_or_404(InvitationRequest.objects.select_for_update(), pk=pk)
    if action == 'invite' and item.invitation is None:
        item.invitation = Invitation.objects.create(note=item.name)
        item.save()
        messages.success(request, f'Pozvánka pro {item.name} je hotová. Teď ji pošli.')
    elif action == 'delete':
        # Nepoužitá pozvánka ze žádosti přestane platit taky
        if item.invitation:
            item.invitation.delete()
        else:
            item.delete()
        messages.success(request, f'Žádost ({item.name}) je smazaná.')
    return redirect(reverse('invitation-requests'))
