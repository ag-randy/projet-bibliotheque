import os
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from emprunts.models import Emprunt, Livre, ProfilEtudiant

LIVRES = [
    ("Gouverneurs de la rosée", "Jacques Roumain", 3),
    ("Compère Général Soleil", "Jacques Stephen Alexis", 2),
    ("Amour, colère et folie", "Marie Vieux-Chauvet", 2),
    ("Cahier d'un retour au pays natal", "Aimé Césaire", 2),
    ("Le Petit Prince", "Antoine de Saint-Exupéry", 4),
    ("L'Étranger", "Albert Camus", 3),
    ("Les Misérables", "Victor Hugo", 2),
    ("Madame Bovary", "Gustave Flaubert", 2),
    ("Candide", "Voltaire", 3),
    ("Clean Code", "Robert C. Martin", 2),
    ("Refactoring", "Martin Fowler", 1),
    ("Design Patterns", "Erich Gamma", 1),
    ("The Pragmatic Programmer", "Andrew Hunt", 2),
    ("Introduction à l'algorithmique", "Thomas H. Cormen", 3),
    ("Database System Concepts", "Abraham Silberschatz", 2),
    ("Computer Networks", "Andrew Tanenbaum", 2),
    ("Python Crash Course", "Eric Matthes", 3),
    ("Fluent Python", "Luciano Ramalho", 2),
]

ETUDIANTS = [
    ("etudiant_demo", "Démo", "Étudiant", "Informatique appliquée"),
    ("etudiant1", "Joseph", "Marie", "Génie informatique"),
    ("etudiant2", "Pierre", "Jean", "Informatique appliquée"),
    ("etudiant3", "Louis", "Nadège", "Gestion"),
    ("etudiant4", "Charles", "Rodney", "Droit"),
    ("etudiant5", "Saint-Fleur", "Widline", "Génie informatique"),
]

# (étudiant, livre, retrait il y a N jours, retour réel il y a N jours ou None)
EMPRUNTS = [
    ("etudiant1", "Clean Code", 20, None),           # en retard
    ("etudiant2", "Python Crash Course", 13, None),  # à rendre demain
    ("etudiant3", "Les Misérables", 5, None),
    ("etudiant4", "Design Patterns", 2, None),       # dernier exemplaire sorti
    ("etudiant1", "Le Petit Prince", 30, 17),        # déjà rendu
    ("etudiant_demo", "Candide", 8, None),
]


class Command(BaseCommand):
    help = "Charge les données de démonstration (livres, comptes, emprunts)."

    def handle(self, *args, **options):
        mot_de_passe = os.environ.get("DEMO_PASSWORD")
        if not mot_de_passe:
            raise CommandError("Définis d'abord la variable DEMO_PASSWORD.")

        for i, (titre, auteur, exemplaires) in enumerate(LIVRES, start=1):
            Livre.objects.get_or_create(
                isbn=f"978000000{i:04d}",
                defaults={"titre": titre, "auteur": auteur, "exemplaires": exemplaires},
            )

        admin, cree = User.objects.get_or_create(
            username="admin_demo", defaults={"is_staff": True, "is_superuser": True}
        )
        if cree:
            admin.set_password(mot_de_passe)
            admin.save()

        profils = {}
        for username, nom, prenom, programme in ETUDIANTS:
            user, cree = User.objects.get_or_create(username=username)
            if cree:
                user.set_password(mot_de_passe)
                user.save()
            profils[username], _ = ProfilEtudiant.objects.get_or_create(
                user=user,
                defaults={"nom": nom, "prenom": prenom, "programme": programme},
            )

        if not Emprunt.objects.exists():
            aujourdhui = timezone.localdate()
            for username, titre, retrait, rendu in EMPRUNTS:
                debut = aujourdhui - timedelta(days=retrait)
                Emprunt.objects.create(
                    etudiant=profils[username],
                    livre=Livre.objects.get(titre=titre),
                    date_retrait=debut,
                    date_retour_prevue=debut + timedelta(days=14),
                    date_retour_reelle=(
                        aujourdhui - timedelta(days=rendu) if rendu is not None else None
                    ),
                )

        self.stdout.write(self.style.SUCCESS("Données de démonstration chargées."))