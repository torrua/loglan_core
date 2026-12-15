"""
This module contains a basic Syllable Model
"""

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Mapped, mapped_column

from .base import BaseModel
from .service.annotated_types import str_008, str_032
from .service.table_names import T_NAME_SYLLABLES


class BaseSyllable(BaseModel):
    """Base Syllable's DB Model

    Describes a table structure for storing information about loglan syllables.

    <details><summary>Show Examples</summary><p>
    ```python
    {'id': 37, 'name': 'zv', 'type_': 'InitialCC', 'allowed': True}

    {'id': 38, 'name': 'cdz', 'type_': 'UnintelligibleCCC', 'allowed': False}
    ```
    </p></details>
    """

    __tablename__ = T_NAME_SYLLABLES

    def __str__(self) -> str:
        """
        Returns:
        """
        return (
            f"<{self.__class__.__name__}"
            f"{' ID ' + str(self.id) + ' ' if self.id else ' '}"
            f"{self.name} ({self.type_})>"
        )

    name: Mapped[str_008] = mapped_column(nullable=False)
    """*Syllable itself*  
            **str** : max_length=8, nullable=False, unique=False"""
    type_: Mapped[str_032] = mapped_column("type", nullable=False)
    """*Syllable's type*  
            **str** : max_length=8, nullable=False, unique=False"""
    allowed: Mapped[bool] = mapped_column(nullable=False)
    """*Is this syllable acceptable in grammar*  
            **bool** : nullable=False, unique=False"""

    @classmethod
    def allowed_only(cls) -> ColumnElement[bool]:
        """Filter only grammatically allowed syllables."""
        return cls.allowed.is_(True)

    @classmethod
    def by_type(cls, type_: str) -> ColumnElement[bool]:
        """Filter syllables by syllable type."""
        return cls.type_ == type_
