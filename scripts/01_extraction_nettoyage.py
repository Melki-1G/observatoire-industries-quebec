"""
Observatoire des industries stratégiques du Québec
Étape 1 : extraction et nettoyage des tableaux de Statistique Canada.

Entrées (dossier data/raw, téléchargés depuis Statistique Canada, version française) :
  - 36100402.csv : PIB aux prix de base par industrie, provinces et territoires (annuel)
  - 14100202.csv : Emploi selon l'industrie, données annuelles (EERH)
  - 16100048.csv : Ventes des industries manufacturières selon l'industrie et la province (mensuel)

Sorties (dossier data/clean) : un CSV « long » par source, limité au Québec, à l'Ontario
et au Canada, et aux industries des secteurs suivis par la DGTSVT.

Usage : python 01_extraction_nettoyage.py <dossier_raw> <dossier_clean>
"""
import re
import sys
from pathlib import Path

import pandas as pd

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/raw")
CLEAN = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/clean")
CLEAN.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Correspondance industries (codes SCIAN) -> secteurs de la DGTSVT.
# Seules des industries « feuilles » sont retenues pour éviter les doubles comptes.
# ---------------------------------------------------------------------------
SECTEURS = {
    # code SCIAN : (secteur, direction DGTSVT)
    "3364": ("Aérospatiale", "Aérospatiale, équipements de transport et logistique"),
    "336Y": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3361": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3362": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3363": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3365": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3366": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "3369": ("Matériel de transport terrestre et naval", "Aérospatiale, équipements de transport et logistique"),
    "48-49": ("Transport et logistique", "Aérospatiale, équipements de transport et logistique"),
    "3254": ("Sciences de la vie", "Sciences de la vie et technologies environnementales"),
    "3391": ("Sciences de la vie", "Sciences de la vie et technologies environnementales"),
    "334": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "5112": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "5132": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "5415": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "518": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "518,5182": ("Technologies numériques", "Biens de consommation et technologies numériques"),
    "311": ("Biens de consommation", "Biens de consommation et technologies numériques"),
    "312": ("Biens de consommation", "Biens de consommation et technologies numériques"),
    "31B": ("Biens de consommation", "Biens de consommation et technologies numériques"),
    "315": ("Biens de consommation", "Biens de consommation et technologies numériques"),
    "316": ("Biens de consommation", "Biens de consommation et technologies numériques"),
    "337": ("Biens de consommation", "Biens de consommation et technologies numériques"),
}

# Industries retenues par source (certains codes n'existent que dans une source).
CODES_PIB = ["3364", "336Y", "3365", "3366", "3369", "48-49", "3254", "3391",
             "334", "5112", "5415", "518", "311", "312", "31B", "337"]
CODES_EMPLOI = ["3364", "3361", "3362", "3363", "3365", "3366", "3369", "48-49", "3254", "3391",
                "334", "5132", "5415", "518,5182", "311", "312", "315", "316", "337"]
CODES_VENTES = ["3364", "3361", "3362", "3363", "3365", "3366", "3369", "3254", "3391",
                "334", "311", "312", "315", "316", "337"]

# Totaux de référence (pour calculer des parts).
TOTAL_PIB = "T001"            # Ensemble des industries
TOTAL_EMPLOI = "00-91N"       # Ensemble des industries incluant les entreprises non classifiées
TOTAL_VENTES = "31-33"        # Fabrication

GEO_PROVINCES = ["Québec", "Ontario"]
GEO_LABEL = {"Québec": "Québec", "Ontario": "Ontario", "Canada": "Canada"}

CODE_RE = re.compile(r"\[([^\]]+)\]\s*$")


def extraire_code(libelle: str):
    m = CODE_RE.search(str(libelle))
    return m.group(1) if m else None


def nettoyer_libelle(libelle: str) -> str:
    return CODE_RE.sub("", str(libelle)).strip()


def lire(fichier: Path, colonnes, filtre):
    morceaux = []
    for chunk in pd.read_csv(fichier, sep=";", usecols=colonnes, dtype=str,
                             chunksize=400_000, encoding="utf-8-sig"):
        morceaux.append(filtre(chunk))
    return pd.concat(morceaux, ignore_index=True)


def valeur_numerique(df):
    df["valeur"] = pd.to_numeric(df["VALEUR"], errors="coerce")
    df["statut"] = df["STATUS"].fillna("")
    df["confidentiel"] = df["statut"].str.contains("x")
    return df


