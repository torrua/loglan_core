"""Regression tests for audit fixes in loglan_core."""

from sqlalchemy import text
from sqlalchemy.dialects import postgresql

from loglan_core import Word
from loglan_core.addons.filters import filter_key_by_word_cs
from loglan_core.addons.word_sourcer import WordSourcer
from loglan_core.type import BaseType


def test_word_notes_none_is_sql_null(db_session):
    """LC-6: notes=None should be stored as SQL NULL, not JSON 'null'."""
    word = Word(name="testnull", type_id=1, id_old=99999, event_start_id=1, notes=None)
    db_session.add(word)
    db_session.flush()

    row_type = db_session.execute(
        text("SELECT typeof(notes) FROM words WHERE id = :wid"),
        {"wid": word.id},
    ).scalar_one()
    assert row_type == "null"


def test_filter_key_by_word_question_mark_wildcard():
    """LC-1: '?' should be translated to '_' in LIKE/ILIKE branches."""
    cond_ilike = filter_key_by_word_cs("a?c", case_sensitive=False)
    assert "a_c" in str(
        cond_ilike.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    )

    cond_like = filter_key_by_word_cs("a?c", case_sensitive=True)
    assert "a_c" in str(
        cond_like.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})
    )


def test_word_sourcer_c_prim_origin_none():
    """LC-8: _get_sources_c_prim should return [] when origin is None."""
    c_prim_type = BaseType(type_="C-Prim", type_x="Prim", group="Prim", parentable=False)
    word = Word(name="testprim", type_id=1, id_old=99998, event_start_id=1, origin=None)
    word.type = c_prim_type
    assert WordSourcer._get_sources_c_prim(word) == []
