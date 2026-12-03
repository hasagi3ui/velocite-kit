# Compte rendu TD 1 — Évaluer la qualité de la base VéloCité (BDOE647)

**Dépôt GitHub :** https://github.com/hasagi3ui/velocite-kit

---

## 1. Annexe A — Fiche d'anomalies (Base `velocite_legacy`)

| ID | Table.colonne | Dimension | Description | Nb | Exemple | Sévérité |
| :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **A01** | `clients.nom` | complétude | Nom du client absent (`NULL`) | 5 | `id 88: NULL` | majeur |
| **A02** | `clients.prenom` | complétude | Prénom du client vide (`''`) | 4 | `id 45: ''` | majeur |
| **A03** | `clients.date_inscription` | conformité | Format de date hétérogène hors `AAAA-MM-JJ` (`JJ/MM/AAAA` et `AAAAMMJJ`) | 50 | `01/11/2022`, `20180821` | majeur |
| **A04** | `clients.email` | unicité | Doublons d'adresse email après normalisation casse/espaces | 15 | `agnes.barbe455@free.fr` (x2) | majeur |
| **A05** | `clients.email` | validité | Email sans structure minimale `x@y.z` | 12 | `id 185: lucie.guerin185@gmail` | majeur |
| **A06** | `clients.email` | conformité | Espaces parasites en début ou fin d'email | 8 | `LENGTH(email) <> LENGTH(TRIM(email))` | mineur |
| **A07** | `clients.telephone` | conformité | Format hors 10 chiffres commençant par `0` (`+33...` ou espaces) | 45 | `id 4: +33648982372` | mineur |
| **A08** | `velos.type_velo` | conformité | Type de vélo hors référentiel (`VAE`, `elec`, `vtc`) | 9 | `vtc` (6), `VAE` (2), `elec` (1) | majeur |
| **A09** | `clients.id_agence` | intégrité | Référence vers une agence inexistante (orphelin) | 7 | `id_agence` inexistant | bloquant |
| **A10** | `locations.id_client` | intégrité | Location rattachée à un client inexistant (orphelin) | 11 | `id_client` inexistant | bloquant |
| **A11** | `locations.id_velo` | intégrité | Location rattachée à un vélo inexistant (orphelin) | 6 | `id_velo` inexistant | bloquant |
| **A12** | `locations.date_fin` | cohérence | Date de fin antérieure à la date de début (`date_fin < date_debut`) | 8 | `date_fin < date_debut` | bloquant |
| **A13** | `locations.montant` | validité | Montant négatif ou aberrant (`< 0` ou `> 500 €`) | 10 | `-34.12 €`, `9999.99 €` | majeur |
| **A14** | `locations.montant` | cohérence | Location terminée (`date_fin` renseignée) sans montant (`NULL`) | 5 | `date_fin NOT NULL` et `montant NULL` | majeur |
| **A15** | `clients.nom` | conformité | Mauvais encodage UTF-8/Latin-1 (mojibake `Ã`) | 10 | `id 27: FrÃ©dÃ©rique` | mineur |
| **A16** | `clients.date_naissance` | validité | Date de naissance invraisemblable (`< 1900` ou future `> 2010`) | 6 | `id 26: 1875-07-04`, `id 51: 2030-01-15` | majeur |
| **A17** | `velos.numero_serie` | unicité | Numéro de série de vélo en doublon | 4 | `VC-2018-00090` (x2) | bloquant |

*(Note Q8 : les 20 locations avec `date_fin IS NULL` et `montant IS NULL` correspondent à des locations en cours et non à une anomalie, contrairement aux 5 locations terminées sans montant).*

---

## 2. Réponses à la Partie 3 — Données synthétiques et cas aux limites

### 2.1 Ce que nos règles détectent vs ce qui leur échappe
* **Cas détectés :**
  * Les noms manquants (`CLI_NOM_MANQUANT` : 2 cas détectés).
  * Les emails invalides sans structure `x@y.z` (`CLI_EMAIL_INVALIDE` : 1 cas détecté).
  * Les clients rattachés à une agence inexistante (`CLI_AGENCE_ORPHELIN` : 2 cas détectés).
* **Cas qui échappent aux règles :**
  * Les dates calendaires impossibles respectant le masque `AAAA-MM-JJ` (ex. `2003-02-30`).
  * Le dépassement de capacité d'une colonne (`nom` de 101 caractères pour un `VARCHAR(100)`).
  * Les problèmes d'encodage (`Ã©`), les formats de téléphone non normalisés et l'incohérence chronologique entre `date_naissance` et `date_inscription`.

### 2.2 Pourquoi la date `2003-02-30` pose problème et comment la détecter
Elle valide le contrôle syntaxique `LIKE '____-__-__'`, mais correspond à un jour inexistant (30 février), ce qui provoquera une erreur de cast lors de l'insertion dans un champ `DATE` sous PostgreSQL. On peut la détecter en testant la validité calendaire via une fonction de conversion (`DATE(date_naissance) IS NULL` en SQLite ou `STR_TO_DATE(date_naissance, '%Y-%m-%d') IS NULL` en MySQL).

### 2.3 Nom de 101 caractères dans un `VARCHAR(100)` (SQLite vs MySQL)
SQLite utilise un typage dynamique (*type affinity*) et n'applique pas de contrainte de longueur sur les `VARCHAR(n)`. À l'inverse, MySQL (en mode strict par défaut) rejette la ligne avec une erreur `Data too long for column`. Cela montre que les tests sur SQLite ne suffisent pas et qu'il faut valider la migration sur un moteur relationnel strict proche de la cible (PostgreSQL/MySQL).

### 2.4 Pourquoi utiliser une graine fixe (`--seed`)
L'option `--seed` garantit la reproductibilité déterministe du jeu de données généré : chaque exécution produit exactement les mêmes enregistrements et les mêmes cas aux limites, permettant de vérifier de façon fiable la non-régression des règles de qualité.