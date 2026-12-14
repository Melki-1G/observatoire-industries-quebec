# Observatoire des industries stratégiques du Québec

Analyse des secteurs industriels stratégiques du Québec (aérospatiale, matériel de transport, transport et
logistique, sciences de la vie, technologies numériques, biens de consommation) à partir des données publiques
de Statistique Canada, comparés à l'Ontario et au Canada.

**Python** · **SQL (SQLite)** · **Power BI** · **DAX** · **Excel**

![Vue d'ensemble du tableau de bord](docs/img/page1_vue_ensemble.png)

## Constats principaux

| | Constat | Chiffre clé |
|---|---|---|
| 1 | Les secteurs stratégiques croissent plus vite que l'économie québécoise | +11,9 % de PIB réel de 2019 à 2024, contre +7,8 % |
| 2 | Le numérique porte la croissance | +43,6 % de PIB réel de 2019 à 2024 (Ontario : +35,1 %) |
| 3 | Le Québec concentre l'aérospatiale canadienne | 61 % des salariés du secteur au Canada (2025) |
| 4 | L'aérospatiale vend plus, mais crée moins de valeur ajoutée qu'en 2019 | Livraisons 21,1 G$ en 2025 (+41 %), PIB réel 2024 −12,4 % |

L'analyse complète est dans la [note d'analyse](docs/note_analyse.md).

## Tableau de bord

Le rapport Power BI ([`powerbi/observatoire_industries_quebec.pbix`](powerbi/observatoire_industries_quebec.pbix))
compte trois pages. Un segment permet de passer du Québec à l'Ontario ou au Canada sur chacune.

| Page | Contenu |
|---|---|
| Vue d'ensemble | PIB réel, emploi et croissance des secteurs ; poids de chaque secteur ; évolution 2001-2024 |
| Emploi et productivité | PIB réel par salarié, part du Québec dans l'emploi canadien, emploi par secteur |
| Ventes manufacturières | Livraisons annuelles par secteur et variation sur un an, 2015-2024 |

| | |
|---|---|
| ![Emploi et productivité](docs/img/page2_emploi_productivite.png) | ![Ventes manufacturières](docs/img/page3_ventes_manufacturieres.png) |

## Architecture

```
Statistique Canada         Python (pandas)           SQLite                       Power BI
3 tableaux CSV      ->     extraction,         ->    schéma en étoile      ->     modèle sémantique,
(PIB, emploi,              nettoyage,                + 5 vues d'indicateurs       mesures DAX,
ventes)                    SCIAN -> secteurs         + contrôles d'intégrité      rapport de 3 pages
```

**Modèle de données** : trois tables de faits (`fait_pib`, `fait_emploi`, `fait_ventes`) reliées à trois
dimensions (`dim_industrie`, `dim_geo`, `dim_annee`).

| Dossier | Contenu |
|---|---|
| [`scripts/`](scripts) | Extraction et nettoyage (`01`), chargement SQL et contrôles d'intégrité (`02`), export du modèle pour Power BI (`03`) |
| [`sql/`](sql) | Schéma en étoile avec clés et index (`01_schema.sql`), vues d'indicateurs (`02_vues_indicateurs.sql`) |
| [`data/`](data) | Données nettoyées, base SQLite et indicateurs exportés |
| [`powerbi/`](powerbi) | Rapport Power BI (.pbix), classeur du modèle, [mesures DAX documentées](powerbi/mesures_dax.md) |
| [`docs/`](docs) | Note d'analyse et captures du tableau de bord |

## Indicateurs calculés

- **Part du PIB provincial** : poids de chaque secteur dans l'économie de la province
- **Croissance du PIB réel 2019-2024** : écart par rapport au niveau d'avant la pandémie
- **PIB réel par salarié** : productivité apparente du travail
- **Part du Québec dans l'emploi canadien** : concentration géographique d'un secteur
- **Ventes manufacturières et variation annuelle** : indicateur mensuel, plus récent que le PIB

## Reproduire l'analyse

1. Télécharger les tableaux entiers (format CSV, version française) dans `data/raw/` :
   [36-10-0402-01](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=3610040201) (PIB par industrie),
   [14-10-0202-01](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=1410020201) (emploi par industrie),
   [16-10-0048-01](https://www150.statcan.gc.ca/t1/tbl1/fr/tv.action?pid=1610004801) (ventes manufacturières).
2. Exécuter la chaîne de traitement :
   ```bash
   pip install -r requirements.txt
   python scripts/01_extraction_nettoyage.py data/raw data/clean
   python scripts/02_chargement_sql.py data/clean data/observatoire.db data/indicateurs
   python scripts/03_export_powerbi.py data/observatoire.db powerbi/observatoire_powerbi.xlsx
   ```
3. Ouvrir `powerbi/observatoire_industries_quebec.pbix`, ou importer `powerbi/observatoire_powerbi.xlsx` dans
   Power BI et recréer les relations et les [mesures DAX](powerbi/mesures_dax.md).

## Correspondance des secteurs

Les secteurs reprennent les trois directions de la Direction générale des transports, des sciences de la vie et
des technologies du ministère de l'Économie, de l'Innovation et de l'Énergie.

| Secteur | Codes SCIAN |
|---|---|
| Aérospatiale | 3364 |
| Matériel de transport terrestre et naval | 3361-3363, 3365, 3366, 3369 |
| Transport et logistique | 48-49 |
| Sciences de la vie | 3254, 3391 |
| Technologies numériques | 334, 5112/5132, 518, 5415 |
| Biens de consommation | 311, 312, 315-316, 337 |

## Limites

- **PIB réel seulement.** Le tableau 36-10-0402-01 est archivé : ses dollars courants s'arrêtent en 2021, ses
  dollars enchaînés de 2017 vont jusqu'en 2024. Les dollars enchaînés ne s'additionnent pas exactement : les totaux
  de secteur sont des approximations, et le tableau ne contient pas de total canadien.
- **Ventes en dollars courants.** Elles incluent l'effet des prix et ne se comparent pas directement au PIB réel.
- **Confidentialité.** Certaines industries ne sont pas publiées pour le Québec. Les vues SQL comptent ces trous,
  et les croissances ne sont calculées que pour des secteurs complets.
- **Emploi salarié.** L'enquête exclut les travailleurs autonomes : le PIB par salarié est une productivité apparente.
- **Couverture.** Les technologies environnementales n'ont pas de code SCIAN propre ; la R-D scientifique (5417)
  n'est pas retenue, car elle mêle toutes les disciplines.

## Sources et licence

Données : Statistique Canada, diffusées sous la
[Licence ouverte de Statistique Canada](https://www.statcan.gc.ca/fr/reference/licence).
Code : licence MIT.

---

**Melki-1G** · Baccalauréat en informatique de gestion, Université de Sherbrooke ·
[GitHub](https://github.com/Melki-1G)
