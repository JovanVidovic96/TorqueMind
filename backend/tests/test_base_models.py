"""Tests for the base models and helpers in `app.models.base`."""

import pytest
from neo4j.time import DateTime
from pydantic import ValidationError

from app.models.base import Language, NodeModel, new_id, pick_text


class CarModel(NodeModel):
    """Minimal node model for the tests."""

    mileage_km: int


def test_graph_properties_become_json() -> None:
    properties = {
        "id": "car-1",
        "createdAt": DateTime.from_iso_format("2026-12-19T10:00:00+00:00"),
        "updatedAt": DateTime.from_iso_format("2026-12-20T11:30:00+00:00"),
        "mileageKm": 120000,
    }

    car = CarModel.model_validate(properties)

    assert car.mileage_km == 120000
    assert car.model_dump(mode="json", by_alias=True) == {
        "id": "car-1",
        "createdAt": "2026-12-19T10:00:00Z",
        "updatedAt": "2026-12-20T11:30:00Z",
        "mileageKm": 120000,
    }


def test_missing_property_is_rejected() -> None:
    with pytest.raises(ValidationError):
        CarModel.model_validate({"id": "car-1"})


def test_new_ids_are_unique() -> None:
    assert new_id() != new_id()


@pytest.mark.parametrize(
    ("language", "sr", "expected"),
    [
        ("sr", "Kočnica", "Kočnica"),
        ("en", "Kočnica", "Brake"),
        ("sr", None, "Brake"),
        ("sr", "", "Brake"),
    ],
)
def test_pick_text_falls_back_to_english(
    language: Language, sr: str | None, expected: str
) -> None:
    assert pick_text(language, "Brake", sr) == expected
