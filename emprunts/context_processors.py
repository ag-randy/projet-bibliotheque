from datetime import timedelta

from django.utils import timezone

from .models import Emprunt


def alertes_retour(request):
    profil = getattr(request.user, "profiletudiant", None)
    if not request.user.is_authenticated or profil is None:
        return {}
    aujourdhui = timezone.localdate()
    a_rendre = (
        Emprunt.objects.filter(
            etudiant=profil,
            date_retour_reelle__isnull=True,
            date_retour_prevue__lte=aujourdhui + timedelta(days=1),
        )
        .select_related("livre")
        .order_by("date_retour_prevue")
    )
    return {"alertes_retour": a_rendre, "aujourdhui": aujourdhui}