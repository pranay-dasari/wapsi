"""Shapes of the data the API accepts and returns."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ItemMatch = Literal["yes", "no", "unsure"]
Action = Literal["restock", "claim_draft", "manual_review"]
Status = Literal["draft", "proposed", "approved", "rejected"]
Source = Literal["model", "rules"]


class Order(BaseModel):
    id: str
    product: str
    colour: str
    size: str
    sku: str


class Observation(BaseModel):
    type: str
    location: str | None = None


class Inspection(BaseModel):
    id: int
    order_id: str
    transcript: str
    observations: list[Observation]
    # These stay empty until the transcript has been analysed.
    item_match: ItemMatch | None
    proposed_action: Action | None
    source: Source | None
    reason: str | None  # why this action was proposed
    corrections: list[str]
    status: Status
    video_path: str | None
    created_at: str
    decided_at: str | None


class NewInspection(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    order_id: str = Field(min_length=1, max_length=40)
    transcript: str = Field(min_length=1, max_length=2000)


class Correction(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=500)
