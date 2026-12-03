# Rapport de qualité des données

- Base : `sqlite:///data/velocite_legacy.db`
- Date : 2026-12-03 12:22
- Règles exécutées : 12 | OK : 0 | KO : 12 | Erreurs : 0

| Statut | Règle | Table | Dimension | Sévérité | Anomalies | Description |
|---|---|---|---|---|---:|---|
| KO | CLI_NOM_MANQUANT | clients | complétude | majeur | 5 | Nom du client absent (NULL ou vide) |
| KO | LOC_CLIENT_ORPHELIN | locations | intégrité | bloquant | 11 | Location rattachée à un client inexistant |
| KO | CLI_PRENOM_VIDE | clients | complétude | majeur | 4 | Prénom du client absent ou vide |
| KO | CLI_EMAIL_DOUBLON | clients | unicité | majeur | 15 | Adresse email en doublon (insensible à la casse et aux espaces) |
| KO | CLI_EMAIL_INVALIDE | clients | validité | majeur | 12 | Email sans structure minimale x@y.z |
| KO | CLI_DATE_INSC_FORMAT | clients | conformité | majeur | 50 | Date d'inscription ne respectant pas le format AAAA-MM-JJ |
| KO | CLI_DDN_INVRAISEMBLABLE | clients | validité | majeur | 6 | Date de naissance invraisemblable (avant 1900 ou après 2010) |
| KO | VELO_TYPE_HORS_REF | velos | conformité | majeur | 9 | Type de vélo hors référentiel officiel (classique, electrique, cargo) |
| KO | VELO_SERIE_DOUBLON | velos | unicité | bloquant | 4 | Numéro de série de vélo attribué à plusieurs vélos |
| KO | LOC_DATES_INCOHERENTES | locations | cohérence | bloquant | 8 | Location dont la date de fin est antérieure à la date de début |
| KO | LOC_MONTANT_ABERRANT | locations | validité | majeur | 10 | Montant de location négatif ou supérieur à 500 euros |
| KO | CLI_AGENCE_ORPHELIN | clients | intégrité | bloquant | 7 | Client rattaché à une agence inexistante |
