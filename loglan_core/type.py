"""
This module contains a basic Type Model
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ColumnElement, and_, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseModel
from .service.annotated_types import str_016, str_255
from .service.table_names import T_NAME_TYPES

if TYPE_CHECKING:
    from .word import BaseWord


class BaseType(BaseModel):
    """BaseType model"""

    __tablename__ = T_NAME_TYPES

    def __str__(self) -> str:
        """
        Returns:
        """
        return (
            f"<{self.__class__.__name__}"
            f"{' ID ' + str(self.id) + ' ' if self.id else ' '}"
            f"{self.type_} ({self.type_x})>"
        )

    type_: Mapped[str_016] = mapped_column(
        "type", nullable=False, index=True
    )  # E.g. 2-Cpx, C-Prim
    type_x: Mapped[str_016] = mapped_column(nullable=False, index=True)  # E.g. Predicate, Predicate
    group: Mapped[str_016] = mapped_column(nullable=False, index=True)  # E.g. Cpx, Prim
    parentable: Mapped[bool] = mapped_column(nullable=False)  # E.g. True, False
    description: Mapped[str_255 | None]  # E.g. Two-term Complex, ...

    words: Mapped[list[BaseWord]] = relationship(
        back_populates="type",
    )

    @classmethod
    def by_type(
        cls,
        type_: str | None = None,
        type_x: str | None = None,
        group: str | None = None,
    ) -> ColumnElement[bool]:
        """Filter types by type_, type_x, or group wildcard patterns."""
        values = ((cls.type_, type_), (cls.type_x, type_x), (cls.group, group))
        filters = [col.ilike(str(val).replace("*", "%")) for col, val in values if val]
        return and_(*filters) if filters else true()
