from .models import InvitationRequest


def invitation_requests(request):
    """Počet nevyřízených žádostí o pozvánku, vidí ho jen správce."""
    if not request.user.is_superuser:
        return {}
    return {"invitation_requests_count": InvitationRequest.objects.filter(invitation=None).count()}
