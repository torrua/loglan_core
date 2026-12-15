import pytest
from sqlalchemy import select

from loglan_core import Definition, Event, Type, Word
from loglan_core.addons.filters import filter_word_by_name


@pytest.mark.usefixtures("db_session")
class TestWord:

    def test_str(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert str(kakto) == "<BaseWord ID 2 kakto>"

    def test_repr(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert repr(kakto) == (
            "BaseWord(event_start_id=1, id=2, id_old=3880, match='56%', name='kakto',"
            " origin='3/3R akt | 4/4S acto | 3/3F acte | 2/3E act | 2/3H kam', rank='1.0',"
            " type_id=2, year=1975)"
        )

    def test_type(self, db_session):
        prukao: Word = db_session.scalar(select(Word).where(filter_word_by_name("prukao")))
        cpx = db_session.scalar(select(Type).where(Type.id == prukao.type_id))
        assert prukao.type == cpx

    def test_event_start(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        event_start: Event = (
            db_session.scalar(select(Event).where(Event.id == kakto.event_start_id))
        )
        assert kakto.event_start == event_start

    def test_event_end(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        event_end: Event = (
            db_session.scalar(select(Event).where(Event.id == kakto.event_end_id))
        )
        assert kakto.event_end == event_end is None

    def test_authors(self, db_session):
        prukao: Word = db_session.scalar(select(Word).where(filter_word_by_name("prukao")))
        assert len(prukao.authors) == 2

    def test_definitions(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert len(kakto.definitions) == 5

    def test_definitions_delete_cascade(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        kakto_definitions_count = len(kakto.definitions)
        all_definitions_count = len(db_session.scalars(select(Definition)).all())

        db_session.delete(kakto)
        db_session.commit()

        assert (
            len(db_session.scalars(select(Definition)).all())
            == all_definitions_count - kakto_definitions_count
        )

    def test_derivatives(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert len(kakto.derivatives) == 3

    def test_parents(self, db_session):
        prukao: Word = db_session.scalar(select(Word).where(filter_word_by_name("prukao")))
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert kakto in prukao.parents

    def test_djifoa_hybrid_property_basic(self, db_session):
        kakto = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert len(kakto.djifoa) == 2
        assert isinstance(kakto.djifoa, list)
        assert isinstance(kakto.djifoa[0], Word)

    def test_complexes_hybrid_property(self, db_session):
        kakto = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert len(kakto.complexes) == 1
        assert isinstance(kakto.complexes, list)
        assert isinstance(kakto.complexes[0], Word)

    def test_djifoa_hybrid_property_sql_filter(self, db_session):
        stmt = select(Word).where(Word.djifoa.any())
        words_with_affixes = db_session.scalars(stmt).all()
        words_names = {w.name for w in words_with_affixes}
        assert "kakto" in words_names
        assert "pruci" in words_names

        stmt_specific = select(Word).where(Word.djifoa.any(Word.name == "kak"))
        words_with_kak = db_session.scalars(stmt_specific).all()
        assert len(words_with_kak) == 1
        assert words_with_kak[0].name == "kakto"

    def test_complexes_hybrid_property_sql_filter(self, db_session):
        stmt = select(Word).where(Word.complexes.any())
        words_with_cpx = db_session.scalars(stmt).all()
        words_names = {w.name for w in words_with_cpx}
        assert "kakto" in words_names

        stmt_specific = select(Word).where(Word.complexes.any(Word.name == "prukao"))
        words_with_prukao = db_session.scalars(stmt_specific).all()
        assert len(words_with_prukao) == 2

    def test_djifoa_hybrid_property(self, db_session):
        kakto = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert kakto.djifoa == kakto.djifoa
        stmt = select(Word).where(Word.djifoa.any(Word.name == "kak"))
        res = db_session.scalars(stmt).all()
        assert len(res) == 1
        assert res[0].name == "kakto"

    def test_keys(self, db_session):
        kakto: Word = db_session.scalar(select(Word).where(filter_word_by_name("kakto")))
        assert len(kakto.keys) == 5
        assert [k.word for k in kakto.keys] == [
            "act",
            "activity",
            "actor",
            "end",
            "undertake",
        ]

    def test_word_indexes(self):
        indexed_cols = {
            col.name for idx in Word.__table__.indexes for col in idx.columns
        }
        assert "name" in indexed_cols
        assert "type" in indexed_cols
        assert "event_start" in indexed_cols
        assert "event_end" in indexed_cols

        name_idx = next(
            idx
            for idx in Word.__table__.indexes
            if Word.__table__.c.name in idx.columns.values()
        )
        assert not name_idx.unique
