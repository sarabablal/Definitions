
"""
Cherche la définition de chaque mot dans 10 dictionnaires français,
garde la meilleure (ou au hasard si égalité) et enregistre la source.

"""

import csv
import json
import random
import time
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup


# 1) Liste des mots (modifie ici ou lis-les depuis un fichier .txt)



HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) definitions-fr/1.0 (usage personnel/etude)"
}
DELAI = 1.5  # secondes entre deux requêtes (politesse envers les sites)


def get_soup(url):
    r = requests.get(url, headers=HEADERS, timeout=15)
    if r.status_code != 200:
        return None
    return BeautifulSoup(r.text, "html.parser")


def nettoyer(texte):
    return " ".join(texte.split()).strip()


def extraire(soup, selecteurs):
    """Essaie les sélecteurs un par un et garde le premier qui donne des résultats."""
    for sel in selecteurs:
        defs = [nettoyer(s.get_text(" ")) for s in soup.select(sel)]
        defs = [d for d in defs if d]
        if defs:
            return defs
    return []




# 2) Un scraper par site : chacun renvoie (url, [définitions mot à mot])


def larousse(mot):
    url = f"https://www.larousse.fr/dictionnaires/francais/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    defs = [nettoyer(li.get_text(" ")) for li in soup.select("li.DivisionDefinition")]
    return url, [d for d in defs if d]


def robert(mot):
    url = f"https://dictionnaire.lerobert.com/definition/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    defs = [nettoyer(s.get_text(" ")) for s in soup.select("span.d_dfn")]
    if not defs:  # sélecteur de secours
        defs = [nettoyer(s.get_text(" ")) for s in soup.select("[class*=dfn]")]
    return url, [d for d in defs if d]


def cnrtl(mot):
    url = f"https://www.cnrtl.fr/definition/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    defs = [nettoyer(s.get_text(" ")) for s in soup.select("span.tlf_cdefinition")]
    return url, [d for d in defs if d]


def wiktionnaire(mot):
    # On passe par l'API officielle : plus stable que le scraping HTML
    url = f"https://fr.wiktionary.org/wiki/{quote(mot)}"
    r = requests.get(
        "https://fr.wiktionary.org/w/api.php",
        params={"action": "parse", "page": mot, "prop": "text",
                "format": "json", "redirects": 1},
        headers=HEADERS, timeout=15,
    )
    if r.status_code != 200 or "parse" not in r.json():
        return url, []
    soup = BeautifulSoup(r.json()["parse"]["text"]["*"], "html.parser")
    defs = []
    # Les définitions sont les <li> directs des <ol> qui suivent les titres de nature
    for ol in soup.select("ol"):
        for li in ol.find_all("li", recursive=False):
            for sub in li.find_all(["ul", "dl"]):  # on retire exemples/citations
                sub.decompose()
            d = nettoyer(li.get_text(" "))
            if d:
                defs.append(d)
    return url, defs


def reverso(mot):
    url = f"https://dictionnaire.reverso.net/francais-definition/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["div.definition", "[class*=definition] li", "li.def"])


def linternaute(mot):
    url = f"https://www.linternaute.fr/dictionnaire/fr/definition/{quote(mot)}/"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["div.dico_definition li", "div.dico_definition", "[class*=definition] li"])


def le_dictionnaire(mot):
    url = f"https://www.le-dictionnaire.com/definition/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["div#definition li", "div.defbox li", "[class*=def] li"])


def littre(mot):
    url = f"https://www.littre.org/definition/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["div#definition li", "div.definition li", "[class*=def] li"])


def usito(mot):
    url = f"https://usito.usherbrooke.ca/définitions/{quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["span.def", "[class*=def]"])


def franceterme(mot):
    url = f"https://www.culture.fr/franceterme/recherche?term={quote(mot)}"
    soup = get_soup(url)
    if not soup:
        return url, []
    return url, extraire(soup, ["[class*=definition]", "div.def"])


SOURCES = {
    "Larousse": larousse,
    "Le Robert": robert,
    "CNRTL": cnrtl,
    "Wiktionnaire": wiktionnaire,
    "Reverso": reverso,
    "Linternaute": linternaute,
    "Le Dictionnaire": le_dictionnaire,
    "Littré": littre,
    "Usito": usito,
    "FranceTerme": franceterme,
}



# 3) Choix de la meilleure source
#    score = (nb de définitions, longueur totale)  -> égalité = au hasard


def score(defs):
    return (len(defs), sum(len(d) for d in defs))


def meilleure_source(resultats):
    valides = {nom: r for nom, r in resultats.items() if r["definitions"]}
    if not valides:
        return None
    best = max(score(r["definitions"]) for r in valides.values())
    ex_aequo = [nom for nom, r in valides.items() if score(r["definitions"]) == best]
    return random.choice(ex_aequo)  # random seulement s'il y a égalité


def traiter(mot):
    resultats = {}
    for nom, fonction in SOURCES.items():
        try:
            url, defs = fonction(mot)
        except Exception as e:  # un site en panne ne bloque pas les autres
            print(f"  ! {nom} a échoué pour « {mot} » : {e}")
            url, defs = "", []
        resultats[nom] = {"url": url, "definitions": defs}
        time.sleep(DELAI)

    choix = meilleure_source(resultats)
    return {
        "mot": mot,
        "source": choix,
        "url": resultats[choix]["url"] if choix else "",
        "definitions": resultats[choix]["definitions"] if choix else [],
        "toutes_les_sources": resultats,
    }




# 4) Sauvegarde : JSON (complet) + CSV (lisible dans Excel)


def lire_mots():
    """Tape les mots séparés par des virgules (ou un par ligne). Ligne vide = fin."""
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
    print(f"MOT     : {res['mot']}")
    if not res["source"]:
        print("Aucune définition trouvée dans les 10 sources.")
        return
    print(f"SOURCE  : {res['source']}")
    print(f"URL     : {res['url']}")
    print(f"NB DEF. : {len(res['definitions'])}")
    print("-" * 70)
    for i, d in enumerate(res["definitions"], 1):
        print(f"{i}. {d}")  # définition complète, telle quelle, sans coupure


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

    with open("definitions.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mot", "source", "url", "definitions"])
        for r in sortie:
            w.writerow([r["mot"], r["source"], r["url"], " | ".join(r["definitions"])])

    print("\nTerminé : definitions.json et definitions.csv créés.")


if __name__ == "__main__":
    main()
