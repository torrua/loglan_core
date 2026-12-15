"""
This module contains a basic Key Model
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ColumnElement, Index, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel
from .relationships import t_connect_keys
from .service.annotated_types import str_016, str_064
from .service.table_names import T_NAME_KEYS

if TYPE_CHECKING:
    from .definition import BaseDefinition


class BaseKey(BaseModel):
    """Base Key's DB Model

    Describes a table structure for storing information
    about keywords of the word's definitions.
    Some keywords could belong to many definitions
    and some definitions could have many keywords.
    That's why the relationship between Key
    and Definition should be many-to-many. See `t_connect_keys`.

    There is additional `word_language` UniqueConstraint here.

    <details><summary>Show Examples</summary><p>
    ```python
    {'language': 'en', 'word': 'aura', 'id': 1234}

    {'language': 'en', 'word': 'emotionality', 'id': 4321}
    ```
    </p></details>
    """

    __tablename__ = T_NAME_KEYS
    __table_args__ = (
        UniqueConstraint("word", "language", name="_word_language_uc"),
        Index("index_key_word_language", "word", "language"),
        Index(
            "ix_keys_word_trgm",
            "word",
            postgresql_using="gin",
            postgresql_ops={"word": "gin_trgm_ops"},
        ),
    )

    def __str__(self) -> str:
        return f"<{self.__class__.__name__} {self.id} '{self.word}' ({self.language})>"

    word: Mapped[str_064] = mapped_column(nullable=False, index=True)
    """*Key's vernacular word*  
        **str** : max_length=64, nullable=False, unique=False  
    It is non-unique, as words can be the same in spelling in different languages"""
    language: Mapped[str_016] = mapped_column(nullable=False, index=True)
    """*Key's language*  
        **str** : max_length=16, nullable=False, unique=False"""

    definitions: Mapped[list[BaseDefinition]] = relationship(
        secondary=t_connect_keys,
        back_populates="keys",
        passive_deletes=True,
    )

    @classmethod
    def by_word(cls, word: str, case_sensitive: bool = False) -> ColumnElement[bool]:
        """Filter keys by vernacular word with wildcard support."""
        from loglan_core.addons.filters import filter_key_by_word_cs

        return filter_key_by_word_cs(word, case_sensitive=case_sensitive)

    @classmethod
    def by_language(cls, language: str | None = None) -> ColumnElement[bool]:
        """Filter keys by language."""
        from loglan_core.addons.filters import filter_key_by_language

        return filter_key_by_language(language)

    @classmethod
    def by_event(cls, event_id: int | None = None) -> ColumnElement[bool]:
        """Filter keys belonging to definitions of words active at event_id."""
        from loglan_core.addons.filters import filter_key_by_event

        return filter_key_by_event(event_id, model=cls)
