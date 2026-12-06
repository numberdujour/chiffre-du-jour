"""Vérifie la connexion Instagram SANS RIEN PUBLIER.

1. lit le compte (identifiant + nom) ;
2. prépare un conteneur d'image (Instagram télécharge l'image) ;
3. s'arrête là : aucun appel à media_publish.
Écrit le résultat (sans jeton) dans test-instagram.json.
"""
import json, os, time
from pathlib import Path
import requests

ICI = Path(__file__).parent
ig = json.loads((ICI / "config.json").read_text(encoding="utf-8"))["instagram"]
base = f"https://{ig['hote_api']}/{ig['version_api']}"
token = os.environ.get("INSTAGRAM_TOKEN", "")
uid = os.environ.get("INSTAGRAM_USER_ID", "")
auth = {"Authorization": f"Bearer {token}"}
res = {"api": base, "jeton_present": bool(token), "identifiant_present": bool(uid)}

def appel(methode, chemin, **kw):
    r = requests.request(methode, f"{base}/{chemin}", headers=auth, timeout=60, **kw)
    try:
        corps = r.json()
    except ValueError:
        corps = r.text[:300]
    return r.status_code, corps

if token:
    # Quels comptes Instagram ce jeton peut-il gérer ?
    res["moi"] = appel("GET", "me", params={"fields": "id,name"})
    code, comptes = appel("GET", "me/assigned_instagram_accounts",
                          params={"fields": "id,username"})
    res["comptes_instagram"] = (code, comptes)
    if code == 200 and comptes.get("data"):
        trouve = comptes["data"][0]["id"]
        res["identifiant_secret_correct"] = (trouve == uid)
        uid = trouve

if token and uid:
    res["compte"] = appel("GET", uid, params={"fields": "id,username"})
    images = sorted((ICI / "published").glob("*.jpg"))
    if images:
        depot = os.environ["GITHUB_REPOSITORY"]
        url = f"https://raw.githubusercontent.com/{depot}/main/published/{images[-1].name}"
        res["image"] = url
        code, corps = appel("POST", f"{uid}/media", data={"image_url": url, "caption": "test"})
        res["conteneur"] = (code, corps)
        if code == 200 and "id" in corps:
            for _ in range(12):
                code, etat = appel("GET", corps["id"], params={"fields": "status_code"})
                if etat.get("status_code") in ("FINISHED", "ERROR"):
                    break
                time.sleep(5)
            res["etat_conteneur"] = (code, etat)

texte = json.dumps(res, ensure_ascii=False, indent=2)
if token:
    texte = texte.replace(token, "***")
(ICI / "test-instagram.json").write_text(texte + "\n", encoding="utf-8")
print(texte)
