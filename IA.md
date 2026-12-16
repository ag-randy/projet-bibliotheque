# Utilisation de l'IA

## Outil utilisé
**Claude (Anthropic)**, comme assistant de développement pendant tout le projet, en
conversation suivie : planification, conception, explications, code, relecture d'erreurs.

## Répartition du travail
**Claude** a proposé l'architecture et la majorité du code, étape par étape (modèles,
formulaires, vues, gabarits, tests, commande de démo), et a expliqué chaque notion à ma demande.

**Moi** :
- le cahier des charges et les règles métier : l'administrateur confirme les retours,
  les visiteurs voient le catalogue, la demande de suppression de compte validée par
  l'administrateur, l'alerte la veille du retour ;
- la saisie du code dans mon projet, l'organisation des fichiers et les tests manuels
  dans le navigateur ;
- l'exécution des tests, la lecture des erreurs et leur correction avec l'aide de
  l'IA ;
- les commits, GitHub et le déploiement ;
- la vérification de ma compréhension : j'ai demandé le « pourquoi » de chaque choix
  avant de l'intégrer.

## Trois demandes représentatives

1. **Concevoir les données.** J'ai décrit trois modèles (étudiants, livres, emprunts) sans
   savoir comment faire la relation N-N. Claude a proposé d'utiliser `Emprunt` comme
   table intermédiaire, puisqu'un emprunt porte ses propres dates. J'ai gardé cette
   solution après avoir compris pourquoi une relation N-N simple ne pouvait pas stocker
   les dates.

2. **« Explique comme si je ne savais rien du tout »** (CSRF, XSS, contrôle d'accès).
   J'ai compris qu'un bouton caché ne protège rien : le contrôle doit être dans la vue.
   J'ai intégré un décorateur `admin_requis` proposé par Claude et fait écrire des tests
   qui tapent directement les URL protégées.

3. **« Comment vérifier que mes tests servent à quelque chose ? »** Claude m'a montré
   comment casser volontairement la règle (14 → 15 jours) et vérifier que les tests
   échouent, puis remettre le bon code.

## Ce que j'ai gardé, et pourquoi
- **Disponibilité calculée** (exemplaires − emprunts non rendus) plutôt que stockée :
  une seule source de vérité, donc aucun compteur qui peut diverger.
- **`PROTECT`** sur les clés étrangères : on ne supprime pas par accident un livre ou un
  étudiant qui a des emprunts, et la vue affiche un message au lieu d'une erreur 500.
- **Logique des échéances dans le modèle** (`Emprunt.echeance`) : le gabarit ne fait
  qu'afficher, et la règle est testable seule.
- **Secrets dans des variables d'environnement**, mot de passe de démo compris.

## Ce que j'ai rejeté, et pourquoi
- **`|safe` et Summernote**, présents dans le tutoriel de cours : `|safe` désactive
  l'échappement automatique et ouvre une faille XSS ; l'énoncé l'interdit sans
  justification.
- **La clé secrète de mon ancien projet** : elle est publique sur GitHub, donc je la
  considère compromise. Une nouvelle clé est générée par variable d'environnement.
- **L'alerte par e-mail** : les envois sortants sont limités sur l'hébergement gratuit.
  J'ai choisi une alerte affichée dans l'application.

## Erreurs rencontrées avec l'IA
- **Vérification de secrets** : une commande `git grep` proposée ne regardait pas les
  fichiers non suivis, donc elle ne prouvait rien. Remplacée par `grep -r`, puis
  `git log -S` pour contrôler aussi l'historique.
- **Imports manquants** dans du code proposé (`timezone`, `ProfilEtudiant`) : `NameError`
  affichés à l'exécution, corrigés en lisant la trace.
- **Gabarit cassé** : une page de détail de livre a planté (`TemplateSyntaxError`, un
  `{% endif %}` mal placé). Je l'ai vue dans le navigateur ; la cause a été expliquée,
  puis j'ai ajouté des tests pour cette page, qu'aucun test ne couvrait.
- **Test fourni avec une mauvaise signature** (`creer_emprunt`), et un bloc de test
  collé avec une indentation perdue : repérés à l'exécution de `python manage.py test`.