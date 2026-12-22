from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from .models import Invitation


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
            messages.error(request, "Tos zadal nějak blbě, kámo, buď username, nebo heslo.")
    return render(request, 'authentication/login.html')

def logout_view(request):
    logout(request)
    return redirect('home')
