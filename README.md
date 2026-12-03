# Kit VéloCité – BDOE647 Tests d'intégration & migrations de données

VéloCité, réseau de location de vélos de l'Hérault, migre son système historique
(MySQL, sans contraintes) vers une nouvelle base PostgreSQL. Ce kit fournit les deux
environnements utilisés pendant tout le module.

| Service | Technologie | Accès depuis votre poste |
|---|---|---|
| Base source (legacy) | MySQL 8.4 | `localhost:3307` – base `velocite_legacy` – `velocite` / `velocite` |
| Base cible | PostgreSQL 16 | `localhost:5433` – base `velocite` – `velocite` / `velocite` |
| Adminer (interface web) | Adminer 4 | http://localhost:8080 |

## 1. Démarrer les environnements (Docker)

```bash
docker compose up -d
docker compose ps          # attendre l'état "healthy" sur source et cible
```

Pour repartir de zéro (recharge complète des données) : `docker compose down -v` puis `docker compose up -d`.

Dans Adminer : système **MySQL**, serveur **source**, ou système **PostgreSQL**, serveur **cible**.

## 2. Installer les outils Python

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate    macOS / Linux : source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Lancer les contrôles qualité

```bash
python scripts/check_quality.py --db-url "mysql+pymysql://velocite:velocite@localhost:3307/velocite_legacy"
```

Le rapport est écrit dans `reports/rapport_qualite.md`. Les règles sont dans `rules/regles_qualite.yml`.

## Variante sans Docker (secours)

La même base legacy est fournie en SQLite dans `data/velocite_legacy.db` :

```bash
python scripts/check_quality.py --db-url "sqlite:///data/velocite_legacy.db"
```

Vous pouvez l'explorer avec DB Browser for SQLite ou l'extension SQLite de VS Code.

## Données synthétiques

```bash
python scripts/generate_synthetic.py --rows 50 --csv data/clients_synthetiques.csv --sqlite data/synthetique.db
python scripts/check_quality.py --db-url "sqlite:///data/synthetique.db" --table clients --report reports/rapport_synthetique.md
```

## Contenu

```
docker-compose.yml          environnements source / cible / adminer
source/                     script de création + chargement de la base legacy (MySQL)
target/                     schéma cible (PostgreSQL), vide en séance 1
data/velocite_legacy.db     base legacy au format SQLite (variante sans Docker)
rules/regles_qualite.yml    règles de qualité (2 exemples, à compléter)
scripts/check_quality.py    exécute les règles et produit le rapport
scripts/generate_synthetic.py  génère des clients synthétiques (Faker) et des cas aux limites
```
