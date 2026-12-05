"""Crée le visuel d'un chiffre du jour (1080x1350, JPEG).

Usage : python render.py queue/2026-12-05.json sortie.jpg
"""
import json
import sys
import unicodedata
from datetime import date, datetime
from zoneinfo import ZoneInfo
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ICI = Path(__file__).parent
CONFIG = json.loads((ICI / "config.json").read_text(encoding="utf-8"))
LARGEUR, HAUTEUR = 1080, 1350
MARGE = 90
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def police(nom, taille):
    return ImageFont.truetype(str(ICI / "fonts" / nom), taille)


def couper(draw, texte, fnt, largeur_max):
    """Découpe le texte en lignes qui tiennent dans la largeur."""
    lignes, ligne = [], ""
    for mot in texte.split():
        essai = f"{ligne} {mot}".strip()
        if draw.textlength(essai, font=fnt) <= largeur_max:
            ligne = essai
        else:
            if ligne:
                lignes.append(ligne)
            ligne = mot
    if ligne:
        lignes.append(ligne)
    return lignes


def date_fr(d):
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def sans_accents(texte):
    return "".join(ch for ch in unicodedata.normalize("NFD", texte)
                   if unicodedata.category(ch) != "Mn").lower().strip()


def couleur_accent(post, jour):
    """Couleur du thème s'il est connu, sinon celle du jour de la semaine."""
    theme = sans_accents(post.get("theme") or "")
    for nom, couleur in CONFIG["couleurs_themes"].items():
        if theme.startswith(nom):
            return couleur
    return CONFIG["couleurs_jours"][jour.weekday()]


def rendre(post, sortie, jour=None):
    jour = jour or datetime.now(ZoneInfo("Europe/Paris")).date()
    c = dict(CONFIG["couleurs"], chiffre=couleur_accent(post, jour))
    img = Image.new("RGB", (LARGEUR, HAUTEUR), c["fond"])
    d = ImageDraw.Draw(img)
    largeur_utile = LARGEUR - 2 * MARGE

    # En-tête : nom du compte (+ thème) et date
    entete = police("Inter-Bold.otf", 34)
    titre = CONFIG["nom_compte"]
    if post.get("theme"):
        titre += f"  ·  {post['theme'].upper()}"
    d.text((MARGE, MARGE), titre, font=entete, fill=c["chiffre"])
    d.text((MARGE, MARGE + 48), date_fr(jour),
           font=police("Inter-Regular.otf", 30), fill=c["discret"])
    d.rectangle((0, 0, LARGEUR, 14), fill=c["chiffre"])

    # Le chiffre : le plus grand possible dans la largeur
    chiffre = str(post["chiffre"]).strip()
    taille = 420
    while taille > 80:
        f_chiffre = police("Inter-Black.otf", taille)
        if d.textlength(chiffre, font=f_chiffre) <= largeur_utile:
            break
        taille -= 10
    boite = d.textbbox((0, 0), chiffre, font=f_chiffre)
    haut_chiffre = boite[3] - boite[1]

    # La phrase : taille adaptée à sa longueur
    phrase = post["phrase"].strip()
    taille_p = 58
    while taille_p > 30:
        f_phrase = police("Inter-Bold.otf", taille_p)
        lignes = couper(d, phrase, f_phrase, largeur_utile)
        if len(lignes) <= 5:
            break
        taille_p -= 4
    interligne = int(taille_p * 1.3)
    haut_phrase = interligne * len(lignes)

    # Centrage vertical du bloc chiffre + phrase
    ecart = 50
    bloc = haut_chiffre + ecart + haut_phrase
    y = (HAUTEUR - bloc) // 2 + 20
    d.text((MARGE - boite[0], y - boite[1]), chiffre, font=f_chiffre, fill=c["chiffre"])
    y += haut_chiffre + ecart
    for ligne in lignes:
        d.text((MARGE, y), ligne, font=f_phrase, fill=c["texte"])
        y += interligne

    # Pied : source
    source = f"Source : {post['source']}"
    if post.get("annee"):
        source += f" ({post['annee']})"
    f_src = police("Inter-Regular.otf", 30)
    lignes_src = couper(d, source, f_src, largeur_utile)[:2]
    y = HAUTEUR - MARGE - 40 * len(lignes_src)
    d.line((MARGE, y - 30, LARGEUR - MARGE, y - 30), fill=c["discret"], width=2)
    for ligne in lignes_src:
        d.text((MARGE, y), ligne, font=f_src, fill=c["discret"])
        y += 40

    img.save(sortie, "JPEG", quality=92)
    return sortie


if __name__ == "__main__":
    post = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    print(rendre(post, sys.argv[2]))
