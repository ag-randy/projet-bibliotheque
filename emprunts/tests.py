from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import EmpruntForm
from .models import Emprunt, Livre, ProfilEtudiant

MDP = "mot-de-passe-de-test-123"  # n'existe que dans la base de test temporaire


def creer_etudiant(username):
    user = User.objects.create_user(username=username, password=MDP)
    profil = ProfilEtudiant.objects.create(
        user=user, nom="Test", prenom=username, programme="Info"
    )
    return user, profil


def creer_emprunt(etudiant, livre, rendu=False):
    aujourdhui = timezone.localdate()
    return Emprunt.objects.create(
        etudiant=etudiant,
        livre=livre,
        date_retrait=aujourdhui,
        date_retour_prevue=aujourdhui + timedelta(days=7),
        date_retour_reelle=aujourdhui if rendu else None,
    )


class DisponibiliteTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="Livre test", auteur="A", isbn="9780000000001", exemplaires=2
        )
        _, self.etu1 = creer_etudiant("etu1")
        _, self.etu2 = creer_etudiant("etu2")

    def test_sans_emprunt_tous_les_exemplaires_sont_disponibles(self):
        self.assertEqual(self.livre.disponibles(), 2)

    def test_un_emprunt_en_cours_retire_un_exemplaire(self):
        creer_emprunt(self.etu1, self.livre)
        self.assertEqual(self.livre.disponibles(), 1)

    def test_le_dernier_exemplaire_pris_il_n_en_reste_aucun(self):
        creer_emprunt(self.etu1, self.livre)
        creer_emprunt(self.etu2, self.livre)
        self.assertEqual(self.livre.disponibles(), 0)

    def test_un_emprunt_rendu_remet_l_exemplaire_en_stock(self):
        creer_emprunt(self.etu1, self.livre)
        creer_emprunt(self.etu2, self.livre, rendu=True)
        self.assertEqual(self.livre.disponibles(), 1)


class EmpruntFormTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="Livre test", auteur="A", isbn="9780000000002", exemplaires=1
        )
        self.aujourdhui = timezone.localdate()

    def formulaire(self, debut, fin):
        return EmpruntForm(
            {"date_retrait": debut.isoformat(), "date_retour_prevue": fin.isoformat()},
            livre=self.livre,
        )

    def test_le_dernier_exemplaire_peut_etre_emprunte(self):
        form = self.formulaire(self.aujourdhui, self.aujourdhui + timedelta(days=7))
        self.assertTrue(form.is_valid(), form.errors)

    def test_quatorze_jours_sont_acceptes(self):
        form = self.formulaire(self.aujourdhui, self.aujourdhui + timedelta(days=14))
        self.assertTrue(form.is_valid(), form.errors)

    def test_quinze_jours_sont_refuses(self):
        form = self.formulaire(self.aujourdhui, self.aujourdhui + timedelta(days=15))
        self.assertFalse(form.is_valid())
        self.assertIn("date_retour_prevue", form.errors)

    def test_retrait_aujourd_hui_est_accepte(self):
        form = self.formulaire(self.aujourdhui, self.aujourdhui + timedelta(days=1))
        self.assertTrue(form.is_valid(), form.errors)

    def test_retrait_hier_est_refuse(self):
        form = self.formulaire(
            self.aujourdhui - timedelta(days=1), self.aujourdhui + timedelta(days=3)
        )
        self.assertIn("date_retrait", form.errors)

    def test_retour_avant_le_retrait_est_refuse(self):
        form = self.formulaire(
            self.aujourdhui + timedelta(days=3), self.aujourdhui + timedelta(days=1)
        )
        self.assertIn("date_retour_prevue", form.errors)

    def test_livre_sans_exemplaire_disponible_est_refuse(self):
        _, autre = creer_etudiant("autre")
        creer_emprunt(autre, self.livre)
        form = self.formulaire(self.aujourdhui, self.aujourdhui + timedelta(days=3))
        self.assertFalse(form.is_valid())
        self.assertIn("Aucun exemplaire disponible.", form.non_field_errors())


class ParcoursEmpruntTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="Livre parcours", auteur="A", isbn="9780000000003", exemplaires=1
        )
        self.user, self.profil = creer_etudiant("etudiant")
        User.objects.create_user("bibliothecaire", password=MDP, is_staff=True)
        self.aujourdhui = timezone.localdate()
        self.donnees = {
            "date_retrait": self.aujourdhui.isoformat(),
            "date_retour_prevue": (self.aujourdhui + timedelta(days=7)).isoformat(),
        }

    def test_emprunter_puis_rendre(self):
        self.client.login(username="etudiant", password=MDP)
        url = reverse("emprunter", args=[self.livre.pk])
        reponse = self.client.post(url, self.donnees)
        self.assertRedirects(reponse, reverse("mes_emprunts"))

        emprunt = Emprunt.objects.get()
        self.assertEqual(emprunt.etudiant, self.profil)
        self.assertEqual(self.livre.disponibles(), 0)

        self.client.logout()
        self.client.login(username="bibliothecaire", password=MDP)
        self.client.post(reverse("emprunt_retour", args=[emprunt.pk]))
        emprunt.refresh_from_db()
        self.assertEqual(emprunt.date_retour_reelle, self.aujourdhui)
        self.assertEqual(self.livre.disponibles(), 1)

    def test_un_emprunt_est_refuse_meme_en_postant_directement(self):
        _, autre = creer_etudiant("autre")
        creer_emprunt(autre, self.livre)
        self.client.login(username="etudiant", password=MDP)
        reponse = self.client.post(reverse("emprunter", args=[self.livre.pk]), self.donnees)
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(Emprunt.objects.count(), 1)


class ControleAccesTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="Titre secret", auteur="A", isbn="9780000000004", exemplaires=2
        )
        self.user, self.profil = creer_etudiant("etudiant")
        self.client.login(username="etudiant", password=MDP)

    def test_un_etudiant_ne_peut_pas_creer_un_livre(self):
        reponse = self.client.get(reverse("livre_creer"))
        self.assertEqual(reponse.status_code, 403)

    def test_un_etudiant_ne_peut_pas_supprimer_un_livre(self):
        reponse = self.client.post(reverse("livre_supprimer", args=[self.livre.pk]))
        self.assertEqual(reponse.status_code, 403)
        self.assertTrue(Livre.objects.filter(pk=self.livre.pk).exists())

    def test_un_etudiant_ne_peut_pas_confirmer_un_retour(self):
        emprunt = creer_emprunt(self.profil, self.livre)
        reponse = self.client.post(reverse("emprunt_retour", args=[emprunt.pk]))
        self.assertEqual(reponse.status_code, 403)
        emprunt.refresh_from_db()
        self.assertIsNone(emprunt.date_retour_reelle)

    def test_un_etudiant_ne_voit_pas_la_liste_de_tous_les_emprunts(self):
        reponse = self.client.get(reverse("emprunts_liste"))
        self.assertEqual(reponse.status_code, 403)

    def test_un_etudiant_ne_voit_pas_les_emprunts_des_autres(self):
        _, autre = creer_etudiant("autre")
        creer_emprunt(autre, self.livre)
        reponse = self.client.get(reverse("mes_emprunts"))
        self.assertNotContains(reponse, "Titre secret")

    def test_un_visiteur_est_envoye_vers_la_connexion(self):
        self.client.logout()
        reponse = self.client.get(reverse("livre_creer"))
        self.assertEqual(reponse.status_code, 302)
        self.assertIn(reverse("login"), reponse.url)

class EcheanceTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="L", auteur="A", isbn="9780000000005", exemplaires=1
        )
        _, self.etu = creer_etudiant("etu")
        self.aujourdhui = timezone.localdate()

    def emprunt_avec_retour_dans(self, jours):
        return Emprunt(
            etudiant=self.etu,
            livre=self.livre,
            date_retrait=self.aujourdhui - timedelta(days=5),
            date_retour_prevue=self.aujourdhui + timedelta(days=jours),
        )

    def test_retour_prevu_hier_est_en_retard(self):
        self.assertEqual(self.emprunt_avec_retour_dans(-1).echeance, "retard")

    def test_retour_prevu_aujourd_hui(self):
        self.assertEqual(self.emprunt_avec_retour_dans(0).echeance, "aujourdhui")

    def test_retour_prevu_demain(self):
        self.assertEqual(self.emprunt_avec_retour_dans(1).echeance, "demain")

    def test_retour_prevu_dans_une_semaine(self):
        self.assertEqual(self.emprunt_avec_retour_dans(7).echeance, "en_cours")

    def test_un_emprunt_rendu_n_est_jamais_en_retard(self):
        emprunt = self.emprunt_avec_retour_dans(-10)
        emprunt.date_retour_reelle = self.aujourdhui
        self.assertEqual(emprunt.echeance, "rendu")

class PageDetailTests(TestCase):
    def setUp(self):
        self.livre = Livre.objects.create(
            titre="L", auteur="A", isbn="9780000000006", exemplaires=1
        )
        self.url = reverse("detail_livre", args=[self.livre.pk])

    def test_visiteur_voit_la_page(self):
        self.assertContains(self.client.get(self.url), "Se connecter pour emprunter")

    def test_etudiant_voit_le_bouton_emprunter(self):
        user, _ = creer_etudiant("etu")
        self.client.force_login(user)
        self.assertContains(self.client.get(self.url), "Emprunter")

    def test_admin_voit_modifier_meme_sans_exemplaire(self):
        _, etudiant = creer_etudiant("emprunteur")
        creer_emprunt(etudiant, self.livre)
        admin = User.objects.create_user("adm", password=MDP, is_staff=True)
        self.client.force_login(admin)
        reponse = self.client.get(self.url)
        self.assertContains(reponse, "Aucun exemplaire disponible")
        self.assertContains(reponse, "Modifier")