"""
This module provides utility functions for the loglan_core package.
"""

from typing import Any

from sqlalchemy import Boolean, func, select, true
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import BooleanClauseList
from sqlalchemy.sql.expression import ColumnElement

from ..event import BaseEvent
from ..key import BaseKey
from ..word import BaseWord


def filter_word_by_event_id(event_id: int | None) -> BooleanClauseList:
    """
    Returns a filter condition to select words associated with a specific event.

    Args:
        event_id: The id of the event to filter by. Defaults to None.

    Returns:
        BooleanClauseList: A filter condition to select words associated with a specific event.
    """
    latest_id = select(func.max(BaseEvent.event_id)).scalar_subquery()
    event_id_filter = event_id or latest_id
    start_id_condition = BaseWord.event_start_id <= event_id_filter
    end_id_condition = (
        BaseWord.event_end_id > event_id_filter
    ) | BaseWord.event_end_id.is_(None)
    return start_id_condition & end_id_condition


class WildcardMatch(ColumnElement[bool]):
    """Dialect-aware wildcard match (GLOB on SQLite when case-sensitive, LIKE/ILIKE otherwise)."""

    type = Boolean()
    inherit_cache = True

    def __init__(
        self,
        column: ColumnElement[Any] | InstrumentedAttribute[Any],
        pattern: str,
        case_sensitive: bool = False,
        is_sqlite: bool | None = None,
    ) -> None:
        self.column = column
        self.pattern = str(pattern)
        self.case_sensitive = case_sensitive
        self.is_sqlite = is_sqlite


@compiles(WildcardMatch)
def _compile_wildcard_default(element: WildcardMatch, compiler: Any, **kw: Any) -> str:
    if element.is_sqlite is True and element.case_sensitive:
        expr = element.column.op("GLOB")(element.pattern)
        return str(compiler.process(expr, **kw))
    sql_pattern = element.pattern.replace("*", "%").replace("?", "_")
    expr = (
        element.column.like(sql_pattern)
        if element.case_sensitive
        else element.column.ilike(sql_pattern)
    )
    return str(compiler.process(expr, **kw))


@compiles(WildcardMatch, "sqlite")
def _compile_wildcard_sqlite(element: WildcardMatch, compiler: Any, **kw: Any) -> str:
    if element.is_sqlite is not False and element.case_sensitive:
        expr = element.column.op("GLOB")(element.pattern)
        return str(compiler.process(expr, **kw))
    sql_pattern = element.pattern.replace("*", "%").replace("?", "_")
    expr = (
        element.column.like(sql_pattern)
        if element.case_sensitive
        else element.column.ilike(sql_pattern)
    )
    return str(compiler.process(expr, **kw))


def filter_key_by_word_cs(
    key: str,
    case_sensitive: bool = False,
    is_sqlite: bool | None = None,
) -> ColumnElement[bool]:
    """
    Returns a filter condition to select keys containing a specific word.

    Args:
        key: The word to filter by.
        case_sensitive: Whether to perform a case-sensitive search.
        is_sqlite: Optional override for SQLite dialect (auto-detected if None).

    Returns:
        ColumnElement[bool]: A filter condition to select keys containing a specific word.
    """
    return WildcardMatch(
        BaseKey.word,
        str(key),
        case_sensitive=case_sensitive,
        is_sqlite=is_sqlite,
    )


def filter_key_by_language(language: str | None = None) -> ColumnElement[bool]:
    """
    Filter the language of the base key.

    Args:
        language (str or None): The language to filter by.
        If None, no language filter will be applied.

    Returns:
        ColumnElement[bool]: A filter condition for the base key's language.
    """
    return (BaseKey.language == language) if language else true()
