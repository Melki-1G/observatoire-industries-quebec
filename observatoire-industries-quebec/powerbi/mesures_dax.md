# Mesures DAX du rapport

Le modèle sémantique est un schéma en étoile : trois tables de faits (`fait_pib`, `fait_emploi`, `fait_ventes`)
reliées à trois dimensions (`dim_industrie`, `dim_geo`, `dim_annee`) par des relations plusieurs-à-un,
filtrées dans un seul sens.

Les mesures excluent les lignes « Total » de `dim_industrie` pour que les secteurs puissent être agrégés,
et récupèrent ces totaux séparément pour calculer des parts.

## PIB réel (tableau 36-10-0402-01, millions de dollars enchaînés de 2017)

```dax
PIB réel (M$) = SUM ( fait_pib[pib_reel_millions] )

PIB réel secteurs (M$) =
CALCULATE ( [PIB réel (M$)], KEEPFILTERS ( dim_industrie[secteur] <> "Total" ) )

PIB réel secteurs (G$) = ROUND ( DIVIDE ( [PIB réel secteurs (M$)], 1000 ), 1 )

PIB réel total province (M$) =
CALCULATE ( [PIB réel (M$)], REMOVEFILTERS ( dim_industrie ), dim_industrie[code_scian] = "T001" )

Part du PIB provincial =
DIVIDE ( [PIB réel secteurs (M$)], [PIB réel total province (M$)] )

Croissance PIB réel 2019-2024 =
VAR pib2019 = CALCULATE ( [PIB réel secteurs (M$)], REMOVEFILTERS ( dim_annee ), dim_annee[annee] = 2019 )
VAR pib2024 = CALCULATE ( [PIB réel secteurs (M$)], REMOVEFILTERS ( dim_annee ), dim_annee[annee] = 2024 )
VAR ratio = DIVIDE ( pib2024, pib2019 )
RETURN IF ( NOT ISBLANK ( ratio ), ratio - 1 )
```

## Emploi salarié (tableau 14-10-0202-01, personnes)

```dax
Emplois salariés = SUM ( fait_emploi[emplois] )

Emplois secteurs =
CALCULATE ( [Emplois salariés], KEEPFILTERS ( dim_industrie[secteur] <> "Total" ) )

Emploi total province =
CALCULATE ( [Emplois salariés], REMOVEFILTERS ( dim_industrie ), dim_industrie[code_scian] = "00-91N" )

Part de l'emploi provincial = DIVIDE ( [Emplois secteurs], [Emploi total province] )

Part du Québec dans l'emploi canadien =
DIVIDE (
    CALCULATE ( [Emplois secteurs], dim_geo[geo] = "Québec" ),
    CALCULATE ( [Emplois secteurs], dim_geo[geo] = "Canada" )
)

PIB réel par salarié ($ de 2017) =
DIVIDE ( [PIB réel secteurs (M$)] * 1000000, [Emplois secteurs] )
```

## Ventes manufacturières (tableau 16-10-0048-01, désaisonnalisées)

```dax
Ventes manufacturières (M$) = DIVIDE ( SUM ( fait_ventes[ventes_milliers] ), 1000 )

Ventes année précédente (M$) =
VAR an = MAX ( dim_annee[annee] )
RETURN CALCULATE ( [Ventes manufacturières (M$)], REMOVEFILTERS ( dim_annee ), dim_annee[annee] = an - 1 )

Ventes, variation annuelle =
VAR prec = [Ventes année précédente (M$)]
RETURN IF ( NOT ISBLANK ( prec ), DIVIDE ( [Ventes manufacturières (M$)], prec ) - 1 )
```

## Choix de conception

- **Filtres d'année au niveau des visuels.** Les cartes du PIB et de l'emploi n'ont pas la même dernière année
  publiée (2024 et 2025) ; un filtre de page les rendrait incompatibles.
- **Valeurs non publiées.** Une valeur vide est une donnée confidentielle de Statistique Canada. Un total de
  secteur qui en contient est sous-estimé ; les vues SQL `v_pib_secteur` et `v_emploi_secteur` comptent ces
  trous dans la colonne `industries_non_publiees`.
- **Année incomplète.** Les ventes de 2026 s'arrêtent en septembre ; la variation annuelle n'est lue que pour
  des années complètes.
