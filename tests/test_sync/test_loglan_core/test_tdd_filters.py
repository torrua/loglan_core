"""TDD tests for pure domain filter predicates in loglan_core.addons.filters."""

from sqlalchemy import select

from loglan_core import Definition, Key, Word
from loglan_core.addons.filters import (
    filter_definition_by_event,
    filter_definition_by_key,
    filter_definition_by_language,
    filter_key_by_event,
    filter_model_like,
    filter_word_by_key,
    filter_word_by_name,
    filter_word_by_type,
    filter_word_derivatives,
)


def test_filter_word_by_name_native_select(db_session):
    """Pure filter_word_by_name should work directly with native select(Word)."""
    stmt = select(Word).where(filter_word_by_name("kakto"))
    words = db_session.scalars(stmt).all()
    assert len(words) == 1
    assert words[0].name == "kakto"


def test_filter_word_by_type_native_select(db_session):
    """Pure filter_word_by_type should filter by type_, type_x, or group."""
    stmt = select(Word).where(filter_word_by_type(type_x="Affix"))
    affixes = db_session.scalars(stmt).all()
    assert len(affixes) > 0
    assert all(w.type.type_x == "Affix" for w in affixes)


def test_filter_word_by_key_native_select(db_session):
    """Pure filter_word_by_key should filter using EXISTS and return matching words."""
    stmt = select(Word).where(filter_word_by_key("act"))
    words = db_session.scalars(stmt).all()
    assert any(w.name == "kakto" for w in words)


def test_filter_word_derivatives_native_select(db_session):
    """Pure filter_word_derivatives should return derivatives of a word."""
    kakto = db_session.scalars(select(Word).where(filter_word_by_name("kakto"))).one()
    stmt = select(Word).where(filter_word_derivatives(kakto.id))
    derivs = db_session.scalars(stmt).all()
    assert len(derivs) > 0


def test_filter_definition_predicates_native_select(db_session):
    """Pure definition predicates should compose cleanly in select(Definition)."""
    stmt = select(Definition).where(
        filter_definition_by_event(),
        filter_definition_by_key("act"),
        filter_definition_by_language("en"),
    )
    defs = db_session.scalars(stmt).all()
    assert len(defs) > 0


def test_filter_key_by_event_native_select(db_session):
    """Pure filter_key_by_event should work directly in select(Key)."""
    stmt = select(Key).where(filter_key_by_event())
    keys = db_session.scalars(stmt).all()
    assert len(keys) > 0


def test_filter_model_like_for_dynamic_models(db_session):
    """Pure filter_model_like should support dynamic model + kwargs like loglan_api."""
    stmt = select(Word).where(filter_model_like(Word, name="kak*"))
    words = db_session.scalars(stmt).all()
    assert any(w.name == "kakto" for w in words)
