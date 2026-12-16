# Stratégie de test

Commande : `python manage.py test` (27 tests, base de données de test créée et détruite
automatiquement, aucune donnée de démo nécessaire).

## Principe
On teste d'abord ce qui peut casser la **règle métier** de la bibliothèque ou donner un
accès non autorisé, puis les parcours que l'utilisateur emprunte réellement. L'apparence
est vérifiée à la main, car un test automatique y apporterait peu.

## Ce qui est testé

| Classe | Tests | Objet |
|---|---|---|
| `DisponibiliteTests` | 4 | Disponibilité = exemplaires − emprunts non rendus ; un retour remet le livre en stock |
| `EmpruntFormTests` | 7 | Règles d'emprunt : dernier exemplaire, exemplaire pris entre-temps, retrait dans le passé, retour avant le retrait, durée de 14 jours (14 accepté, 15 refusé) |
| `EcheanceTests` | 5 | Statut d'un emprunt selon la date : hier (retard), aujourd'hui, demain, plus tard, déjà rendu |
| `ParcoursEmpruntTests` | 2 | Parcours complet : connexion → emprunt → liste « Mes emprunts » ; refus quand il n'y a plus d'exemplaire |
| `ControleAccesTests` | 6 | Un visiteur est renvoyé vers la connexion ; un étudiant reçoit 403 sur les URL d'administration ; les actions de modification exigent POST |
| `PageDetailTests` | 3 | La page d'un livre s'affiche pour un visiteur, un étudiant et un administrateur, même sans exemplaire disponible |

## Pourquoi ces cas
- **Cas limites de la règle métier** : les bugs se cachent aux frontières (14 jours ou 15,
  dernier exemplaire, échéance aujourd'hui). Chaque frontière a un test de chaque côté.
- **Contrôle d'accès par l'URL** : masquer un bouton n'est pas une protection. Les tests
  appellent directement les URL, comme le ferait un utilisateur qui les tape.
- **Page détail** : ajouté après une erreur de gabarit qui n'était couverte par aucun test.

## Vérification que les tests détectent vraiment les bugs
On a cassé volontairement la règle (14 → 15 jours, `<= 0` → `< 0`) et constaté que les
tests échouent, puis on a remis le code correct.

## Ce qui n'est pas testé automatiquement
- **Affichage et responsive** : vérifié à la main avec un extension dans le navigateur (Phone Simulator - Free Mobile View) sur les pages principales.
- **Pagination et filtres** : vérifiés à la main avec les données de démo.
- **Déploiement** : vérifié à la main en ligne avec les deux comptes de démonstration
  (voir la liste de contrôle avant remise).
- **Pages d'erreur 404/500** : vérifiées à la main avec `DEBUG` désactivé.