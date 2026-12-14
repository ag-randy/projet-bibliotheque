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
]