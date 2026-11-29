"""Layering rules, enforced so they survive future changes.

Routers handle HTTP only (parse, call a service, shape the response). Transactions and
queries belong to services.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
ROUTERS = sorted(SRC.glob("*/router.py"))
FORBIDDEN_CALLS = {"commit", "rollback", "flush", "execute", "scalar", "scalars", "add", "delete"}
FORBIDDEN_IMPORTS = {"select", "update", "insert", "delete", "func", "text"}


def _session_calls(tree: ast.AST) -> list[str]:
    """Method calls on the request session (`db.<method>(...)`)."""
    return [
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in {"db", "session"}
        and node.func.attr in FORBIDDEN_CALLS
    ]


def _sqlalchemy_imports(tree: ast.AST) -> list[str]:
    return [
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("sqlalchemy")
        for alias in node.names
        if alias.name in FORBIDDEN_IMPORTS
    ]


@pytest.mark.parametrize("router", ROUTERS, ids=lambda p: p.parent.name)
def test_routers_do_not_touch_the_database(router: Path) -> None:
    tree = ast.parse(router.read_text(encoding="utf-8"))

    assert _session_calls(tree) == [], "routers must delegate DB work to services"
    assert _sqlalchemy_imports(tree) == [], "routers must not build queries"


def test_every_domain_router_is_checked() -> None:
    assert {p.parent.name for p in ROUTERS} >= {"auth", "users", "passwords", "health"}
