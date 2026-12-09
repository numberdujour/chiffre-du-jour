"""Publie les chiffres déposés dans queue/ sur Instagram et X.

Lancé par GitHub Actions. Pour chaque fichier queue/*.json :
  1. crée le visuel dans published/ et le pousse sur GitHub (Instagram a besoin d'une URL publique) ;
  2. publie sur Instagram et sur X (une plateforme sans clés est ignorée) ;
  3. écrit le résultat dans done/ et retire le fichier de queue/.

DRY_RUN=1 : fait tout sauf les appels aux réseaux et le git push.
"""
import json
import os
import subprocess
import time
import unicodedata
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import requests

from render import CONFIG, rendre

ICI = Path(__file__).parent
DRY = os.environ.get("DRY_RUN") == "1"
TIMEOUT = 60


# ---------- textes ----------

def ligne_source(post):
    s = f"Source : {post['source']}"
    if post.get("annee"):
        s += f" ({post['annee']})"
    return s


def legende_instagram(post):
    morceaux = [f"{post['chiffre']} : {post['phrase']}", "", ligne_source(post)]
    if post.get("lien"):
        morceaux.append("Lien de la source dans notre bio et en commentaire.")
    morceaux += ["", f"{hashtags(post)} {CONFIG.get('hashtags', '')}".strip()]
    return "\n".join(morceaux).strip()


def mot_cle(texte):
    """« Économie » → « economie » ; « réseaux sociaux » → « reseauxsociaux »."""
    sans = "".join(ch for ch in unicodedata.normalize("NFD", texte)
                   if unicodedata.category(ch) != "Mn")
    return "".join(ch for ch in sans.lower() if ch.isalnum())


def hashtags(post):
    """#thème puis les mots-clés de la colonne Hashtags, sans doublon."""
    mots = [post.get("theme") or ""] + str(post.get("hashtags") or "").replace(",", " ").split()
    tags = []
    for m in mots:
        m = mot_cle(m.lstrip("#"))
        if m and f"#{m}" not in tags:
            tags.append(f"#{m}")
    return " ".join(tags[:4])


def texte_x(post):
    tags = hashtags(post)
    t = f"{post['chiffre']} : {post['phrase']}"
    place = 280 - (len(tags) + 2 if tags else 0)
    if len(t) > place:
        t = t[:place - 1] + "…"
    return f"{t}\n\n{tags}" if tags else t


def reponse_x(post):
    t = ligne_source(post)
    if post.get("lien"):
        t += f"\n{post['lien']}"
    return t[:280]


# ---------- git ----------

def git(*args):
    subprocess.run(["git", *args], cwd=ICI, check=True)


