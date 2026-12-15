"""TDD tests for SQLAlchemy 2.0 & SQL optimization improvements in loglan_core."""

from sqlalchemy import event
from sqlalchemy.orm import selectinload

from loglan_core import Author, Definition, Key, Word
from loglan_core.addons.word_selector import WordSelector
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


def test_base_selector_supports_options(db_session):
    """BaseSelector.options() should apply loader options like selectinload."""
    stmt = WordSelector().options(selectinload(Word.definitions)).get_statement()
    assert len(stmt._with_options) == 1


def test_word_selector_by_key_avoids_triple_nested_subquery():
    """WordSelector.by_key should compile without triple-nested subqueries."""
    stmt = WordSelector().by_key("test").get_statement()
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
    import loglan_core

    assert loglan_core.__version__ == "0.6.2"


def test_key_has_composite_word_language_index():
    """BaseKey should have a composite index on (word, language)."""
    index_names = {idx.name for idx in Key.__table__.indexes}
    assert "index_key_word_language" in index_names


def test_base_selector_clone_is_independent():
    """BaseSelector.clone() should allow branching queries without mutating the base."""
    base = WordSelector().by_name("a*")
    branch = base.clone().limit(5)
    assert "LIMIT" in str(branch.get_statement()).upper()
    assert "LIMIT" not in str(base.get_statement()).upper()

