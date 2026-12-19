from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import uuid4

from neo4j.time import DateTime
from pydantic import BaseModel, BeforeValidator, ConfigDict
from pydantic.alias_generators import to_camel

Language = Literal["sr", "en"]


def to_python_datetime(value: Any) -> Any:
    return value.to_native() if isinstance(value, DateTime) else value


GraphDateTime = Annotated[datetime, BeforeValidator(to_python_datetime)]


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class NodeModel(ApiModel):
    id: str
    created_at: GraphDateTime
    updated_at: GraphDateTime


def new_id() -> str:
    return str(uuid4())


def pick_text(language: Language, en: str, sr: str | None) -> str:
    if language == "sr" and sr:
        return sr
    return en
