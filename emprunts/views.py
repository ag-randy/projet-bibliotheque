from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Livre


def liste_livres(request):
    q = request.GET.get("q", "").strip()
    livres = Livre.objects.all().order_by("titre")
    if q:
        livres = livres.filter(
            Q(titre__icontains=q) | Q(auteur__icontains=q) | Q(isbn__icontains=q)
        )
    page_obj = Paginator(livres, 6).get_page(request.GET.get("page"))
    return render(request, "emprunts/livre_list.html", {"page_obj": page_obj, "q": q})


def detail_livre(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    return render(request, "emprunts/livre_detail.html", {"livre": livre})