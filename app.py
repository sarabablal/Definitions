"""
Interface Streamlit pour definitions.py
Mets ce fichier dans le même dossier que definitions.py, puis :
    pip install streamlit requests beautifulsoup4
    streamlit run app.py
"""

import csv
import io
import json
import random
import time

import streamlit as st

import definitions as d

st.set_page_config(page_title="Définitions FR", page_icon="📖", layout="wide")
st.title("Définitions françaises")
st.caption("Cherche chaque mot dans 10 dictionnaires français et affiche le lien exact de chaque source.")

# Cache manuel : on ne garde QUE les résultats non vides
# (sinon un blocage temporaire d'un site resterait mémorisé).
if "cache" not in st.session_state:
    st.session_state["cache"] = {}


def chercher_source(nom, mot):
    """Renvoie (url, defs, erreur)."""
    cle = (nom, mot)
    if cle in st.session_state["cache"]:
        url, defs = st.session_state["cache"][cle]
        return url, defs, None
    try:
        url, defs = d.chercher(nom, mot)
    except Exception as e:
        return "", [], str(e)
    if defs:
        st.session_state["cache"][cle] = (url, defs)
    return url, defs, None


def traiter_mot(mot, sources, barre, texte, base, part):
    trouves, vides = [], []
    for i, nom in enumerate(sources):
        texte.text(f"« {mot} » → {nom}...")
        url, defs, erreur = chercher_source(nom, mot)
        if defs:
            trouves.append({"source": nom, "url": url, "definitions": defs})
        else:
            vides.append({"source": nom, "url": url, "erreur": erreur})
        barre.progress(min(1.0, base + part * (i + 1) / len(sources)))
        time.sleep(d.DELAI)
    random.shuffle(trouves)
    trouves.sort(key=lambda r: d.score(r["definitions"]), reverse=True)
    return {"mot": mot, "resultats": trouves, "vides": vides}


def vers_csv(sortie):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["mot", "meilleure", "source", "lien", "definitions"])
    for res in sortie:
        for i, r in enumerate(res["resultats"]):
            w.writerow([res["mot"], "oui" if i == 0 else "", r["source"],
                        r["url"], " | ".join(r["definitions"])])
    return buf.getvalue().encode("utf-8-sig")


with st.sidebar:
    st.header("Options")
    sources = st.multiselect("Sources", d.SOURCES, default=d.SOURCES)
    st.caption(f"≈ {d.DELAI} s de pause entre chaque site.")
    if st.button("Vider le cache"):
        st.session_state["cache"] = {}
        st.session_state.pop("sortie", None)

saisie = st.text_area("Tes mots (séparés par des virgules ou un par ligne)",
                      placeholder="maison, liberté, ordinateur", height=100)

if st.button("Chercher", type="primary"):
    mots = [m.strip() for ligne in saisie.splitlines() for m in ligne.split(",") if m.strip()]
    if not mots:
        st.warning("Écris au moins un mot.")
    elif not sources:
        st.warning("Choisis au moins une source.")
    else:
        barre = st.progress(0.0)
        texte = st.empty()
        sortie = []
        for k, mot in enumerate(mots):
            sortie.append(traiter_mot(mot, sources, barre, texte, k / len(mots), 1 / len(mots)))
        barre.empty()
        texte.empty()
        st.session_state["sortie"] = sortie

sortie = st.session_state.get("sortie")
if sortie:
    for res in sortie:
        st.subheader(f"Mot : {res['mot']}")
        total = len(res["resultats"]) + len(res["vides"])
        st.caption(f"{len(res['resultats'])} source(s) sur {total} ont donné des définitions.")

        if not res["resultats"]:
            st.info("Aucune définition trouvée.")

        for i, r in enumerate(res["resultats"]):
            titre = f"{'★ MEILLEURE — ' if i == 0 else ''}{r['source']} — {len(r['definitions'])} déf."
            with st.expander(titre, expanded=True):   # toutes ouvertes
                st.markdown(f"🔗 [{r['url']}]({r['url']})")
                for n, df in enumerate(r["definitions"], 1):
                    st.markdown(f"{n}. {df}")

        if res["vides"]:
            with st.expander(f"❌ Sources sans résultat ({len(res['vides'])})"):
                for v in res["vides"]:
                    raison = f"erreur : {v['erreur']}" if v["erreur"] else "rien trouvé (page absente, bloquée ou sélecteur CSS qui ne match plus)"
                    lien = f" — [{v['url']}]({v['url']})" if v["url"] else ""
                    st.markdown(f"- **{v['source']}** : {raison}{lien}")

    c1, c2 = st.columns(2)
    c1.download_button("⬇️ JSON", json.dumps(
        [{"mot": r["mot"], "resultats": r["resultats"]} for r in sortie],
        ensure_ascii=False, indent=2), "definitions.json", "application/json")
    c2.download_button("⬇️ CSV", vers_csv(sortie), "definitions.csv", "text/csv")
