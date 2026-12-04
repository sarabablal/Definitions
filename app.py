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


@st.cache_data(show_spinner=False, ttl=3600)
def chercher_source(nom, mot):
    try:
        return d.chercher(nom, mot)
    except Exception as e:
        return "", []


def traiter_mot(mot, sources, barre, texte, base, part):
    trouves = []
    for i, nom in enumerate(sources):
        texte.text(f"« {mot} » → {nom}...")
        url, defs = chercher_source(nom, mot)
        if defs:
            trouves.append({"source": nom, "url": url, "definitions": defs})
        barre.progress(min(1.0, base + part * (i + 1) / len(sources)))
        time.sleep(d.DELAI)
    random.shuffle(trouves)
    trouves.sort(key=lambda r: d.score(r["definitions"]), reverse=True)
    return {"mot": mot, "resultats": trouves}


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
    st.caption(f"≈ {d.DELAI} s de pause entre chaque site (pour ne pas surcharger les serveurs).")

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
        if not res["resultats"]:
            st.info("Aucune définition trouvée dans les sources choisies.")
            continue
        for i, r in enumerate(res["resultats"]):
            titre = f"{'★ ' if i == 0 else ''}{r['source']} — {len(r['definitions'])} déf."
            with st.expander(titre, expanded=(i == 0)):
                st.markdown(f"🔗 [{r['url']}]({r['url']})")
                for n, df in enumerate(r["definitions"], 1):
                    st.markdown(f"{n}. {df}")

    c1, c2 = st.columns(2)
    c1.download_button("⬇️ JSON", json.dumps(sortie, ensure_ascii=False, indent=2),
                       "definitions.json", "application/json")
    c2.download_button("⬇️ CSV", vers_csv(sortie), "definitions.csv", "text/csv")
