"""Génère des clients synthétiques (Faker) : cas nominaux + cas aux limites.

Les données synthétiques remplacent les données de production dans les tests :
aucune donnée personnelle réelle n'est copiée, et l'on maîtrise exactement
les cas limites que l'on veut éprouver.

Exemples :
    python scripts/generate_synthetic.py --rows 50 --csv data/clients_synthetiques.csv
    python scripts/generate_synthetic.py --rows 50 --sqlite data/synthetique.db
    python scripts/check_quality.py --db-url sqlite:///data/synthetique.db --table clients
"""

from __future__ import annotations

import argparse
import csv
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

COLONNES = [
    "id_client",
    "nom",
    "prenom",
    "email",
    "telephone",
    "date_naissance",
    "date_inscription",
    "id_agence",
    "cas_de_test",
]
NB_AGENCES = 8

# Cas aux limites : (nom du cas, valeurs qui écrasent la ligne nominale).
CAS_LIMITES: list[tuple[str, dict[str, object]]] = [
    ("nom_longueur_max_100", {"nom": "N" * 100}),
    ("nom_trop_long_101", {"nom": "N" * 101}),
    ("nom_unicode", {"nom": "Øster-Łukasz Zoë", "prenom": "Ñandú"}),
    ("nom_emoji", {"prenom": "Lou 🚲"}),
    ("nom_apostrophe", {"nom": "O'Connor", "prenom": "Anne-Sophie"}),
    ("nom_injection_sql", {"nom": "Robert'); DROP TABLE clients;--"}),
    ("nom_vide", {"nom": ""}),
    ("nom_espaces_seuls", {"nom": "   "}),
    ("email_null", {"email": None}),
    ("email_sans_arobase", {"email": "jean.dupont.gmail.com"}),
    ("email_majuscules", {"email": "JEAN.DUPONT@GMAIL.COM"}),
    ("date_naissance_borne_1900", {"date_naissance": "1900-01-01"}),
    ("date_naissance_bissextile", {"date_naissance": "2000-02-29"}),
    ("date_naissance_impossible", {"date_naissance": "2003-02-30"}),
    ("date_inscription_future", {"date_inscription": (date.today() + timedelta(days=365)).isoformat()}),
    ("telephone_trop_long", {"telephone": "061234567890"}),
    ("agence_zero", {"id_agence": 0}),
    ("agence_negative", {"id_agence": -1}),
]


def generer(nb_nominaux: int, seed: int) -> list[dict[str, object]]:
    """Renvoie nb_nominaux lignes nominales suivies de toutes les lignes aux limites."""
    if nb_nominaux < 1:
        raise ValueError("Il faut au moins une ligne nominale")
    rng = random.Random(seed)
    fake = Faker("fr_FR")
    fake.seed_instance(seed)

    def nominal(i: int) -> dict[str, object]:
        return {
            "id_client": i,
            "nom": fake.last_name(),
            "prenom": fake.first_name(),
            "email": f"client{i}@{fake.free_email_domain()}",
            "telephone": "06" + "".join(str(rng.randint(0, 9)) for _ in range(8)),
            "date_naissance": fake.date_between(date(1950, 1, 1), date(2005, 12, 31)).isoformat(),
            "date_inscription": fake.date_between(date(2018, 1, 1), date(2025, 12, 31)).isoformat(),
            "id_agence": rng.randint(1, NB_AGENCES),
            "cas_de_test": "nominal",
        }

    lignes = [nominal(i) for i in range(1, nb_nominaux + 1)]
    for k, (cas, surcharges) in enumerate(CAS_LIMITES, start=nb_nominaux + 1):
        ligne = nominal(k)
        ligne.update(surcharges)
        ligne["cas_de_test"] = cas
        lignes.append(ligne)
    return lignes


def ecrire_csv(lignes: list[dict[str, object]], chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    with chemin.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLONNES, delimiter=";")
        writer.writeheader()
        writer.writerows(lignes)


def ecrire_sqlite(lignes: list[dict[str, object]], chemin: Path) -> None:
    """Crée une base SQLite (tables agences + clients) au schéma de la base legacy."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.unlink(missing_ok=True)
    conn = sqlite3.connect(chemin)
    try:
        with conn:
            conn.execute(
                "CREATE TABLE agences (id_agence INT NOT NULL PRIMARY KEY, nom VARCHAR(100), "
                "ville VARCHAR(60), code_postal VARCHAR(10))"
            )
            conn.executemany(
                "INSERT INTO agences VALUES (?, ?, ?, ?)",
                [(i, f"Agence {i}", "Sète", "34200") for i in range(1, NB_AGENCES + 1)],
            )
            conn.execute(
                "CREATE TABLE clients (id_client INT NOT NULL PRIMARY KEY, nom VARCHAR(100), "
                "prenom VARCHAR(100), email VARCHAR(150), telephone VARCHAR(20), date_naissance VARCHAR(20), "
                "date_inscription VARCHAR(20), id_agence INT, cas_de_test VARCHAR(40))"
            )
            conn.executemany(
                f"INSERT INTO clients ({', '.join(COLONNES)}) VALUES ({', '.join('?' * len(COLONNES))})",
                [tuple(ligne[c] for c in COLONNES) for ligne in lignes],
            )
    finally:
        conn.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rows", type=int, default=50, help="Nombre de lignes nominales")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--csv", type=Path, help="Fichier CSV de sortie (séparateur ;)")
    parser.add_argument("--sqlite", type=Path, help="Base SQLite de sortie")
    args = parser.parse_args(argv)
    if args.csv is None and args.sqlite is None:
        parser.error("indiquez au moins --csv ou --sqlite")

    lignes = generer(args.rows, args.seed)
    if args.csv:
        ecrire_csv(lignes, args.csv)
        print(f"{len(lignes)} lignes écrites dans {args.csv}")
    if args.sqlite:
        ecrire_sqlite(lignes, args.sqlite)
        print(f"{len(lignes)} lignes chargées dans {args.sqlite}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
