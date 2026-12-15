"""TDD tests for SQLAlchemy 2.0 & SQL optimization improvements in loglan_core."""

from sqlalchemy import event, select
from sqlalchemy.orm import selectinload

import loglan_core
from loglan_core import Author, Definition, Key, Word
from loglan_core.addons.filters import filter_word_by_key
from loglan_core.type import BaseType


def test_relationships_have_passive_deletes():
    """ORM relationships with DB-level ON DELETE CASCADE should set passive_deletes=True."""
    assert Word.definitions.property.passive_deletes is True
    assert Word.authors.property.passive_deletes is True
    assert Word.derivatives.property.passive_deletes is True
    assert Word.parents.property.passive_deletes is True
    assert Definition.keys.property.passive_deletes is True
    assert Key.definitions.property.passive_deletes is True
    assert Author.contribution.property.passive_deletes is True


def test_missing_indexes_present():
    """Frequently filtered columns should have database indexes."""
    key_indexes = {col.name for idx in Key.__table__.indexes for col in idx.columns}
    assert "word" in key_indexes
    assert "language" in key_indexes

    def_indexes = {col.name for idx in Definition.__table__.indexes for col in idx.columns}
    assert "language" in def_indexes

    type_indexes = {col.name for idx in BaseType.__table__.indexes for col in idx.columns}
    assert "type_x" in type_indexes
    assert "group" in type_indexes


def test_filter_word_by_key_uses_exists():
    """filter_word_by_key should compile using EXISTS without triple-nested subqueries."""
    stmt = select(Word).where(filter_word_by_key("test")).options(selectinload(Word.definitions))
    sql = str(stmt.compile(compile_kwargs={"literal_binds": True}))
    assert "EXISTS" in sql.upper()


def test_passive_delete_skips_orm_select_on_definitions(db_session):
    """Deleting a Word with passive_deletes=True should not SELECT definitions first."""
    word = Word(name="tddword", type_id=1, id_old=88888, event_start_id=1)
    db_session.add(word)
    db_session.flush()
    db_session.expire_all()

    select_queries = []

    def before_execute(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT") and "definitions" in statement:
            select_queries.append(statement)

    event.listen(db_session.bind, "before_cursor_execute", before_execute)
    try:
        db_session.delete(word)
        db_session.flush()
    finally:
        event.remove(db_session.bind, "before_cursor_execute", before_execute)

    assert select_queries == []


def test_version_matches_pyproject():
    """loglan_core.__version__ should stay in sync with package metadata."""
    assert loglan_core.__version__ == "0.7.1"


def test_key_has_composite_word_language_index():
    """BaseKey should have a composite index on (word, language)."""
    index_names = {idx.name for idx in Key.__table__.indexes}
    assert "index_key_word_language" in index_names
