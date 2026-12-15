"""Async tests for eager loading with raiseload('*') and dialect-aware WildcardMatch."""

import pytest
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import raiseload, selectinload

from loglan_core import Definition, Word
from loglan_core.addons.filters import WildcardMatch
from loglan_core.addons.word_selector import WordSelector


class TestAsyncOptimizations:
    """Verify async eager-loading and dialect auto-detection."""

    async def test_word_selector_with_selectinload_and_raiseload(self, session):
        """Loading Word with selectinload + raiseload('*') should succeed without lazy loads."""
        kakto = (
            await WordSelector()
            .by_name("kakto")
            .options(
                selectinload(Word.definitions).selectinload(Definition.keys),
                raiseload("*"),
            )
            .scalar_async(session)
        )
        assert kakto is not None
        assert len(kakto.keys) == 5
        with pytest.raises(InvalidRequestError):
            _ = kakto.type

    def test_wildcard_match_auto_detects_dialect(self):
        """WildcardMatch with is_sqlite=None should compile to GLOB on SQLite and LIKE on Postgres."""
        expr = WildcardMatch(Word.name, "a?c*", case_sensitive=True, is_sqlite=None)
        sqlite_sql = str(expr.compile(dialect=sqlite.dialect(), compile_kwargs={"literal_binds": True}))
        pg_sql = str(expr.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}))
        assert "GLOB" in sqlite_sql
        assert "LIKE" in pg_sql
        assert "a_c%" in pg_sql
