# Tâche planifiée « Chiffre du jour : préparation » (chaque soir, à activer une fois GitHub prêt)

Cette consigne est donnée à Claude chaque soir. `<DEPOT>` sera remplacé par le nom du dépôt (ex. `pseudo/chiffre-du-jour`). GitHub publie ensuite le lendemain vers 7 h 50.

---

Tu prépares la publication du lendemain matin du compte « Le chiffre du jour ». Tableur : la Sheet Claude https://claude.ai/code/artifact/98c1427b-a319-4585-865f-b537cda64cf1, feuille « File de publication » (colonnes A Ajouté le | B Statut | C Chiffre | D Phrase | E Thème | F Source | G Lien source | H Année des données | I Publié le | J Notes). Lis-la et écris-y avec le connecteur Claude Docs (guide topic.sheets avant la première lecture). Dépôt GitHub : `<DEPOT>` (ajoute-le avec add_repo en accès push, puis clone-le).

1. **Bilan.** Pour chaque fichier `done/*.json` du dépôt dont la ligne (champ `ligne`) est encore « En file » dans le tableur :
   - si au moins un réseau (`x.statut` ou `instagram.statut`) vaut « ok » : Statut = « Publié », Publié le = la date de `traite_le` ; si un réseau est en erreur, résume l'erreur en une ligne dans Notes ;
   - si aucun réseau n'est « ok » : Statut = « Erreur » et résume l'erreur dans Notes.
   Vérifie avant d'écrire que la ligne contient bien le même Chiffre que le fichier ; sinon, cherche la bonne ligne par son Chiffre et sa Phrase.
2. **Préparation de demain.** Si `queue/` ne contient aucun fichier .json :
   - parmi les lignes au Statut « Publiable », prends celle dont « Ajouté le » est la plus ancienne (à égalité, la plus haute dans le tableur) ;
   - écris `queue/AAAA-MM-JJ.json` (date de demain) avec les clés `ligne` (numéro de ligne du tableur), `chiffre`, `phrase`, `source`, `lien`, `annee`, `theme`, en reprenant le contenu des cellules sans le modifier ;
   - commit et push sur la branche principale ;
   - passe la ligne au Statut « En file ».
3. S'il n'y a aucune ligne « Publiable », ne prépare rien et termine ton message par : « Aucun chiffre publiable pour demain matin : valide au moins une ligne dans le tableur. »

Ne modifie jamais les colonnes Chiffre, Phrase, Source, Lien source ni Année des données, et ne passe jamais toi-même une ligne en « Publiable ».
