"""
Cherche la définition de chaque mot dans 10 dictionnaires français.
Pour CHAQUE source : on affiche son lien exact + les définitions trouvées dans ce lien.
La meilleure source (ou au hasard si égalité) est marquée ★.
"""

import csv
import json
import random
import time
import unicodedata
from urllib.parse import quote, unquote

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) definitions-fr/1.0 (usage personnel/etude)"
}
DELAI = 1.5


def sans_accents(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def nettoyer(texte):
    return " ".join(texte.split()).strip()


def get_page(url):
    """Renvoie (soup, url_finale). url_finale = l'URL réelle après redirections."""
    r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
    if r.status_code != 200:
        return None, url
    return BeautifulSoup(r.text, "html.parser"), r.url


def page_du_bon_mot(mot, url_finale):
    """Évite les redirections vers l'accueil / un autre mot."""
    return sans_accents(mot) in sans_accents(unquote(url_finale))


def redirection_suspecte(url_demandee, url_finale):
    """Vrai si le site nous a envoyés vers une page de recherche/résultats
    alors qu'on avait demandé une page de définition."""
    mots_cles = ("resultats", "recherche", "search")
    demandee = unquote(url_demandee).lower()
    finale = unquote(url_finale).lower()
    return any(k in finale and k not in demandee for k in mots_cles)


def est_definition(d):
    """Une vraie définition est une phrase, pas un mot ou deux."""
    return len(d.split()) >= 3


def extraire(soup, selecteurs):
    for sel in selecteurs:
        defs = [nettoyer(s.get_text(" ")) for s in soup.select(sel)]
        defs = [d for d in defs if est_definition(d)]
        defs = list(dict.fromkeys(defs))  # enlève les doublons, garde l'ordre
        if defs:
            return defs
    return []


# 1) Sites "classiques" : (modèle d'URL, sélecteurs CSS)
SITES = {
    "Larousse": ("https://www.larousse.fr/dictionnaires/francais/{}", ["li.DivisionDefinition"]),
    "Le Robert": ("https://dictionnaire.lerobert.com/definition/{}", ["span.d_dfn", "[class*=dfn]"]),
    "CNRTL": ("https://www.cnrtl.fr/definition/{}", ["span.tlf_cdefinition"]),
    "Reverso": ("https://dictionnaire.reverso.net/francais-definition/{}",
                ["div.definition", "[class*=definition] li", "li.def"]),
    "Linternaute": ("https://www.linternaute.fr/dictionnaire/fr/definition/{}/",
                    ["div.dico_definition li", "div.dico_definition", "[class*=definition] li"]),
    "Le Dictionnaire": ("https://www.le-dictionnaire.com/definition/{}",
                        ["div#definition li", "div.defbox li", "[class*=def] li"]),
    "Littré": ("https://www.littre.org/definition/{}",
               ["div#definition li", "div.definition li", "[class*=def] li"]),
    "Usito": ("https://usito.usherbrooke.ca/définitions/{}", ["span.def", "[class*=def]"]),
    "FranceTerme": ("https://www.culture.fr/franceterme/recherche?term={}",
                    ["[class*=definition]", "div.def"]),
}


def scraper_classique(nom, mot):
    modele, selecteurs = SITES[nom]
    url = modele.format(quote(mot))
    soup, url_finale = get_page(url)
    if (not soup
            or not page_du_bon_mot(mot, url_finale)
            or redirection_suspecte(url, url_finale)):
        return url_finale, []
    return url_finale, extraire(soup, selecteurs)


def wiktionnaire(mot):
    url = f"https://fr.wiktionary.org/wiki/{quote(mot)}"
    r = requests.get(
        "https://fr.wiktionary.org/w/api.php",
        params={"action": "parse", "page": mot, "prop": "text",
                "format": "json", "redirects": 1},
        headers=HEADERS, timeout=15,
    )
    if r.status_code != 200 or "parse" not in r.json():
        return url, []
    data = r.json()["parse"]
    url = f"https://fr.wiktionary.org/wiki/{quote(data['title'].replace(' ', '_'))}"
    soup = BeautifulSoup(data["text"]["*"], "html.parser")
    defs = []
    for ol in soup.select("ol"):
        for li in ol.find_all("li", recursive=False):
            for sub in li.find_all(["ul", "dl"]):
                sub.decompose()
            d = nettoyer(li.get_text(" "))
            if est_definition(d):
                defs.append(d)
    return url, list(dict.fromkeys(defs))


SOURCES = ["Larousse", "Le Robert", "CNRTL", "Wiktionnaire", "Reverso",
           "Linternaute", "Le Dictionnaire", "Littré", "Usito", "FranceTerme"]


def chercher(nom, mot):
    if nom == "Wiktionnaire":
        return wiktionnaire(mot)
    return scraper_classique(nom, mot)


# 2) Score
def score(defs):
    return (len(defs), sum(len(d) for d in defs))


def traiter(mot):
    trouves = []
    for nom in SOURCES:
        try:
            url, defs = chercher(nom, mot)
        except Exception as e:
            print(f"  ! {nom} a échoué pour « {mot} » : {e}")
            url, defs = "", []
        if defs:
            trouves.append({"source": nom, "url": url, "definitions": defs})
        time.sleep(DELAI)

    random.shuffle(trouves)                       # égalité -> ordre aléatoire
    trouves.sort(key=lambda r: score(r["definitions"]), reverse=True)
    return {"mot": mot, "resultats": trouves}     # trouves[0] = meilleure


# 3) Affichage
def diagnostic(mot):
    """Renvoie le code HTTP de chaque site (pour comprendre les blocages)."""
    out = {}
    for nom, (modele, _) in SITES.items():
        url = modele.format(quote(mot))
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            out[nom] = f"{r.status_code} → {r.url}"
        except Exception as e:
            out[nom] = f"erreur : {e}"
    return out


def lire_mots():
    print("Entre tes mots (séparés par des virgules). Ligne vide pour lancer :")
    mots = []
    while True:
        ligne = input("> ").strip()
        if not ligne:
            break
        mots += [m.strip() for m in ligne.split(",") if m.strip()]
    return mots


def afficher(res):
    print("\n" + "=" * 70)
    print(f"MOT : {res['mot']}")
    if not res["resultats"]:
        print("Aucune définition trouvée dans les 10 sources.")
        return
    for i, r in enumerate(res["resultats"]):
        marque = " ★ MEILLEURE" if i == 0 else ""
        print("\n" + "-" * 70)
        print(f"SOURCE  : {r['source']}{marque}")
        print(f"LIEN    : {r['url']}")
        print(f"NB DEF. : {len(r['definitions'])}")
        for n, d in enumerate(r["definitions"], 1):
            print(f"  {n}. {d}")


def main():
    mots = lire_mots()
    if not mots:
        print("Aucun mot saisi.")
        return

    sortie = []
    for mot in mots:
        print(f"\n→ Recherche de « {mot} »...")
        res = traiter(mot)
        afficher(res)
        sortie.append(res)

    with open("definitions.json", "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=2)

    # CSV : une ligne par (mot, source) -> chaque lien avec SES définitions
    with open("definitions.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mot", "meilleure", "source", "lien", "definitions"])
        for res in sortie:
            for i, r in enumerate(res["resultats"]):
                w.writerow([res["mot"], "oui" if i == 0 else "", r["source"],
                            r["url"], " | ".join(r["definitions"])])

    print("\nTerminé : definitions.json et definitions.csv créés.")


if __name__ == "__main__":
    main()
