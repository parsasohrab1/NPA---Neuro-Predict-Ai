"""Inspect the Alembic revision graph without importing app code or connecting to a DB."""
from __future__ import annotations

import argparse
import ast
import configparser
from dataclasses import dataclass
from pathlib import Path
import sys


BACKEND = Path(__file__).resolve().parents[2]
ROOT = BACKEND.parent
VERSIONS = BACKEND / "alembic" / "versions"
# Default in the project's pinned Alembic 1.13.0 (MigrationContext._version).
DEFAULT_VERSION_LENGTH = 32


@dataclass(frozen=True)
class Revision:
    name: str
    parents: tuple[str, ...]
    dependencies: tuple[str, ...]
    file: Path


def literal_assignments(tree: ast.Module) -> dict:
    fields = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [target.id for target in node.targets if isinstance(target, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
            value = node.value
        else:
            continue
        for name in names:
            if name in {"revision", "down_revision", "depends_on"}:
                if name in fields:
                    raise ValueError(f"duplicate declaration for {name}")
                fields[name] = ast.literal_eval(value)
    return fields


def as_tuple(value) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str) and value:
        return (value,)
    if isinstance(value, (tuple, list)) and all(isinstance(item, str) and item for item in value):
        if len(set(value)) != len(value):
            raise ValueError("duplicate referenced revision")
        return tuple(value)
    raise ValueError("expected revision identifier(s) or None")


def read_history(directory: Path) -> tuple[dict[str, Revision], set[str], list[str]]:
    revisions: dict[str, Revision] = {}
    created_tables: set[str] = set()
    errors: list[str] = []
    for path in sorted(directory.glob("*.py")):
        if path.name.startswith("_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
            fields = literal_assignments(tree)
            name = fields.get("revision")
            if not isinstance(name, str) or not name or "down_revision" not in fields:
                raise ValueError("missing literal revision/down_revision")
            if name in revisions:
                raise ValueError(f"duplicate revision {name}")
            revisions[name] = Revision(
                name, as_tuple(fields["down_revision"]), as_tuple(fields.get("depends_on")), path
            )
            for function in tree.body:
                if isinstance(function, ast.FunctionDef) and function.name == "upgrade":
                    for node in ast.walk(function):
                        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                and isinstance(node.func.value, ast.Name)
                                and node.func.value.id == "op" and node.func.attr == "create_table"
                                and node.args and isinstance(node.args[0], ast.Constant)
                                and isinstance(node.args[0].value, str)):
                            created_tables.add(node.args[0].value)
        except (OSError, ValueError, SyntaxError) as exc:
            errors.append(f"{path.name}: {exc}")
    if not revisions:
        errors.append("No migration revision files found.")
    return revisions, created_tables, errors


def analyze_graph(revisions: dict[str, Revision]) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    referenced = {p for item in revisions.values() for p in item.parents}
    roots = sorted(item.name for item in revisions.values() if not item.parents)
    heads = sorted(set(revisions) - referenced)
    for item in revisions.values():
        for ref in (*item.parents, *item.dependencies):
            if ref not in revisions:
                errors.append(f"{item.name}: missing referenced revision {ref}")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(name: str) -> None:
        if name in visiting:
            errors.append(f"cycle detected at {name}")
            return
        if name in visited or name not in revisions:
            return
        visiting.add(name)
        item = revisions[name]
        for ref in (*item.parents, *item.dependencies):
            visit(ref)
        visiting.remove(name)
        visited.add(name)

    for name in sorted(revisions):
        visit(name)
    if len(heads) != 1:
        errors.append(f"Expected one migration head, found {len(heads)}.")
    return roots, heads, errors


def check_config() -> list[str]:
    errors: list[str] = []
    config = configparser.ConfigParser(defaults={"here": str(BACKEND)})
    if not config.read(BACKEND / "alembic.ini", encoding="utf-8"):
        errors.append("Missing canonical backend/alembic.ini.")
        return errors
    try:
        if Path(config.get("alembic", "script_location")).resolve() != VERSIONS.parent:
            errors.append("Canonical Alembic script_location does not resolve to backend/alembic.")
        if Path(config.get("alembic", "prepend_sys_path")).resolve() != BACKEND:
            errors.append("Canonical Alembic prepend_sys_path does not resolve to backend.")
        if config.get("alembic", "sqlalchemy.url", fallback="").strip():
            errors.append("Do not store a migration database URL in alembic.ini.")
    except (configparser.Error, OSError) as exc:
        errors.append(f"Invalid canonical Alembic configuration: {type(exc).__name__}")
    if (ROOT / "alembic.ini").exists() or (ROOT / "alembic").exists():
        errors.append("Obsolete active root Alembic scaffold still exists.")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="Fail on known historical warnings too.")
    args = parser.parse_args()
    revisions, created_tables, errors = read_history(VERSIONS)
    roots, heads, graph_errors = analyze_graph(revisions)
    errors += graph_errors + check_config()
    warnings = []
    for item in sorted(revisions.values(), key=lambda rev: rev.name):
        if len(item.name) > DEFAULT_VERSION_LENGTH:
            warnings.append(
                f"Revision {item.name} ({len(item.name)} chars) exceeds the pinned Alembic "
                f"default version_num VARCHAR({DEFAULT_VERSION_LENGTH}); inspect existing "
                "PostgreSQL version-table capacity before upgrading. Do not rename applied revisions."
            )
    if len(roots) > 1:
        warnings.append("Multiple historical roots are retained and joined by the existing merge revision.")
    absent = sorted({"patients", "medical_records", "predictions"} - created_tables)
    if absent:
        warnings.append(
            "History does not create prerequisite base tables: " + ", ".join(absent)
            + ". It is not a blank-database bootstrap."
        )
    print(f"Revisions: {len(revisions)}")
    print("Roots: " + ", ".join(roots))
    print("Heads: " + ", ".join(heads))
    for item in sorted(revisions.values(), key=lambda rev: rev.name):
        print(f"  {item.name} <- {', '.join(item.parents) or 'base'}")
    for warning in warnings:
        print("WARNING: " + warning)
    for error in sorted(set(errors)):
        print("ERROR: " + error, file=sys.stderr)
    print(f"Static checks: {len(set(errors))} errors, {len(warnings)} warnings. No database connection made.")
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
