"""Read the words (by model if configured, else keyword rules), then apply the action rules."""

from dataclasses import dataclass

from .config import Settings
from .correction import apply_correction
from .llm import ModelFailed, ask_model
from .models import Source
from .parser import ParseResult, parse
from .rules import Decision, decide

FALLBACK_NOTE = "The model did not give a usable answer, so keyword rules were used."


@dataclass
class Analysis:
    reading: ParseResult
    decision: Decision
    source: Source


def analyse(settings: Settings, text: str, order_known: bool) -> Analysis:
    note = None
    if settings.model_ready:
        try:
            reading = ask_model(settings, text)
            return Analysis(reading, _check_restock(decide(reading, order_known), parse(text)), "model")
        except ModelFailed:
            note = FALLBACK_NOTE
    reading = parse(text)
    return Analysis(reading, _noted(decide(reading, order_known), note), "rules")


def analyse_correction(
    settings: Settings, previous: ParseResult, text: str, order_known: bool
) -> Analysis:
    note = None
    if settings.model_ready:
        try:
            reading = ask_model(settings, text, earlier=previous)
            if not reading.understood:
                return Analysis(previous, _not_understood(), "model")
            return Analysis(reading, _check_restock(decide(reading, order_known), parse(text)), "model")
        except ModelFailed:
            note = FALLBACK_NOTE
    reading, understood = apply_correction(previous, text)
    decision = decide(reading, order_known) if understood else _not_understood()
    return Analysis(reading, _noted(decision, note), "rules")


def _not_understood() -> Decision:
    # Keep what was recorded, but do not let an unclear correction pass.
    return Decision("manual_review", "The correction was not understood. Say it again.")


def _check_restock(decision: Decision, keywords: ParseResult) -> Decision:
    """A model may not propose restock when the keyword rules hear a problem or doubt."""
    if decision.action == "restock" and (keywords.observations or keywords.doubts):
        return Decision("manual_review", "The model and the keyword check disagree.")
    return decision


def _noted(decision: Decision, note: str | None) -> Decision:
    return Decision(decision.action, f"{note} {decision.reason}") if note else decision
