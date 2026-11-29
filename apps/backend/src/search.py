"""Text search shared by every list."""

from typing import Any

from sqlalchemy import ColumnElement

ESCAPE = "\\"


def contains(column: ColumnElement[Any] | Any, text: str) -> ColumnElement[bool]:
    """Case-insensitive substring match. `%`, `_` and the escape character typed by the
    user are matched literally, so searching for `_` finds underscores, not every row."""
    escaped = text.replace(ESCAPE, ESCAPE * 2).replace("%", ESCAPE + "%").replace("_", ESCAPE + "_")
    result: ColumnElement[bool] = column.ilike(f"%{escaped}%", escape=ESCAPE)
    return result
