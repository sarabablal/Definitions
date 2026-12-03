
"""
Petite interface Streamlit pour definitions.py
Lancer avec :  streamlit run app.py
"""

import csv
import io
import json

import streamlit as st

from definitions import traiter, SOURCES


st.set_page_config(page_title="Définitions FR → FR", page_icon="📖")
st.title("Définitions français → français")
st.write(f"Cherche dans {len(SOURCES)} dictionnaires et garde la meilleure définition.")


# 1) Saisie des mots
texte = st.text_area("Mots (séparés par des virgules ou un par ligne)", height=100)
lancer = st.button("Chercher")


# 2) Recherche + affichage
if lancer:
    mots = [m.strip() for m in texte.replace("\n", ",").split(",") if m.strip()]

    if not mots:
        st.warning("Entre au moins un mot.")
    else:
        sortie = []
        for mot in mots:
            with st.spinner(f"Recherche de « {mot} »..."):
                res = traiter(mot)
            sortie.append(res)

            st.subheader(mot)
            if not res["source"]:
                st.error("Aucune définition trouvée.")
                continue

            st.caption(f"Source : {res['source']}")
            st.markdown(f"[{res['url']}]({res['url']})")
            for i, d in enumerate(res["definitions"], 1):
                st.write(f"{i}. {d}")

            # Voir ce que chaque dictionnaire a trouvé
            with st.expander("Voir toutes les sources"):
                for nom, r in res["toutes_les_sources"].items():
                    st.write(f"**{nom}** : {len(r['definitions'])} définition(s)")

        # 3) Téléchargement
        st.divider()

        st.download_button(
            "Télécharger en JSON",
            json.dumps(sortie, ensure_ascii=False, indent=2),
            file_name="definitions.json",
            mime="application/json",
        )

        tampon = io.StringIO()
        w = csv.writer(tampon)
        w.writerow(["mot", "source", "url", "definitions"])
        for r in sortie:
            w.writerow([r["mot"], r["source"], r["url"], " | ".join(r["definitions"])])
        st.download_button(
            "Télécharger en CSV",
            tampon.getvalue().encode("utf-8-sig"),
            file_name="definitions.csv",
            mime="text/csv",
        )
