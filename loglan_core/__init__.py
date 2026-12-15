"""
Main point for export DB models
"""

# fmt: off

from importlib.metadata import PackageNotFoundError, version

__author__ = "torrua"
__copyright__ = "Copyright 2024, loglan_core project"
__email__ = "torrua@gmail.com"
try:
    __version__ = version("Loglan-Core")
except PackageNotFoundError:
    __version__ = "0.7.0"

from loglan_core.relationships import (
    t_connect_authors,
    t_connect_keys,
    t_connect_words,
)

from .addons.word_linker import WordLinker
from .addons.word_sourcer import WordSource, WordSourcer
from .author import BaseAuthor as Author
from .base import BaseModel as Base
from .definition import BaseDefinition as Definition
from .event import BaseEvent as Event
from .key import BaseKey as Key
from .setting import BaseSetting as Setting
from .syllable import BaseSyllable as Syllable
from .type import BaseType as Type
from .word import BaseWord as Word
from .word_spell import BaseWordSpell as WordSpell

__all__ = (
    "Author",
    "Base",
    "Definition",
    "Event",
    "Key",
    "Setting",
    "Syllable",
    "Type",
    "Word",
    "WordLinker",
    "WordSource",
    "WordSourcer",
    "WordSpell",
    "t_connect_authors",
    "t_connect_keys",
    "t_connect_words",
)
