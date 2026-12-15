"""TDD tests for ergonomic model-level query predicates (Word.by_*, Definition.by_*, etc.)."""

from sqlalchemy import select

from loglan_core import Definition, Event, Key, Type, Word


def test_word_model_predicates(db_session):
    """Word.by_* classmethods should work directly in select(Word).where(...)."""
    words = db_session.scalars(
        select(Word).where(
            Word.by_name("kak*"),
            Word.by_type(type_x="Affix"),
            Word.by_event(1),
        )
    ).all()
    assert any(w.name == "kak" for w in words)

    by_key = db_session.scalars(select(Word).where(Word.by_key("act"))).all()
    assert any(w.name == "kakto" for w in by_key)

    kakto = db_session.scalar(select(Word).where(Word.by_name("kakto")))
    assert kakto is not None
    derivs = db_session.scalars(select(Word).where(Word.by_derivatives(kakto.id))).all()
    assert len(derivs) > 0


def test_definition_model_predicates(db_session):
    """Definition.by_* classmethods should work directly in select(Definition).where(...)."""
    defs = db_session.scalars(
        select(Definition).where(
            Definition.by_key("act", language="en"),
            Definition.by_language("en"),
            Definition.by_event(),
        )
    ).all()
    assert len(defs) > 0


def test_key_model_predicates(db_session):
    """Key.by_* classmethods should work directly in select(Key).where(...)."""
    keys = db_session.scalars(
        select(Key).where(
            Key.by_word("act*", case_sensitive=False),
            Key.by_language("en"),
            Key.by_event(),
        )
    ).all()
    assert len(keys) > 0


def test_type_and_event_predicates(db_session):
    """Type.by_type and Event.latest/by_event should filter Type and Event models."""
    cpx_types = db_session.scalars(select(Type).where(Type.by_type(group="Cpx"))).all()
    assert len(cpx_types) > 0
    assert all(t.group == "Cpx" for t in cpx_types)

    latest_ev = db_session.scalar(select(Event).where(Event.latest()))
    assert latest_ev is not None

    ev1 = db_session.scalar(select(Event).where(Event.by_event(1)))
    assert ev1 is not None and ev1.event_id == 1


def test_base_like_predicate_for_dynamic_models(db_session):
    """Base.like(**kwargs) should work on any ORM model dynamically."""
    ev = db_session.scalar(select(Event).where(Event.like(name="Start")))
    assert ev is not None and ev.name == "Start"

    words = db_session.scalars(select(Word).where(Word.like(name="kak*"))).all()
    assert any(w.name == "kakto" for w in words)


def test_eager_options_and_extended_predicates(db_session):
    """Test Base.eager_options(), Word.by_author/by_origin/search, Author.by_abbreviation, Syllable."""
    from loglan_core import Author, Syllable

    words = (
        db_session.scalars(
            select(Word)
            .where(Word.by_origin("*akt*"))
            .options(*Word.eager_options())
        )
        .unique()
        .all()
    )
    assert any(w.name == "kakto" for w in words)

    by_auth = db_session.scalars(select(Word).where(Word.by_author("JCB"))).all()
    assert len(by_auth) > 0

    found_words = db_session.scalars(select(Word).where(Word.search("akt"))).all()
    assert any(w.name == "kakto" for w in found_words)

    by_orig_x = db_session.scalars(select(Word).where(Word.by_origin_x("*test*"))).all()
    assert any(w.name == "prukao" for w in by_orig_x)

    found_by_orig_x = db_session.scalars(select(Word).where(Word.search("test act"))).all()
    assert any(w.name == "prukao" for w in found_by_orig_x)

    found_defs = db_session.scalars(select(Definition).where(Definition.search("act"))).all()
    assert len(found_defs) > 0

    jcb = db_session.scalar(select(Author).where(Author.by_abbreviation("JCB")))
    assert jcb is not None

    allowed_sylls = db_session.scalars(select(Syllable).where(Syllable.allowed_only())).all()
    assert all(s.allowed for s in allowed_sylls)


def test_definition_extract_keys_and_word_event_diff(db_session):
    """Test Definition.extract_keys() and Word.appeared_at / Word.deprecated_at."""
    assert Definition.extract_keys("X is «act» or «act» by «actor».") == ["act", "actor"]
    assert Definition.extract_keys("no keys here") == []

    appeared = db_session.scalars(select(Word).where(Word.appeared_at(1))).all()
    assert any(w.name == "kakto" for w in appeared)

    deprecated = db_session.scalars(select(Word).where(Word.deprecated_at(5))).all()
    assert len(deprecated) > 0


