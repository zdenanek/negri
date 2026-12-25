from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.views import PasswordChangeView, PasswordResetConfirmView
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import OwnPasswordChangeForm
from .models import Invitation, PasswordChangeRequired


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
