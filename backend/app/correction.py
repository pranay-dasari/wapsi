"""Apply a spoken or typed correction on top of an earlier reading."""

from .models import Observation
from .parser import DEFECT_KINDS, ParseResult, parse

WRONG_KINDS = {"wrong_item", "wrong_colour"}


def apply_correction(previous: ParseResult, text: str) -> tuple[ParseResult, bool]:
    """Return the new reading, and whether the correction was understood.

    "Stain nahi, dhaaga nikla hai" removes the stain, adds the loose thread and
    leaves everything else as it was.
    """
    new = parse(text)
    if not new.understood and not new.doubts:
        return previous, False

    kept = list(previous.observations)
    if new.all_clear:  # clears defects, not a wrong item or colour
        kept = [item for item in kept if item.type in WRONG_KINDS]
    kept = [item for item in kept if not _withdrawn(item, new)]
    match = new.item_match if new.item_match != "unsure" else previous.item_match
    if new.item_match == "yes":
        kept = [item for item in kept if item.type not in WRONG_KINDS]
    for item in new.observations:
        _add(kept, item)

    kinds = {item.type for item in kept}
    if new.item_match == "unsure":
        had_wrong = any(item.type in WRONG_KINDS for item in previous.observations)
        if "wrong_item" in {item.type for item in new.observations}:
            match = "unsure"  # the correction said both
        elif had_wrong and match == "no" and not kinds & WRONG_KINDS:
            match = "unsure"  # the reason for "no" was withdrawn

    doubts = set(previous.doubts)
    if new.understood:
        settled = new.denied | {item.type for item in new.observations} | {"general"}
        if new.item_match != "unsure":
            settled.add("item")
        if new.all_clear:
            settled |= {*DEFECT_KINDS, "missing_tag"}
        doubts -= settled

    unknown = [] if new.all_clear else list(previous.unknown_words)
    unknown += [word for word in new.unknown_words if word not in unknown]

    reading = ParseResult(
        observations=kept,
        item_match=match,
        doubts=doubts | new.doubts,
        unknown_words=unknown,
        understood=previous.understood or new.understood,
    )
    return reading, True


def _withdrawn(item: Observation, new: ParseResult) -> bool:
    """A denial about one place must not erase a finding somewhere else."""
    if item.type not in new.denied:
        return False
    places = {place for kind, place in new.denied_at if kind == item.type}
    return not places or None in places or item.location in places


def _add(observations: list[Observation], item: Observation) -> None:
    for index, existing in enumerate(observations):
        if existing.type == item.type:
            if item.location:
                observations[index] = item
            return
    observations.append(item)
