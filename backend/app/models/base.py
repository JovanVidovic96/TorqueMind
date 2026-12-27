"""Base Pydantic models and helpers shared by all API models."""

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import uuid4

from neo4j.time import DateTime
from pydantic import BaseModel, BeforeValidator, ConfigDict
from pydantic.alias_generators import to_camel

Language = Literal["sr", "en"]


def to_python_datetime(value: Any) -> Any:
    """Convert a Neo4j `DateTime` to a Python `datetime`; pass other values through."""
    return value.to_native() if isinstance(value, DateTime) else value


GraphDateTime = Annotated[datetime, BeforeValidator(to_python_datetime)]
"""A `datetime` that also accepts Neo4j's `DateTime`."""


class ApiModel(BaseModel):
    """Base model: snake_case in Python, camelCase in JSON and in the graph."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class NodeModel(ApiModel):
    """Base for graph nodes with the common `id` and UTC timestamps."""

    id: str
    created_at: GraphDateTime
    updated_at: GraphDateTime


def new_id() -> str:
    """Return a new node id (random UUID)."""
    return str(uuid4())


def pick_text(language: Language, en: str, sr: str | None) -> str:
    """Return the Serbian text when asked for and present, else the English one."""
    if language == "sr" and sr:
        return sr
    return en
