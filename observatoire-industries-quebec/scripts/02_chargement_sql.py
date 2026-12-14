"""
Étape 2 : chargement des données nettoyées dans une base SQLite (schéma en étoile),
création des vues d'indicateurs, puis export des indicateurs en CSV.

Usage : python 02_chargement_sql.py <dossier_clean> <fichier_db> <dossier_indicateurs>
"""
import math
import sqlite3
import sys
from pathlib import Path

import pandas as pd

CLEAN = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/clean")
DB = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("data/observatoire.db")
OUT = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("data/indicateurs")
SQL = Path(__file__).resolve().parent.parent / "sql"
OUT.mkdir(parents=True, exist_ok=True)

con = sqlite3.connect(DB)
con.create_function("POWER", 2, lambda x, y: None if x is None or x <= 0 else math.pow(x, y))
con.executescript((SQL / "01_schema.sql").read_text(encoding="utf-8"))

dim = pd.read_csv(CLEAN / "dim_industrie.csv", dtype=str)
pib = pd.read_csv(CLEAN / "pib_industrie.csv", dtype={"code_scian": str})
emp = pd.read_csv(CLEAN / "emploi_industrie.csv", dtype={"code_scian": str})
ven = pd.read_csv(CLEAN / "ventes_manufacturieres.csv", dtype={"code_scian": str})

geo = pd.DataFrame({"geo": ["Québec", "Ontario", "Canada"], "ordre": [1, 2, 3]})
for df in (pib, emp, ven):
    df["confidentiel"] = df["confidentiel"].astype(bool).astype(int)
    df["statut"] = df["statut"].fillna("")

dim.to_sql("dim_industrie", con, if_exists="append", index=False)
geo.to_sql("dim_geo", con, if_exists="append", index=False)
pib.to_sql("fait_pib", con, if_exists="append", index=False)
emp.to_sql("fait_emploi", con, if_exists="append", index=False)
ven["mois"] = pd.to_datetime(ven["mois"]).dt.strftime("%Y-%m-01")
ven.to_sql("fait_ventes", con, if_exists="append", index=False)

con.executescript((SQL / "02_vues_indicateurs.sql").read_text(encoding="utf-8"))
con.commit()

# Contrôles d'intégrité : aucune ligne de fait sans industrie ni géographie connues.
for table in ("fait_pib", "fait_emploi", "fait_ventes"):
    orphelins = con.execute(
        f"SELECT COUNT(*) FROM {table} f LEFT JOIN dim_industrie d USING (code_scian) "
        f"LEFT JOIN dim_geo g USING (geo) WHERE d.code_scian IS NULL OR g.geo IS NULL").fetchone()[0]
    assert orphelins == 0, f"{table} : {orphelins} lignes orphelines"
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table:12s} {n:6d} lignes, intégrité OK")

# Export des vues d'indicateurs en CSV.
exports = {
    "ind_pib_secteur": "SELECT * FROM v_pib_secteur ORDER BY geo, secteur, annee",
    "ind_emploi_secteur": "SELECT * FROM v_emploi_secteur ORDER BY geo, secteur, annee",
    "ind_productivite": "SELECT * FROM v_productivite_secteur ORDER BY geo, secteur, annee",
    "ind_croissance_2019_2024": "SELECT * FROM v_croissance_pib_2019_2024 ORDER BY geo, secteur",
    "ind_ventes_annuelles": "SELECT * FROM v_ventes_secteur_annuelles ORDER BY geo, secteur, annee",
}
for nom, requete in exports.items():
    df = pd.read_sql(requete, con)
    df.to_csv(OUT / f"{nom}.csv", index=False, encoding="utf-8-sig")
    print(f"export {nom}.csv ({len(df)} lignes)")
con.close()
