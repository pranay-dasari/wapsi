"""Which action may be proposed. These rules decide, whoever read the transcript."""

from dataclasses import dataclass

from .models import Action
from .parser import ParseResult

CLAIM_DEFECTS = {"stain", "tear", "missing_tag"}


@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str


def decide(reading: ParseResult, order_known: bool) -> Decision:
    kinds = {item.type for item in reading.observations}

    # Manual review wins over everything else.
    if not order_known:
        return Decision("manual_review", "This order ID is not in the order list.")
    if reading.uncertain:
        return Decision("manual_review", "The speaker sounded unsure, or the words could mean two things.")
    if not reading.understood:
        return Decision("manual_review", "No inspection finding was understood.")
    if reading.item_match == "unsure":
        return Decision("manual_review", "It was not said whether this is the right item.")

    if reading.item_match == "no":
        return Decision("claim_draft", "Wrong item or colour.")
    if kinds & CLAIM_DEFECTS:
        return Decision("claim_draft", "Stain, tear or missing tag reported.")
    if kinds:
        return Decision("manual_review", "A problem was reported that the claim rules do not cover.")
    if reading.unknown_words:
        words = ", ".join(reading.unknown_words[:5])
        return Decision("manual_review", f"Some words were not understood: {words}.")
    return Decision("restock", "Right item and no defect reported.")
