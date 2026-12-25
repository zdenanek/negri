from django.shortcuts import redirect

from .models import PasswordChangeRequired

ALLOWED = {"password-change", "logout"}


class PasswordChangeRequiredMiddleware:
    """Kdo má heslo od správce, nedostane se dál, dokud si nenastaví vlastní."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated or request.resolver_match.view_name in ALLOWED:
            return None
        if PasswordChangeRequired.objects.filter(user=request.user).exists():
            return redirect("password-change")
        return None
