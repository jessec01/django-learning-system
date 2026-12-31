from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .person_mapper import PersonMapper

__all__ = ["PersonMapper"]


def __getattr__(name: str):
    if name == "PersonMapper":
        from .person_mapper import PersonMapper

        return PersonMapper
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
