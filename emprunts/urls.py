from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import ConnexionForm

urlpatterns = [
    path("", views.liste_livres, name="liste_livres"),
    path("livres/<int:pk>/", views.detail_livre, name="detail_livre"),
    path("inscription/", views.inscription, name="inscription"),
    path(
        "connexion/",
        auth_views.LoginView.as_view(
            template_name="emprunts/connexion.html",
            authentication_form=ConnexionForm,
        ),
        name="login",
    ),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("livres/<int:pk>/emprunter/", views.emprunter, name="emprunter"),
    path("mes-emprunts/", views.mes_emprunts, name="mes_emprunts"),
    path("livres/ajouter/", views.livre_creer, name="livre_creer"),
    path("livres/<int:pk>/modifier/", views.livre_modifier, name="livre_modifier"),
    path("livres/<int:pk>/supprimer/", views.livre_supprimer, name="livre_supprimer"),
        path("gestion/emprunts/", views.emprunts_liste, name="emprunts_liste"),
    path("gestion/emprunts/<int:pk>/retour/", views.emprunt_retour, name="emprunt_retour"),
        path("compte/", views.mon_compte, name="mon_compte"),
    path("gestion/etudiants/", views.etudiants_liste, name="etudiants_liste"),
    path("gestion/etudiants/ajouter/", views.etudiant_creer, name="etudiant_creer"),
    path("gestion/etudiants/<int:pk>/modifier/", views.etudiant_modifier, name="etudiant_modifier"),
    path("gestion/etudiants/<int:pk>/supprimer/", views.etudiant_supprimer, name="etudiant_supprimer"),
]