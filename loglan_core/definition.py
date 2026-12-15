"""
This module contains a basic Definition Model
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel
from .key import BaseKey
from .relationships import t_connect_keys
from .service.annotated_types import str_008, str_016, str_064, str_255
from .service.table_names import T_NAME_DEFINITIONS, T_NAME_WORDS

if TYPE_CHECKING:
    from .word import BaseWord


class BaseDefinition(BaseModel):
    """
    The BaseDefinition model.

    Attributes:
        word_id (Mapped[int]): The ID of the word.
        position (Mapped[int]): The position of the word.
        body (Mapped[str]): The body of the word.
        usage (Mapped[str_064] | None): The usage of the word.
        grammar_code (Mapped[str_008] | None): The grammar code of the word.
        slots (Mapped[int] | None): The slots of the word.
        case_tags (Mapped[str_016] | None): The case tags of the word.
        language (Mapped[str_016] | None): The language of the word.
        notes (Mapped[str_255] | None): The notes of the word.
        APPROVED_CASE_TAGS (tuple): A tuple of approved case tags.
        KEY_PATTERN (str): The pattern for the key.
        keys (Mapped[list[BaseKey]]): The relationship of keys.
        source_word (Mapped["BaseWord"]): The relationship of source word.

    """

    __tablename__ = T_NAME_DEFINITIONS
    __table_args__ = (
        Index(
            "ix_definitions_body_trgm",
            "body",
            postgresql_using="gin",
            postgresql_ops={"body": "gin_trgm_ops"},
        ),
    )

    def __init__(  # pylint: disable=too-many-positional-arguments
        self,
        word_id: int,
        position: int,
        body: str,
        usage: str | None = None,
        grammar_code: str | None = None,
        slots: int | None = None,
        case_tags: str | None = None,
        language: str | None = None,
        notes: str | None = None,
    ) -> None:
        super().__init__()
        self.word_id = word_id
        self.position = position
        self.usage = usage
        self.grammar_code = grammar_code
        self.slots = slots
        self.case_tags = case_tags
        self.body = body
        self.language = language
        self.notes = notes

    def __str__(self) -> str:
        """
        String representation of the BaseDefinition object.

        Returns:
            str: A string representation of the object.
        """
        return (
            f"<{self.__class__.__name__}"
            f" ID {self.id!s}/{self.word_id} {self.body[:20]}…>"
        )

    word_id: Mapped[int] = mapped_column(
        ForeignKey(f"{T_NAME_WORDS}.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    usage: Mapped[str_064 | None]
    grammar_code: Mapped[str_008 | None]
    slots: Mapped[int | None]
    case_tags: Mapped[str_016 | None]
    language: Mapped[str_016 | None] = mapped_column(index=True)
    notes: Mapped[str_255 | None]

    APPROVED_CASE_TAGS = ("B", "C", "D", "F", "G", "J", "K", "N", "P", "S", "V")
    KEY_PATTERN = r"(?<=\«)(.+?)(?=\»)"

    keys: Mapped[list[BaseKey]] = relationship(
        BaseKey,
        secondary=t_connect_keys,
        back_populates="definitions",
        passive_deletes=True,
    )

    source_word: Mapped[BaseWord] = relationship(
        "BaseWord",
        back_populates="definitions",
    )

    @property
    def grammar(self) -> str:
        """
        Combine definition's 'slots' and 'grammar_code' attributes.

        Returns:
            String with grammar data like (3v) or (2n), or an empty string if both are None.
        """
        sl_str = self.slots or ""
        gr_str = self.grammar_code or ""
        return f"({sl_str}{gr_str})" if sl_str or gr_str else ""
