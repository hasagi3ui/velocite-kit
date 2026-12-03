"""Exécute des règles de qualité de données et produit un rapport.

Chaque règle est une requête SQL qui renvoie UN nombre : le nombre de lignes
en anomalie. 0 = règle respectée.

Exemples :
    # Base MySQL lancée avec Docker Compose
    python scripts/check_quality.py --db-url "mysql+pymysql://velocite:velocite@localhost:3307/velocite_legacy"

    # Variante sans Docker (SQLite)
    python scripts/check_quality.py --db-url "sqlite:///data/velocite_legacy.db"

Code retour : 0 si aucune règle « bloquant » n'échoue, 1 sinon, 2 si une règle est invalide.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import SQLAlchemyError

SEVERITES = ("bloquant", "majeur", "mineur")
DIMENSIONS = ("complétude", "unicité", "validité", "cohérence", "intégrité", "conformité")
CHAMPS_OBLIGATOIRES = ("id", "table", "dimension", "severite", "description", "sql")


class RegleInvalide(ValueError):
    """Levée quand le fichier de règles est mal formé."""


@dataclass(frozen=True)
class Regle:
    id: str
    table: str
    dimension: str
    severite: str
    description: str
    sql: str


@dataclass(frozen=True)
class Resultat:
    regle: Regle
    anomalies: int | None
    erreur: str | None = None

    @property
    def statut(self) -> str:
        if self.erreur is not None:
            return "ERREUR"
        return "OK" if self.anomalies == 0 else "KO"


def charger_regles(chemin: Path) -> list[Regle]:
    """Charge et valide le fichier YAML de règles."""
    contenu: Any = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    if not isinstance(contenu, dict) or not isinstance(contenu.get("regles"), list):
        raise RegleInvalide(f"{chemin} : clé racine 'regles' (liste) attendue")
    regles: list[Regle] = []
    ids: set[str] = set()
    for i, brut in enumerate(contenu["regles"], start=1):
        if not isinstance(brut, dict):
            raise RegleInvalide(f"Règle n°{i} : un dictionnaire est attendu")
        manquants = [c for c in CHAMPS_OBLIGATOIRES if not brut.get(c)]
        if manquants:
            raise RegleInvalide(f"Règle n°{i} : champ(s) manquant(s) {manquants}")
        regle = Regle(**{c: str(brut[c]).strip() for c in CHAMPS_OBLIGATOIRES})
        if regle.severite not in SEVERITES:
            raise RegleInvalide(f"{regle.id} : sévérité '{regle.severite}' hors de {SEVERITES}")
        if regle.dimension not in DIMENSIONS:
            raise RegleInvalide(f"{regle.id} : dimension '{regle.dimension}' hors de {DIMENSIONS}")
        if regle.id in ids:
            raise RegleInvalide(f"Identifiant de règle en double : {regle.id}")
        ids.add(regle.id)
        regles.append(regle)
    return regles


def executer_regle(engine: Engine, regle: Regle) -> Resultat:
    """Exécute une règle ; une erreur SQL est capturée et reportée, pas propagée."""
    try:
        with engine.connect() as conn:
            valeur = conn.execute(text(regle.sql)).scalar_one()
        return Resultat(regle, int(valeur))
    except (SQLAlchemyError, TypeError, ValueError) as exc:
        message = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
        return Resultat(regle, None, message)


def executer(engine: Engine, regles: list[Regle], tables: set[str] | None = None) -> list[Resultat]:
    """Exécute les règles, éventuellement filtrées sur certaines tables."""
    existantes = set(inspect(engine).get_table_names())
    resultats = []
    for regle in regles:
        if tables is not None and regle.table not in tables:
            continue
        if regle.table not in existantes:
            resultats.append(Resultat(regle, None, f"table '{regle.table}' absente"))
            continue
        resultats.append(executer_regle(engine, regle))
    return resultats


def rapport_markdown(resultats: list[Resultat], db_label: str) -> str:
    """Construit le rapport Markdown (tableau + synthèse)."""
    ko = [r for r in resultats if r.statut == "KO"]
    erreurs = [r for r in resultats if r.statut == "ERREUR"]
    lignes = [
        "# Rapport de qualité des données",
        "",
        f"- Base : `{db_label}`",
        f"- Date : {datetime.now():%Y-%m-%d %H:%M}",
        f"- Règles exécutées : {len(resultats)} | OK : {len(resultats) - len(ko) - len(erreurs)} "
        f"| KO : {len(ko)} | Erreurs : {len(erreurs)}",
        "",
        "| Statut | Règle | Table | Dimension | Sévérité | Anomalies | Description |",
        "|---|---|---|---|---|---:|---|",
    ]
    for r in resultats:
        nb = "-" if r.anomalies is None else str(r.anomalies)
        desc = r.regle.description if r.erreur is None else f"{r.regle.description} (erreur : {r.erreur})"
        lignes.append(
            f"| {r.statut} | {r.regle.id} | {r.regle.table} | {r.regle.dimension} "
            f"| {r.regle.severite} | {nb} | {desc.replace('|', '/')} |"
        )
    return "\n".join(lignes) + "\n"


def code_retour(resultats: list[Resultat]) -> int:
    if any(r.statut == "ERREUR" for r in resultats):
        return 2
    if any(r.statut == "KO" and r.regle.severite == "bloquant" for r in resultats):
        return 1
    return 0


def _masquer_mot_de_passe(url: str) -> str:
    return make_url(url).render_as_string(hide_password=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db-url", required=True, help="URL SQLAlchemy de la base à contrôler")
    parser.add_argument("--rules", type=Path, default=Path("rules/regles_qualite.yml"))
    parser.add_argument("--report", type=Path, default=Path("reports/rapport_qualite.md"))
    parser.add_argument("--table", action="append", dest="tables", help="Ne contrôler que cette table (répétable)")
    args = parser.parse_args(argv)

    try:
        regles = charger_regles(args.rules)
    except (OSError, yaml.YAMLError, RegleInvalide) as exc:
        print(f"Fichier de règles invalide : {exc}", file=sys.stderr)
        return 2

    engine = create_engine(args.db_url)
    try:
        resultats = executer(engine, regles, set(args.tables) if args.tables else None)
    except SQLAlchemyError as exc:
        print(f"Connexion impossible : {str(exc).splitlines()[0]}", file=sys.stderr)
        return 2
    finally:
        engine.dispose()

    for r in resultats:
        nb = "-" if r.anomalies is None else r.anomalies
        print(f"[{r.statut:6}] {r.regle.id:40} {r.regle.severite:9} {nb!s:>6}  {r.erreur or ''}")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(rapport_markdown(resultats, _masquer_mot_de_passe(args.db_url)), encoding="utf-8")
    print(f"\nRapport écrit dans {args.report}")
    return code_retour(resultats)


if __name__ == "__main__":
    sys.exit(main())
