"""
Étape 3 : export du modèle en étoile dans un classeur Excel, une feuille par table,
chaque feuille formatée comme un tableau Excel. Power BI en ligne importe ce classeur
d'un coup et retrouve les tables par leur nom.

Usage : python 03_export_powerbi.py <fichier_db> <fichier_xlsx>
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

DB = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/observatoire.db")
XLSX = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("powerbi/observatoire_powerbi.xlsx")

con = sqlite3.connect(DB)
tables = {
    "dim_industrie": pd.read_sql("SELECT * FROM dim_industrie ORDER BY secteur, code_scian", con),
    "dim_geo": pd.read_sql("SELECT * FROM dim_geo ORDER BY ordre", con),
    "dim_annee": pd.DataFrame({"annee": list(range(1997, 2027))}),
    "fait_pib": pd.read_sql("SELECT * FROM fait_pib ORDER BY geo, code_scian, annee", con),
    "fait_emploi": pd.read_sql("SELECT * FROM fait_emploi ORDER BY geo, code_scian, annee", con),
    "fait_ventes": pd.read_sql(
        "SELECT mois, CAST(substr(mois,1,4) AS INTEGER) AS annee, geo, code_scian, "
        "ventes_milliers, statut, confidentiel FROM fait_ventes ORDER BY geo, code_scian, mois", con),
}
con.close()
tables["fait_ventes"]["mois"] = pd.to_datetime(tables["fait_ventes"]["mois"])

ENTETE = PatternFill("solid", start_color="1F3864")
wb = Workbook()
wb.remove(wb.active)

# Feuille d'information en premier
info = wb.create_sheet("A_lire")
lignes = [
    ("Observatoire des industries stratégiques du Québec", True),
    ("Modèle en étoile pour Power BI : 3 dimensions (dim_*) et 3 tables de faits (fait_*).", False),
    ("", False),
    ("Sources (Statistique Canada, téléchargées le 11 décembre 2026) :", True),
    ("fait_pib : tableau 36-10-0402-01, PIB aux prix de base, millions de dollars enchaînés de 2017, 1997-2024", False),
    ("fait_emploi : tableau 14-10-0202-01, emploi salarié (EERH), personnes, 2001-2025", False),
    ("fait_ventes : tableau 16-10-0048-01, ventes de biens fabriqués, milliers de dollars courants, désaisonnalisées, 2015-01 à 2026-09", False),
    ("", False),
    ("Valeurs vides : donnée non publiée par Statistique Canada (statut x = confidentiel).", False),
    ("Relations : fait_*[code_scian] -> dim_industrie ; fait_*[geo] -> dim_geo ; fait_*[annee] -> dim_annee.", False),
]
for i, (texte, gras) in enumerate(lignes, start=1):
    c = info.cell(row=i, column=1, value=texte)
    c.font = Font(name="Arial", bold=gras, size=12 if i == 1 else 10)
info.column_dimensions["A"].width = 120

formats = {"pib_reel_millions": "#,##0.0", "emplois": "#,##0", "ventes_milliers": "#,##0", "mois": "yyyy-mm"}

for nom, df in tables.items():
    ws = wb.create_sheet(nom)
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else
                   (v.to_pydatetime() if isinstance(v, pd.Timestamp) else v) for v in row])
    for j, col in enumerate(df.columns, start=1):
        lettre = get_column_letter(j)
        h = ws.cell(row=1, column=j)
        h.font = Font(name="Arial", bold=True, color="FFFFFF")
        h.fill = ENTETE
        h.alignment = Alignment(horizontal="center")
        largeur = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) if len(df) else len(col)
        ws.column_dimensions[lettre].width = min(max(largeur + 2, 10), 60)
        for cell in ws.iter_rows(min_row=2, min_col=j, max_col=j):
            cell[0].font = Font(name="Arial", size=10)
            if col in formats:
                cell[0].number_format = formats[col]
    ref = f"A1:{get_column_letter(len(df.columns))}{len(df) + 1}"
    t = Table(displayName=nom, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(t)
    ws.freeze_panes = "A2"

wb.properties.creator = "Melki-1G"
wb.properties.lastModifiedBy = "Melki-1G"
wb.properties.title = "Observatoire des industries stratégiques du Québec"

XLSX.parent.mkdir(parents=True, exist_ok=True)
wb.save(XLSX)
print("Classeur :", XLSX, {k: len(v) for k, v in tables.items()})
