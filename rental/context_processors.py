from .models import Loan


def waiting_loans(request):
    """Počet žádostí, které čekají na rozhodnutí přihlášeného majitele."""
    if not request.user.is_authenticated:
        return {}
    return {"waiting_loans_count": Loan.objects.of_owner(request.user).filter(status=Loan.Status.REQUESTED).count()}
