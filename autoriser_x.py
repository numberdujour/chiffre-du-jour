"""Obtient un jeton X (OAuth 2.0) avec les droits de publier des images.

Lancé à la main depuis GitHub Actions (workflow « Autoriser X »).
1. Ouvre un ticket (issue) contenant le lien d'autorisation X.
2. L'utilisateur clique, autorise, puis colle en commentaire l'adresse
   de la page où il arrive (https://example.com/?state=...&code=...).
3. Le script échange aussitôt le code (valable 30 s) et enregistre
   le jeton de rafraîchissement dans le secret X_REFRESH_TOKEN.
"""
import base64
import hashlib
import os
import secrets
import subprocess
import time
from urllib.parse import parse_qs, urlencode, urlparse

import requests

DEPOT = os.environ["GITHUB_REPOSITORY"]
API = f"https://api.github.com/repos/{DEPOT}"
GH = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
      "Accept": "application/vnd.github+json"}
CLIENT_ID = os.environ["X_CLIENT_ID"]
CLIENT_SECRET = os.environ.get("X_CLIENT_SECRET")
REDIRECT = os.environ.get("REDIRECT_URI", "https://example.com")
SCOPES = "tweet.read tweet.write users.read media.write offline.access"


def commenter(numero, texte):
    requests.post(f"{API}/issues/{numero}/comments", headers=GH, json={"body": texte}, timeout=30)


def main():
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    state = secrets.token_urlsafe(16)
    lien = "https://x.com/i/oauth2/authorize?" + urlencode({
        "response_type": "code", "client_id": CLIENT_ID, "redirect_uri": REDIRECT,
        "scope": SCOPES, "state": state, "code_challenge": challenge,
        "code_challenge_method": "S256",
    })

    corps = (
        "## Autoriser la publication sur X\n\n"
        "1. Prépare cette page à côté : tu devras coller une adresse ici **en moins de 30 secondes**.\n"
        f"2. Ouvre ce lien, connecté au compte du chiffre du jour : **[Autoriser sur X]({lien})**\n"
        "3. Clique sur **Autoriser l'application**. Tu arrives sur une page « Example Domain ».\n"
        "4. Copie **toute l'adresse** de cette page (elle contient `code=`), colle-la en commentaire ici et clique sur **Comment**.\n\n"
        "Astuce pour aller vite : sur la page Example Domain, fais **Ctrl+L** puis **Ctrl+C**, passe sur l'onglet du ticket, **Ctrl+V** et **Ctrl+Entrée** pour envoyer.\n\n"
        "Si ça échoue (trop lent), reclique simplement sur le lien et recommence : le ticket attend 15 minutes."
    )
    r = requests.post(f"{API}/issues", headers=GH, json={"title": "Autoriser X", "body": corps}, timeout=30)
    r.raise_for_status()
    numero = r.json()["number"]
    print(f"Ticket ouvert : {r.json()['html_url']}")

    vus = set()
    fin = time.time() + 15 * 60
    while time.time() < fin:
        coms = requests.get(f"{API}/issues/{numero}/comments", headers=GH,
                            params={"per_page": 100}, timeout=30).json()
        for c in coms:
            if c["id"] in vus or "code=" not in c.get("body", ""):
                continue
            vus.add(c["id"])
            texte = c["body"].strip().split()[0]
            params = parse_qs(urlparse(texte).query)
            if params.get("state", [""])[0] != state:
                commenter(numero, "Cette adresse ne correspond pas à ce lien. Recommence depuis le lien ci-dessus.")
                continue
            r = requests.post("https://api.x.com/2/oauth2/token", data={
                "grant_type": "authorization_code", "code": params["code"][0],
                "redirect_uri": REDIRECT, "code_verifier": verifier, "client_id": CLIENT_ID,
            }, auth=(CLIENT_ID, CLIENT_SECRET) if CLIENT_SECRET else None, timeout=30)
            if not r.ok:
                commenter(numero, f"Échec ({r.status_code}) : sans doute plus de 30 secondes. "
                          "**Pas besoin de relancer** : reclique sur le lien « Autoriser sur X » du ticket "
                          "et recolle la nouvelle adresse, un peu plus vite. J'attends toujours.\n\n```\n"
                          f"{r.text[:300]}\n```")
                continue
            jetons = r.json()
            if "media.write" not in jetons.get("scope", ""):
                commenter(numero, f"Jeton obtenu mais sans media.write (droits : {jetons.get('scope')}).")
            ok = subprocess.run(["gh", "secret", "set", "X_REFRESH_TOKEN", "--repo", DEPOT,
                                 "--body", jetons["refresh_token"]]).returncode == 0
            if not ok:
                commenter(numero, "Jeton obtenu mais impossible de l'enregistrer : vérifie le secret GH_PAT.")
                return 1
            commenter(numero, f"C'est bon ! Jeton enregistré avec les droits : `{jetons.get('scope')}`.")
            requests.patch(f"{API}/issues/{numero}", headers=GH, json={"state": "closed"}, timeout=30)
            print("Jeton enregistré.")
            return 0
        time.sleep(1)

    commenter(numero, "Temps écoulé. Relance le workflow « Autoriser X ».")
    requests.patch(f"{API}/issues/{numero}", headers=GH, json={"state": "closed"}, timeout=30)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