def pousser(message):
    if DRY:
        print(f"[dry] git commit/push : {message}")
        return
    git("add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ICI).returncode != 0:
        git("commit", "-m", message)
        git("push")


def url_publique(chemin):
    depot = os.environ.get("GITHUB_REPOSITORY", "proprietaire/depot")
    branche = os.environ.get("GITHUB_REF_NAME", "main")
    return f"https://raw.githubusercontent.com/{depot}/{branche}/{chemin.relative_to(ICI).as_posix()}"


# ---------- Instagram ----------

def publier_instagram(post, image_url):
    token = os.environ.get("INSTAGRAM_TOKEN")
    uid = os.environ.get("INSTAGRAM_USER_ID")
    if not (token and uid):
        return {"statut": "ignoré", "raison": "clés Instagram absentes"}
    if DRY:
        return {"statut": "dry", "image_url": image_url, "legende": legende_instagram(post)}

    ig = CONFIG["instagram"]
    base = f"https://{ig['hote_api']}/{ig['version_api']}"
    # Jeton dans l'en-tête : il n'apparaît jamais dans une URL ni dans un message d'erreur
    auth = {"Authorization": f"Bearer {token}"}
    r = requests.post(f"{base}/{uid}/media", headers=auth, data={
        "image_url": image_url, "caption": legende_instagram(post),
    }, timeout=TIMEOUT)
    r.raise_for_status()
    conteneur = r.json()["id"]

    # Instagram télécharge l'image : on attend qu'il ait fini
    for _ in range(20):
        etat = requests.get(f"{base}/{conteneur}", headers=auth, params={
            "fields": "status_code"}, timeout=TIMEOUT).json()
        if etat.get("status_code") == "FINISHED":
            break
        if etat.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram a refusé l'image : {etat}")
        time.sleep(5)

    r = requests.post(f"{base}/{uid}/media_publish", headers=auth, data={
        "creation_id": conteneur}, timeout=TIMEOUT)
    r.raise_for_status()
    media_id = r.json()["id"]

    resultat = {"statut": "ok", "id": media_id}
    if post.get("lien"):
        # Commentaire avec le lien (non cliquable sur Instagram, mais visible)
        c = requests.post(f"{base}/{media_id}/comments", headers=auth, data={
            "message": f"{ligne_source(post)} : {post['lien']}"}, timeout=TIMEOUT)
        resultat["commentaire"] = "ok" if c.ok else f"échec ({c.status_code})"
    return resultat


# ---------- X ----------

def enregistrer_secret(nom, valeur):
    """Enregistre un secret GitHub (le jeton de rafraîchissement X change à chaque usage)."""
    depot = os.environ.get("GITHUB_REPOSITORY")
    if not (depot and os.environ.get("GH_TOKEN")):
        print(f"ATTENTION : impossible d'enregistrer {nom} (GH_PAT absent).")
        return False
    r = subprocess.run(["gh", "secret", "set", nom, "--repo", depot, "--body", valeur],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"ATTENTION : échec de l'enregistrement de {nom} : {r.stderr[:300]}")
    return r.returncode == 0


def session_x():
    """OAuth 2.0 (apps X récentes) si un jeton de rafraîchissement est fourni,
    sinon OAuth 1.0a (anciennes apps)."""
    client_id = os.environ.get("X_CLIENT_ID")
    client_secret = os.environ.get("X_CLIENT_SECRET")
    refresh = os.environ.get("X_REFRESH_TOKEN")
    if client_id and refresh:
        if DRY:
            return requests.Session()
        r = requests.post("https://api.x.com/2/oauth2/token", data={
            "grant_type": "refresh_token", "refresh_token": refresh, "client_id": client_id,
        }, auth=(client_id, client_secret) if client_secret else None, timeout=TIMEOUT)
        r.raise_for_status()
        jetons = r.json()
        # X remplace le jeton de rafraîchissement à chaque usage : on garde le nouveau
        if jetons.get("refresh_token"):
            enregistrer_secret("X_REFRESH_TOKEN", jetons["refresh_token"])
        s = requests.Session()
        s.headers["Authorization"] = f"Bearer {jetons['access_token']}"
        return s

    from requests_oauthlib import OAuth1Session
    cles = [os.environ.get(k) for k in
            ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")]
    if not all(cles):
        return None
    return OAuth1Session(*cles)


def publier_x(post, image):
    if DRY and not (os.environ.get("X_REFRESH_TOKEN") or os.environ.get("X_API_KEY")):
        return {"statut": "ignoré", "raison": "clés X absentes"}
    s = session_x()
    if s is None:
        return {"statut": "ignoré", "raison": "clés X absentes"}
    if DRY:
        return {"statut": "dry", "texte": texte_x(post), "reponse": reponse_x(post)}

    with open(image, "rb") as f:
        r = s.post("https://api.x.com/2/media/upload",
                   files={"media": f}, data={"media_category": "tweet_image"}, timeout=TIMEOUT)
    r.raise_for_status()
    media_id = r.json()["data"]["id"]

    r = s.post("https://api.x.com/2/tweets", json={
        "text": texte_x(post), "media": {"media_ids": [media_id]}}, timeout=TIMEOUT)
    r.raise_for_status()
    tweet_id = r.json()["data"]["id"]

    resultat = {"statut": "ok", "id": tweet_id}
    r = s.post("https://api.x.com/2/tweets", json={
        "text": reponse_x(post), "reply": {"in_reply_to_tweet_id": tweet_id}}, timeout=TIMEOUT)
    resultat["reponse_source"] = "ok" if r.ok else f"échec ({r.status_code})"
    return resultat


# ---------- boucle principale ----------

def essayer(fonction, *args):
    try:
        return fonction(*args)
    except Exception as e:  # on note l'erreur sans bloquer l'autre réseau
        detail = getattr(getattr(e, "response", None), "text", "") or ""
        return {"statut": "erreur", "erreur": f"{e} {detail[:500]}".strip()}


def main():
    # Un seul chiffre par jour : le plus ancien de la file, jamais un chiffre prévu pour demain
    aujourdhui = datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    fichiers = [f for f in sorted((ICI / "queue").glob("*.json"))
                if f.stem <= aujourdhui or os.environ.get("FORCER") == "true"][:1]
    if not fichiers:
        print("Rien à publier.")
        return

    # 1. Visuels, poussés d'abord pour avoir une URL publique
    images = {}
    for f in fichiers:
        post = json.loads(f.read_text(encoding="utf-8"))
        image = ICI / "published" / f"{f.stem}.jpg"
        rendre(post, image)
        images[f] = image
    pousser("Visuels du jour")
    if not DRY:
        time.sleep(15)  # laisse le temps à GitHub de servir les images

    # 2. Publication
    for f in fichiers:
        post = json.loads(f.read_text(encoding="utf-8"))
        image = images[f]
        resultat = dict(post)
        resultat["instagram"] = essayer(publier_instagram, post, url_publique(image))
        resultat["x"] = essayer(publier_x, post, image)
        resultat["traite_le"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        (ICI / "done" / f.name).write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8")
        if not DRY:
            f.unlink()
        print(json.dumps(resultat, ensure_ascii=False, indent=2))

    pousser("Publication du chiffre du jour")


if __name__ == "__main__":
    main()
