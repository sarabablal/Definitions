"""
Petite interface Streamlit pour definitions.py
Lancer avec :  streamlit run app.py
"""

import csv
import io
import json

import streamlit as st

from definitions import traiter, SOURCES, diagnostic


st.set_page_config(page_title="Définitions FR → FR", page_icon="📖")
st.title("Définitions français → français")
st.write(
    f"Cherche dans {len(SOURCES)} dictionnaires. Chaque source est affichée "
    "avec son lien exact et ses définitions ; la meilleure est marquée ★."
)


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
            if not res["resultats"]:
                st.error("Aucune définition trouvée dans les sources.")
                continue

            for i, r in enumerate(res["resultats"]):
                titre = f"★ {r['source']} (meilleure)" if i == 0 else r["source"]
                titre += f" : {len(r['definitions'])} définition(s)"
                with st.expander(titre, expanded=(i == 0)):
                    st.markdown(f"**Lien :** [{r['url']}]({r['url']})")
                    for n, d in enumerate(r["definitions"], 1):
                        st.write(f"{n}. {d}")

        # 3) Téléchargement
        st.divider()

        st.download_button(
            "Télécharger en JSON",
            json.dumps(sortie, ensure_ascii=False, indent=2),
            file_name="definitions.json",
            mime="application/json",
        )

        # CSV : une ligne par (mot, source) -> chaque lien avec SES définitions
        tampon = io.StringIO()
        w = csv.writer(tampon)
        w.writerow(["mot", "meilleure", "source", "lien", "definitions"])
        for res in sortie:
            for i, r in enumerate(res["resultats"]):
                w.writerow([
                    res["mot"],
                    "oui" if i == 0 else "",
                    r["source"],
                    r["url"],
                    " | ".join(r["definitions"]),
                ])
        st.download_button(
            "Télécharger en CSV",
            tampon.getvalue().encode("utf-8-sig"),
            file_name="definitions.csv",
            mime="text/csv",
        )


# 4) Mode diagnostic (pour voir quels sites bloquent l'app)
st.divider()
if st.checkbox("Mode diagnostic"):
    mot_test = st.text_input("Mot à tester", "discipline")
    if st.button("Tester les sites"):
        for nom, etat in diagnostic(mot_test).items():
            st.write(f"**{nom}** : {etat}")
