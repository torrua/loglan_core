"""
This module provides utility functions for the loglan_core package.
"""

from typing import Any, cast

from sqlalchemy import Boolean, and_, func, select, true
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.elements import BooleanClauseList
from sqlalchemy.sql.expression import ColumnElement
from sqlalchemy.types import Integer, String

from ..definition import BaseDefinition
from ..event import BaseEvent
from ..key import BaseKey
from ..relationships import t_connect_keys, t_connect_words
from ..type import BaseType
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
    ) -> None:
        self.column = column
        self.pattern = str(pattern)
        self.case_sensitive = case_sensitive


@compiles(WildcardMatch)
def _compile_wildcard_default(element: WildcardMatch, compiler: Any, **kw: Any) -> str:
    sql_pattern = element.pattern.replace("*", "%").replace("?", "_")
    expr = (
        element.column.like(sql_pattern)
        if element.case_sensitive
        else element.column.ilike(sql_pattern)
    )
    return str(compiler.process(expr, **kw))


@compiles(WildcardMatch, "sqlite")
def _compile_wildcard_sqlite(element: WildcardMatch, compiler: Any, **kw: Any) -> str:
    if element.case_sensitive:
        expr = element.column.op("GLOB")(element.pattern)
        return str(compiler.process(expr, **kw))
    sql_pattern = element.pattern.replace("*", "%").replace("?", "_")
    return str(compiler.process(element.column.ilike(sql_pattern), **kw))


def filter_key_by_word_cs(
    key: str,
    case_sensitive: bool = False,
) -> ColumnElement[bool]:
    """
    Returns a filter condition to select keys containing a specific word.

    Args:
        key: The word to filter by.
        case_sensitive: Whether to perform a case-sensitive search.

    Returns:
        ColumnElement[bool]: A filter condition to select keys containing a specific word.
    """
    return WildcardMatch(
        BaseKey.word,
        str(key),
        case_sensitive=case_sensitive,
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


def get_column_like_condition(
    column: InstrumentedAttribute[Any],
    value: Any,
    case_sensitive: bool = False,
) -> ColumnElement[bool]:
    """Build a dialect-aware filter condition for a single ORM column."""
    if not isinstance(column.type, (String, Integer)):
        return cast(ColumnElement[bool], column == value)
    if isinstance(column.type, Integer):
        return column == int(value)
    return WildcardMatch(
        column,
        str(value),
        case_sensitive=case_sensitive,
    )


def filter_model_like(
    model: type[Any],
    case_sensitive: bool = False,
    **kwargs: Any,
) -> ColumnElement[bool]:
    """Build a combined AND condition for dynamic model column-value pairs."""
    conditions = []
    for key, value in kwargs.items():
        column = getattr(model, key, None) if isinstance(key, str) else key
        if column is None:
            raise AttributeError(f"Model {model} has no attribute {key}")
        conditions.append(
            get_column_like_condition(
                column,
                value,
                case_sensitive=case_sensitive,
            )
        )
    return and_(*conditions) if conditions else true()


def filter_word_by_name(
    name: str,
    model: Any = BaseWord,
    case_sensitive: bool = False,
) -> ColumnElement[bool]:
    """Filter words by spelling/name with wildcard support."""
    if not hasattr(model, "name"):
        raise AttributeError(f"{model.__name__} does not have a 'name' attribute")
    return get_column_like_condition(
        model.name,
        name,
        case_sensitive=case_sensitive,
    )


def filter_word_by_type(
    type_: BaseType | str | None = None,
    type_x: str | None = None,
    group: str | None = None,
    model: Any = BaseWord,
) -> ColumnElement[bool]:
    """Filter words by BaseType instance or type_/type_x/group wildcard patterns."""
    if not hasattr(model, "type_id"):
        raise AttributeError(f"{model.__name__} does not have a 'type_id' attribute")

    if isinstance(type_, BaseType):
        return cast(ColumnElement[bool], model.type_id == type_.id)

    type_values = (
        (BaseType.type_, type_),
        (BaseType.type_x, type_x),
        (BaseType.group, group),
    )
    type_filters = [
        col.ilike(str(val).replace("*", "%")) for col, val in type_values if val
    ]
    if not type_filters:
        return true()

    subquery = select(BaseType.id).where(and_(*type_filters))
    return cast(ColumnElement[bool], model.type_id.in_(subquery))


def filter_word_by_key(
    key: BaseKey | str,
    language: str | None = None,
    model: Any = BaseWord,
    case_sensitive: bool = False,
) -> ColumnElement[bool]:
    """Filter words associated with a vernacular key using EXISTS."""
    search_key = key.word if isinstance(key, BaseKey) else key
    filter_key = filter_key_by_word_cs(search_key, case_sensitive)
    filter_lang = filter_key_by_language(
        key.language if isinstance(key, BaseKey) else language
    )
    return (
        select(1)
        .select_from(BaseDefinition)
        .join(BaseDefinition.keys)
        .where(
            BaseDefinition.word_id == model.id,
            filter_key,
            filter_lang,
        )
        .exists()
    )


def filter_word_derivatives(
    word_id: int,
    model: Any = BaseWord,
) -> ColumnElement[bool]:
    """Filter words derived from the given parent word_id."""
    subquery = select(t_connect_words.c.child_id).where(
        t_connect_words.c.parent_id == word_id
    )
    return cast(ColumnElement[bool], model.id.in_(subquery))


def filter_definition_by_event(
    event_id: int | None = None,
    model: Any = BaseDefinition,
) -> ColumnElement[bool]:
    """Filter definitions belonging to words active at the given event_id."""
    subquery = (
        select(model.id)
        .join(BaseWord)
        .where(filter_word_by_event_id(event_id))
    )
    return cast(ColumnElement[bool], model.id.in_(subquery))


def filter_definition_by_key(
    key: BaseKey | str,
    language: str | None = None,
    model: Any = BaseDefinition,
    case_sensitive: bool = False,
) -> ColumnElement[bool]:
    """Filter definitions associated with a vernacular key."""
    if not hasattr(model, "keys") or not hasattr(model.keys, "property"):
        raise AttributeError(f"{model.__name__} does not have a 'keys' attribute")

    search_key = key.word if isinstance(key, BaseKey) else key
    filter_key = filter_key_by_word_cs(search_key, case_sensitive)
    filter_lang = filter_key_by_language(
        key.language if isinstance(key, BaseKey) else language
    )
    subquery = (
        select(model.id)
        .join(model.keys)
        .where(filter_key, filter_lang)
    )
    return cast(ColumnElement[bool], model.id.in_(subquery))


def filter_definition_by_language(
    language: str | None = None,
    model: Any = BaseDefinition,
) -> ColumnElement[bool]:
    """Filter definitions by language."""
    if not hasattr(model, "language"):
        raise AttributeError(f"{model.__name__} does not have a 'language' attribute")
    return (model.language == language) if language else true()


def filter_key_by_event(
    event_id: int | None = None,
    model: Any = BaseKey,
) -> ColumnElement[bool]:
    """Filter keys belonging to definitions of words active at event_id."""
    subquery = (
        select(model.id)
        .join(t_connect_keys)
        .join(BaseDefinition)
        .join(BaseWord)
        .where(filter_word_by_event_id(event_id))
    )
    return cast(ColumnElement[bool], model.id.in_(subquery))
