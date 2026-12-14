from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Livre(models.Model):
    titre = models.CharField(max_length=200)
    auteur = models.CharField(max_length=150)
    isbn = models.CharField(max_length=13, unique=True)
    exemplaires = models.PositiveIntegerField(default=1)

    def disponibles(self):
        dehors = self.emprunt_set.filter(date_retour_reelle__isnull=True).count()
        return self.exemplaires - dehors

    def __str__(self):
        return self.titre


class ProfilEtudiant(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    programme = models.CharField(max_length=150)
    suppression_demandee = models.BooleanField(default=False)
    livres = models.ManyToManyField(Livre, through="Emprunt")

    def __str__(self):
        return f"{self.prenom} {self.nom}"


class Emprunt(models.Model):
    etudiant = models.ForeignKey(ProfilEtudiant, on_delete=models.PROTECT)
    livre = models.ForeignKey(Livre, on_delete=models.PROTECT)
    date_retrait = models.DateField()
    date_retour_prevue = models.DateField()
    date_retour_reelle = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.livre} → {self.etudiant}"

    @property
    def en_retard(self):
        return (
            self.date_retour_reelle is None
            and self.date_retour_prevue < timezone.localdate()
        )