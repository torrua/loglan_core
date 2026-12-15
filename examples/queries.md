# Querying with Model Predicates (0.7.0+)

`loglan_core` uses native SQLAlchemy 2.0 `select(...)` statements combined with model-level `@classmethod` predicates.

## Words

```python
from sqlalchemy import select
from loglan_core import Word

# Filter by name (wildcards * and ?), type, event, and eager-load relations
stmt = (
    select(Word)
    .where(
        Word.by_name("kak*"),
        Word.by_type(type_x="Affix"),
        Word.by_event(),  # defaults to latest event
    )
    .options(*Word.eager_options())
)
words = session.scalars(stmt).unique().all()

# Search by English key, author, etymology (origin / origin_x), or substring
by_key = session.scalars(select(Word).where(Word.by_key("act", language="en"))).all()
by_author = session.scalars(select(Word).where(Word.by_author("JCB"))).all()
by_origin = session.scalars(select(Word).where(Word.by_origin_x("*program*"))).all()
found = session.scalars(select(Word).where(Word.search("proga"))).all()
```

## Definitions, Keys, Types, and Events

```python
from sqlalchemy import select
from loglan_core import Definition, Event, Key, Type

defs = session.scalars(
    select(Definition).where(
        Definition.by_key("program", language="en"),
        Definition.by_language("en"),
        Definition.by_event(),
    )
).all()

keys = session.scalars(
    select(Key).where(Key.by_word("act*", case_sensitive=False), Key.by_language("en"))
).all()

cpx_types = session.scalars(select(Type).where(Type.by_type(group="Cpx"))).all()
latest_event = session.scalar(select(Event).where(Event.latest()))
```

## Async Queries

```python
stmt = select(Word).where(Word.by_name("proga")).options(*Word.eager_options())
word = await async_session.scalar(stmt)
```
