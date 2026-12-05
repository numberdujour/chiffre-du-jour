# Le chiffre du jour : publication automatique

## Ce qui tourne tout seul

| Quand | Qui | Quoi |
| --- | --- | --- |
| Chaque matin, 5 h 41 | Claude (tâche planifiée « collecte ») | Cherche 4 chiffres récents à la source et les ajoute au tableur en **À vérifier** |
| Toi, quand tu veux | Toi | Tu relis et passes les bons chiffres en **Publiable** (ou **Rejeté**) |
| Chaque soir | Claude (tâche planifiée « préparation ») | Met à jour les statuts de la veille (**Publié** ou **Erreur**), puis prend la ligne **Publiable** la plus ancienne, la dépose dans `queue/` et la passe en **En file** |
| Chaque matin, 7 h 50 | GitHub Actions | Crée le visuel, publie sur X (et Instagram une fois branché), écrit le résultat dans `done/` |
| Chaque lundi | GitHub Actions | Renouvelle le jeton Instagram (il expire au bout de 60 jours) |

Statuts du tableur : À vérifier → Publiable → En file → Publié (ou Erreur). Rejeté = écarté.

## Fichiers

- `render.py` : crée le visuel 1080×1350 (format portrait Instagram, accepté par X).
- `publish.py` : publie sur Instagram (API Instagram) et X (API v2). Un réseau sans clés est ignoré, tu peux donc démarrer avec un seul.
- `config.json` : nom du compte, couleurs, hashtags, version de l'API Instagram.
- `.github/workflows/` : la publication et le renouvellement du jeton.
- `tache-envoi.md` : la consigne de la tâche de préparation du soir.

## Mise en place (une seule fois)

### 1. GitHub
1. Crée un compte sur github.com si tu n'en as pas.
2. Crée un dépôt **public** nommé `chiffre-du-jour` (public car Instagram doit pouvoir télécharger l'image ; tes clés restent secrètes, elles ne sont jamais dans le code).
3. Dans claude.ai, Réglages → Connecteurs, connecte GitHub : Claude pourra alors pousser les fichiers et lancer la tâche d'envoi.

### 2. Instagram
1. Passe ton compte Instagram en **compte professionnel** (Créateur ou Entreprise) dans l'application.
2. Sur developers.facebook.com, crée une application de type « Business » et ajoute le produit **API Instagram** avec la connexion Instagram.
3. Ajoute ton compte Instagram comme testeur, génère un jeton avec les autorisations `instagram_business_basic`, `instagram_business_content_publish` et `instagram_business_manage_comments`.
4. Note le **jeton** (à longue durée) et ton **identifiant utilisateur Instagram**.
Ton application peut rester en mode développement : elle ne publie que sur ton propre compte.

### 3. X
1. Sur developer.x.com, crée un projet et une application.
2. Dans les réglages d'authentification de l'application, active **Read and write**.
3. Génère l'**API Key**, l'**API Secret**, l'**Access Token** et l'**Access Token Secret** (après avoir activé Read and write, sinon le jeton ne pourra pas publier).
4. Vérifie l'offre d'accès à l'API en vigueur : les conditions et le prix de publication via l'API X changent régulièrement.

### 4. Secrets GitHub
Dans le dépôt : Settings → Secrets and variables → Actions → New repository secret. Crée :

| Nom | Valeur |
| --- | --- |
| `INSTAGRAM_TOKEN` | le jeton Instagram |
| `INSTAGRAM_USER_ID` | l'identifiant Instagram |
| `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET` | les 4 clés X |
| `GH_PAT` | un jeton GitHub (Settings → Developer settings → Fine-grained token, accès à ce dépôt avec la permission « Secrets : lecture et écriture ») ; il sert à enregistrer le jeton Instagram renouvelé |

Ne colle jamais ces clés dans une conversation : seulement dans les secrets GitHub.

### 5. Activation
Dis à Claude que tout est prêt : il pousse ce code dans ton dépôt, fait une publication de test et active la tâche d'envoi quotidienne.

## Personnaliser
Change le nom, les couleurs et les hashtags dans `config.json`. Pour un essai sans rien publier : `DRY_RUN=1 python publish.py`.
