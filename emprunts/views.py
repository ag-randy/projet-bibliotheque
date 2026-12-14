from django.core.paginator import Paginator
from django.db.models import Q, ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .models import Livre, Emprunt
from .forms import InscriptionForm, EmpruntForm, LivreForm
from .permissions import admin_requis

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

def inscription(request):
    if request.method == "POST":
        form = InscriptionForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Compte créé. Bienvenue !")
            return redirect("liste_livres")
    else:
        form = InscriptionForm()
    return render(request, "emprunts/inscription.html", {"form": form})

@login_required
def emprunter(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    profil = getattr(request.user, "profiletudiant", None)
    if profil is None:
        messages.error(request, "Seuls les comptes étudiants peuvent emprunter.")
        return redirect("detail_livre", pk=livre.pk)
    if request.method == "POST":
        form = EmpruntForm(request.POST, livre=livre)
        if form.is_valid():
            emprunt = form.save(commit=False)
            emprunt.etudiant = profil
            emprunt.livre = livre
            emprunt.save()
            messages.success(request, f"« {livre.titre} » est réservé à ton nom.")
            return redirect("mes_emprunts")
    else:
        form = EmpruntForm(livre=livre)
    return render(request, "emprunts/emprunt_form.html", {"form": form, "livre": livre})


@login_required
def mes_emprunts(request):
    profil = getattr(request.user, "profiletudiant", None)
    emprunts = []
    if profil is not None:
        emprunts = (
            Emprunt.objects.filter(etudiant=profil)
            .select_related("livre")
            .order_by("-date_retrait")
        )
    return render(request, "emprunts/mes_emprunts.html", {"emprunts": emprunts})

@admin_requis
def livre_creer(request):
    if request.method == "POST":
        form = LivreForm(request.POST)
        if form.is_valid():
            livre = form.save()
            messages.success(request, f"« {livre.titre} » ajouté.")
            return redirect("detail_livre", pk=livre.pk)
    else:
        form = LivreForm()
    return render(request, "emprunts/livre_form.html", {"form": form, "titre_page": "Ajouter un livre"})


@admin_requis
def livre_modifier(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    if request.method == "POST":
        form = LivreForm(request.POST, instance=livre)
        if form.is_valid():
            form.save()
            messages.success(request, "Livre modifié.")
            return redirect("detail_livre", pk=livre.pk)
    else:
        form = LivreForm(instance=livre)
    return render(request, "emprunts/livre_form.html", {"form": form, "titre_page": "Modifier le livre"})


@admin_requis
def livre_supprimer(request, pk):
    livre = get_object_or_404(Livre, pk=pk)
    if request.method == "POST":
        try:
            livre.delete()
        except ProtectedError:
            messages.error(request, "Suppression impossible : ce livre a des emprunts.")
            return redirect("detail_livre", pk=livre.pk)
        messages.success(request, "Livre supprimé.")
        return redirect("liste_livres")
    return render(request, "emprunts/livre_confirmer_suppression.html", {"livre": livre})