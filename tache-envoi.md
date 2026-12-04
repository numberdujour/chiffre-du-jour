# Tâche planifiée « Chiffre du jour : envoi » (à activer une fois GitHub prêt)

Cette consigne sera donnée à Claude chaque jour, à l'heure de publication. `<DEPOT>` sera remplacé par le nom du dépôt (ex. `pseudo/chiffre-du-jour`).

---

Tu gères la publication quotidienne du compte « Le chiffre du jour ». Tableur : la Sheet Claude https://claude.ai/code/artifact/98c1427b-a319-4585-865f-b537cda64cf1, feuille « File de publication » (colonnes A Ajouté le | B Statut | C Chiffre | D Phrase | E Thème | F Source | G Lien source | H Année des données | I Publié le | J Notes). Lis-la et écris-y avec le connecteur Claude Docs (guide topic.sheets avant la première lecture). Dépôt GitHub : `<DEPOT>` (ajoute-le avec add_repo en accès push, puis clone-le).

1. **Bilan de la veille.** Pour chaque fichier `done/*.json` du dépôt dont la ligne (champ `ligne`) est encore « En file » dans le tableur :
   - si `instagram.statut` ou `x.statut` vaut « ok » : Statut = « Publié », Publié le = la date de `traite_le` ; si l'autre réseau est en erreur, résume l'erreur en une ligne dans Notes ;
   - si aucun réseau n'est « ok » : Statut = « Erreur » et résume l'erreur dans Notes.
   Vérifie avant d'écrire que la ligne contient bien le même Chiffre que le fichier ; sinon, cherche la bonne ligne par son Chiffre et sa Phrase.
2. **Envoi du jour.** S'il n'y a aucun fichier dans `queue/` (hors .gitkeep) :
   - parmi les lignes au Statut « Publiable », prends celle dont « Ajouté le » est la plus ancienne (à égalité, la plus haute dans le tableur) ;
   - écris `queue/AAAA-MM-JJ.json` (date du jour) avec les clés `ligne` (numéro de ligne du tableur), `chiffre`, `phrase`, `source`, `lien`, `annee`, `theme`, en reprenant le contenu des cellules sans le modifier ;
   - commit et push sur la branche principale (cela déclenche la publication) ;
   - passe la ligne au Statut « En file ».
3. S'il n'y a aucune ligne « Publiable », ne publie rien et termine ton message par : « Aucun chiffre publiable aujourd'hui : pense à valider des lignes dans le tableur. »

Ne modifie jamais les colonnes Chiffre, Phrase, Source, Lien source ni Année des données, et ne passe jamais toi-même une ligne en « Publiable ».