# ---------------------------------------------------------------------------
# 1. PIB par industrie (36-10-0402-01) — millions de dollars enchaînés de 2017
#    Ce tableau est archivé : les dollars courants s'arrêtent en 2021, mais les dollars
#    enchaînés (PIB réel) vont jusqu'en 2024. On retient donc le PIB réel.
#    Le tableau n'a pas de ligne « Canada » et les dollars enchaînés ne s'additionnent pas :
#    la comparaison porte sur le Québec et l'Ontario.
# ---------------------------------------------------------------------------
SCIAN = "Système de classification des industries de l'Amérique du Nord (SCIAN)"
cols = ["PÉRIODE DE RÉFÉRENCE", "GÉO", "Prix", SCIAN, "VALEUR", "STATUS"]
pib = lire(RAW / "36100402.csv", cols,
           lambda c: c[(c["Prix"] == "Dollars enchaînés (2017)") & c["GÉO"].isin(GEO_PROVINCES)])
pib["code_scian"] = pib[SCIAN].map(extraire_code)
pib = pib[pib["code_scian"].isin(CODES_PIB + [TOTAL_PIB])].copy()
pib = valeur_numerique(pib)
pib["annee"] = pib["PÉRIODE DE RÉFÉRENCE"].astype(int)
pib_out = pib.rename(columns={"GÉO": "geo", "valeur": "pib_reel_millions"})[
    ["annee", "geo", "code_scian", "pib_reel_millions", "statut", "confidentiel"]]
pib_out.to_csv(CLEAN / "pib_industrie.csv", index=False)
print("PIB :", len(pib_out), "lignes,", pib_out["annee"].min(), "à", pib_out["annee"].max())

# ---------------------------------------------------------------------------
# 2. Emploi salarié (14-10-0202-01) — personnes, ensemble des salariés
# ---------------------------------------------------------------------------
cols = ["PÉRIODE DE RÉFÉRENCE", "GÉO", "Type de salariés", SCIAN, "VALEUR", "STATUS"]
emp = lire(RAW / "14100202.csv", cols,
           lambda c: c[(c["Type de salariés"] == "Ensemble des salariés")
                       & c["GÉO"].isin(GEO_PROVINCES + ["Canada"])])
emp["code_scian"] = emp[SCIAN].map(extraire_code)
emp = emp[emp["code_scian"].isin(CODES_EMPLOI + [TOTAL_EMPLOI])].copy()
emp = valeur_numerique(emp)
emp["annee"] = emp["PÉRIODE DE RÉFÉRENCE"].astype(int)
emp_out = emp.rename(columns={"GÉO": "geo", "valeur": "emplois"})[
    ["annee", "geo", "code_scian", "emplois", "statut", "confidentiel"]]
emp_out.to_csv(CLEAN / "emploi_industrie.csv", index=False)
print("Emploi :", len(emp_out), "lignes,", emp_out["annee"].min(), "à", emp_out["annee"].max())

# ---------------------------------------------------------------------------
# 3. Ventes manufacturières (16-10-0048-01) — milliers de dollars, désaisonnalisées
#    Pas de ligne « Canada » dans ce tableau : on compare le Québec et l'Ontario.
# ---------------------------------------------------------------------------
cols = ["PÉRIODE DE RÉFÉRENCE", "GÉO", "Désaisonnalisation", SCIAN, "VALEUR", "STATUS"]
ven = lire(RAW / "16100048.csv", cols,
           lambda c: c[(c["Désaisonnalisation"] == "Désaisonnalisé")
                       & (c["PÉRIODE DE RÉFÉRENCE"] >= "2015-01")])
ven["code_scian"] = ven[SCIAN].map(extraire_code)
ven = ven[ven["code_scian"].isin(CODES_VENTES + [TOTAL_VENTES])].copy()
ven = valeur_numerique(ven)
ven["mois"] = pd.to_datetime(ven["PÉRIODE DE RÉFÉRENCE"] + "-01")
ven_out = ven[ven["GÉO"].isin(GEO_PROVINCES)][["mois", "GÉO", "code_scian", "valeur", "statut", "confidentiel"]]
ven_out = ven_out.rename(columns={"GÉO": "geo", "valeur": "ventes_milliers"})
ven_out.to_csv(CLEAN / "ventes_manufacturieres.csv", index=False)
print("Ventes :", len(ven_out), "lignes,", ven_out["mois"].min().date(), "à", ven_out["mois"].max().date())

# ---------------------------------------------------------------------------
# 4. Dimension industrie (libellés + secteur DGTSVT)
# ---------------------------------------------------------------------------
libelles = pd.concat([
    pib[[SCIAN, "code_scian"]], emp[[SCIAN, "code_scian"]], ven[[SCIAN, "code_scian"]]
]).drop_duplicates("code_scian")
libelles["industrie"] = libelles[SCIAN].map(nettoyer_libelle)
libelles["secteur"] = libelles["code_scian"].map(lambda c: SECTEURS.get(c, ("Total", ""))[0])
libelles["direction_dgtsvt"] = libelles["code_scian"].map(lambda c: SECTEURS.get(c, ("", "Toutes"))[1])
libelles[["code_scian", "industrie", "secteur", "direction_dgtsvt"]].sort_values(
    ["secteur", "code_scian"]).to_csv(CLEAN / "dim_industrie.csv", index=False)
print("Industries :", len(libelles))
