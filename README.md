# Bibliothèque de faculté

Application Django de gestion des emprunts d'une bibliothèque universitaire : les
étudiants consultent le catalogue et empruntent des livres, l'administration gère le
stock, les comptes et les retours. Projet final du cours Développement d'applications
Web 2 (Université Quisqueya).

- **Application déployée :** https://rxndy.pythonanywhere.com (PythonAnywhere)
- **Comptes de démonstration :** voir le document de remise

## Fonctionnalités

**Visiteur**
- Consulter le catalogue : recherche par titre, auteur ou ISBN, liste paginée.
- Voir le détail d'un livre et sa disponibilité.
- Créer un compte étudiant.

**Étudiant**
- Emprunter un livre (date de retrait, retour au plus tard 14 jours après).
- Voir ses emprunts et leur statut (en cours, en retard, rendu).
- Recevoir une alerte dans l'application la veille du retour, et en cas de retard.
- Demander la suppression de son compte.

**Administrateur**
- Gérer les livres : ajouter, modifier, supprimer (CRUD).
- Gérer les comptes étudiants : créer, modifier, supprimer, traiter les demandes de suppression.
- Suivre tous les emprunts (filtres : en cours, en retard, rendus ; recherche ; pagination)
  et confirmer les retours.
- Interface d'administration Django configurée (colonnes, recherche, filtres).

**Règles métier**
- Un livre sans exemplaire disponible ne peut pas être emprunté.
- Durée d'emprunt maximale : 14 jours ; pas de retrait dans le passé.
- Un livre ou un étudiant ayant des emprunts ne peut pas être supprimé par erreur.

## Schéma de données

- **Livre** : titre, auteur, isbn (unique), exemplaires.
- **ProfilEtudiant** : lié 1-1 à un `User` Django ; nom, prénom, programme, demande de suppression.
- **Emprunt** : étudiant, livre, date de retrait, date de retour prévue, date de retour réelle (vide = non rendu).

Relations : un étudiant a plusieurs emprunts (1-N) ; étudiants et livres sont liés par
une relation N-N passant par `Emprunt`. Les clés étrangères utilisent `PROTECT` : on ne
peut pas supprimer un livre ou un étudiant qui a des emprunts.

La disponibilité d'un livre n'est pas stockée : `exemplaires − emprunts non rendus`.
Cela évite toute incohérence entre un compteur et la réalité.

## Architecture

- `bibliotheque/` : configuration du projet (réglages lus depuis l'environnement).
- `emprunts/` : l'application.  
    `models.py` (données et règles d'échéance),  
    `forms.py` (validation et règles métier d'emprunt),  
    `views.py`, `permissions.py`(décorateur `admin_requis`),  
    `context_processors.py` (alertes de retour),  
    `templates/emprunts/` (gabarit `base.html` hérité par toutes les pages).
- Les règles métier sont dans les modèles et formulaires, jamais dans les gabarits.

## Installation locale
Prérequis : Python 3.13 et Git. L'application utilise SQLite, donc aucune base de
données externe n'est à installer. Aucun secret n'est stocké dans le dépôt : la clé
secrète et les réglages sensibles sont lus depuis des **variables d'environnement**, à
définir dans chaque nouveau terminal (sans elles, Django refuse de démarrer). Les
commandes ci-dessous sont écrites pour Git Bash sous Windows ; sous Linux ou macOS,
seule la ligne d'activation de l'environnement virtuel change.

```bash
git clone https://github.com/ag-randy/projet-bibliotheque.git
cd projet-bibliotheque
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash) ; Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt

# Variables d'environnement (aucun secret n'est dans le dépôt)
export SECRET_KEY=$(python -c "from django.core.management.utils import get_random_secret_key as k; print(k())")
export DEBUG=1
export ALLOWED_HOSTS=127.0.0.1,localhost

python manage.py migrate
export DEMO_PASSWORD="choisissez-un-mot-de-passe"
python manage.py charger_demo
python manage.py runserver
```

## Données de démo

`python manage.py charger_demo` (nécessite `DEMO_PASSWORD`) crée 18 livres, un compte
administrateur `admin_demo`, six comptes étudiants (`etudiant_demo`, `etudiant1` à
`etudiant5`) et des emprunts dont un en retard et un livre sans exemplaire disponible.
La commande peut être relancée sans créer de doublons.

## Tests

```bash
python manage.py test
```
Voir `TESTS.md` pour la stratégie.

## Sécurité

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS` et `DEMO_PASSWORD` viennent de l'environnement.
- Protection CSRF active partout ; **aucun `csrf_exempt`** dans le projet.
- **Aucun `|safe` ni `mark_safe`** : l'échappement automatique des gabarits est conservé.
- Aucune requête SQL écrite à la main : tout passe par l'ORM.
- Mots de passe hachés par Django ; déconnexion en POST uniquement.
- Contrôle d'accès dans les vues (pas seulement dans l'affichage) : un étudiant qui tape
  une URL d'administration reçoit une page 403.
- Pages 403, 404 et 500 personnalisées ; `DEBUG` désactivé en production.
- Le HTTPS est imposé par l'hébergeur (option « Force HTTPS » de PythonAnywhere).
  Cookies de session et CSRF en « secure » ; HSTS d'une heure.
- `python manage.py check --deploy` : l'erreur `mail.E001` est désactivée car l'application
  n'envoie aucun e-mail. Restent trois avertissements volontairement ignorés :
  `W008` (redirection HTTPS faite par l'hébergeur), `W005` et `W021` (options HSTS pour
  sous-domaines et liste de préchargement, réservées à un domaine dont on est propriétaire,
  ce qui n'est pas le cas d'un sous-domaine `pythonanywhere.com`).
- Les sessions expirent après 10 minutes d'inactivité.

## Choix de conception

- Le retour d'un livre est confirmé par l'administrateur (POST uniquement).
- L'alerte de retour (veille de l'échéance) est affichée dans l'application, pas par
  e-mail : les envois sortants sont limités sur l'hébergement gratuit.
- Une demande de suppression de compte est validée par l'administrateur ; elle est
  refusée tant que l'étudiant a des livres non rendus. À la suppression, ses emprunts
  terminés sont supprimés avec lui.
- Durée maximale d'un emprunt : 14 jours.

## Auteur
GUERRIER Randy Anderson — https://github.com/ag-randy