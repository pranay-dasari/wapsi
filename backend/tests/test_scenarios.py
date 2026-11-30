"""Cases found by scenario testing: wording that gave a wrong proposal."""

import pytest

from app.correction import apply_correction
from app.parser import parse
from app.rules import decide


def found(reading):
    return {(o.type, o.location) for o in reading.observations}


@pytest.mark.parametrize(
    "first, correction",
    [
        ("item sahi hai collar pe stain hai", "sleeve pe daag hai collar pe nahi"),
        ("item sahi hai collar pe stain hai", "collar pe nahi sleeve pe daag hai"),
        ("item sahi hai sleeve pe daag hai", "collar pe daag nahi hai"),
        ("item sahi hai daag hai", "collar pe daag nahi"),
    ],
)
def test_denial_about_one_place_never_leads_to_restock(first, correction):
    reading, _ = apply_correction(parse(first), correction)
    assert "stain" in {o.type for o in reading.observations}
    assert decide(reading, order_known=True).action != "restock"


@pytest.mark.parametrize("correction", ["stain nahi hai", "collar pe daag nahi hai"])
def test_denial_of_the_same_place_still_removes(correction):
    reading, _ = apply_correction(parse("item sahi hai collar pe stain hai"), correction)
    assert found(reading) == set()


def test_denial_and_new_place_in_two_clauses_moves_the_stain():
    reading, _ = apply_correction(
        parse("item sahi hai collar pe stain hai"), "collar pe daag nahi, sleeve pe daag hai"
    )
    assert found(reading) == {("stain", "sleeve")}


@pytest.mark.parametrize(
    "text, action",
    [
        ("item sahi hai, stain free", "restock"),
        ("item sahi hai, damage free", "restock"),
        ("free size kurta, item sahi hai, daag hai", "claim_draft"),
        ("item sahi hai but I don't know about the stain", "manual_review"),
        ("item sahi hai, stain ka nahi pata", "manual_review"),
    ],
)
def test_free_and_not_knowing(text, action):
    assert decide(parse(text), order_known=True).action == action
