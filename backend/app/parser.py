"""A small keyword parser for Hinglish, Hindi (Devanagari) and English.

This is not AI. It knows a fixed list of words. When it meets words it does not
know, it says so, and the rules then refuse to propose a restock.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from .models import ItemMatch, Observation


def _clean(text: str) -> str:
    # Drop the nukta so that spellings with and without the dot compare equal.
    text = unicodedata.normalize("NFD", text.lower()).replace("़", "")
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"n['’]t\b", " not", text)


def _words(text: str) -> frozenset[str]:
    return frozenset(_clean(text).split())


def _more(base: frozenset[str], text: str) -> frozenset[str]:
    return base | _words(text)


LEXICON = {
    "stain": _words("stain stains stained daag dag daagh dhabba dhabbe nishan nishaan mark marks spot spots दाग धब्बा धब्बे निशान"),
    "tear": _words("tear tears torn rip ripped hole holes phata phati phate phat fata fati fate ched chhed फटा फटी फटे फट छेद"),
    "loose_thread": _words("thread threads dhaaga dhaga dhage dhaage धागा धागे"),
    "other_damage": _words(
        "damage damaged defect defects defective problem issue issues kharab kharabi toota tooti tuta tuti "
        "broken faded udhda udhdi udhdhi khuli ganda gandi dirty shrunk smell badbu "
        "डैमेज खराब टूटा टूटी गंदा गंदी खराबी"
    ),
    "tag": _words("tag tags label टैग लेबल"),
    "missing": _words("missing gayab gaayab gayb removed gone hata hataya cut kata गायब मिसिंग हटा"),
    "good_match": _words("sahi sahee correct right same match matches matched matching wahi wohi vahi सही वही मैच"),
    "bad_match": _words("wrong galat alag different another dusra doosra dusri doosri mismatch badal badla गलत अलग दूसरा दूसरी"),
    "good_condition": _words("theek thik thik-thak ok okay fine good clean saaf saf achha accha acha ठीक साफ अच्छा"),
}

# English words as Chrome tends to write them when the language is set to Hindi.
for _kind, _spellings in {
    "stain": "स्टेन स्टेंस मार्क स्पॉट",
    "tear": "टोर्न टियर होल",
    "loose_thread": "थ्रेड",
    "other_damage": "डिफेक्ट प्रॉब्लम इश्यू डैमेज्ड ब्रोकन",
    "missing": "रिमूव",
    "good_match": "करेक्ट सेम राइट मैचिंग",
    "bad_match": "रॉन्ग रोंग डिफरेंट",
    "good_condition": "ओके फाइन क्लीन गुड",
}.items():
    LEXICON[_kind] = _more(LEXICON[_kind], _spellings)

# Words that deny "any problem at all" when negated, not one particular defect.
ANY_PROBLEM = _words("damage defect defects problem issue issues डैमेज डिफेक्ट प्रॉब्लम इश्यू")
EVERYTHING = _words("sab all everything सब ऑल")

ITEM_NOUNS = _words(
    "item product saman samaan maal piece cheez order kurta shirt dress anarkali jacket palazzo set "
    "आइटम सामान प्रोडक्ट कुर्ता शर्ट ड्रेस जैकेट"
)
COLOUR_NOUNS = _words("colour color rang कलर रंग")
SIZE_NOUNS = _words("size साइज")

LOCATIONS = {
    word: name
    for name, words in {
        "collar": "collar कॉलर कालर",
        "sleeve": "sleeve sleeves baazu bazu aasteen astin आस्तीन बाजू स्लीव",
        "pocket": "pocket jeb जेब पॉकेट",
        "neck": "neck gala gale गला गले",
        "button": "button buttons बटन",
        "zip": "zip zipper chain ज़िप चेन",
        "front": "front aage saamne आगे सामने",
        "back": "back peeche piche पीछे",
        "hem": "hem bottom neeche niche नीचे",
        "shoulder": "shoulder kandha kandhe कंधा कंधे",
        "cuff": "cuff cuffs कफ",
        "stitching": "stitching stitch silai सिलाई",
    }.items()
    for word in _words(words)
}

# "nahi" usually follows the thing it denies; "no" usually comes before it.
NEGATION_BEFORE = _words("no not without bina never बिना नो नॉट विदाउट")
NEGATION_AFTER = _words("nahi nahin nahee nhi nai नहीं नही")
JOINERS = _words("or ya nor या")
# "stain free" denies the word just before it. Anywhere else ("free size") it means nothing.
FREE = _words("free फ्री")
FREE_DENIES = ("stain", "tear", "other_damage")

FILLER = _words(
    "hai hain h tha thi the ho hua hui hue raha rahi rahe pe par me mein men ka ki ke ko se to toh bhi hi "
    "ek koi kuch ye yeh wo woh is it its a an there this that of on in at has have been are was does do did "
    "with all everything sab bilkul ekdum sara poora pura ji haan yes aaya aayi aaye aya ayi mila mili laga "
    "lagi lage karta karti kar kiya wala wali wale side left present intact condition customer return returned "
    "wapas right aur and but lekin magar dekha dekho bas sirf only thoda bahut one i see can "
    "है हैं था थी हो हुआ हुई रहा रही पर पे में का की के को से तो भी ही एक कोई कुछ ये यह वो वह इस सब बिलकुल बिल्कुल "
    "पूरा जी हाँ हां आया आई आए मिला मिली लगा लगी करता कर वाला वाली और लेकिन मगर बस सिर्फ थोड़ा"
) | JOINERS | _words("इज द ए ऑर्डर पीस साइड एंड बट")

UNSURE_PHRASES = [
    tuple(_clean(phrase).split())
    for phrase in (
        "shayad", "maybe", "may be", "perhaps", "unsure", "not sure", "pata nahi", "pata nahin",
        "pata nhi", "lagta hai shayad", "ho sakta", "i think", "confirm nahi", "confused",
        "not know", "dont know", "no idea", "nahi pata", "malum nahi", "maloom nahi",
        "नहीं पता", "नही पता", "मालूम नहीं", "डोंट नो",
        "शायद", "पता नहीं", "पता नही", "हो सकता", "नॉट श्योर", "मे बी",
    )
]

CLAUSE_BREAK = re.compile(r"[,.;:!?।॥\n]+|(?<!\S)(?:aur|and|but|lekin|magar|और|लेकिन|मगर|एंड|बट)(?!\S)")
TOKEN = re.compile(r"[a-z0-9]+|[ऀ-ॣ०-ॿ]+")

DEFECT_KINDS = ("stain", "tear", "loose_thread", "other_damage")


@dataclass
class ParseResult:
    observations: list[Observation] = field(default_factory=list)
    item_match: ItemMatch = "unsure"
    # What the speaker was unsure about: observation types, "item" or "general".
    doubts: set[str] = field(default_factory=set)
    unknown_words: list[str] = field(default_factory=list)
    understood: bool = False  # at least one known statement was found
    denied: set[str] = field(default_factory=set)  # said not to be there
    # Where each denial was said to apply. None means "anywhere".
    denied_at: set[tuple[str, str | None]] = field(default_factory=set)
    all_clear: bool = False  # "no defect at all" or "everything is fine"

    @property
    def uncertain(self) -> bool:
        return bool(self.doubts)


def parse(transcript: str) -> ParseResult:
    result = ParseResult()
    matches: set[str] = set()

    for clause in CLAUSE_BREAK.split(_clean(transcript)):
        tokens = TOKEN.findall(clause or "")
        if not tokens:
            continue
        if _sounds_unsure(tokens):
            # Nothing in a doubtful clause is recorded as seen.
            result.doubts |= _topics(tokens)
            continue
        if _two_places_and_a_denial(tokens):
            # "sleeve pe daag hai collar pe nahi": which place is denied is a guess.
            result.doubts |= _topics(tokens)
            continue
        _parse_clause(tokens, result, matches)

    kinds = {item.type for item in result.observations}
    if "wrong_item" in kinds and "yes" in matches:
        result.item_match = "unsure"  # the speaker said both
    elif "no" in matches:
        result.item_match = "no"
    elif "yes" in matches:
        result.item_match = "yes"
    return result


def _sounds_unsure(tokens: list[str]) -> bool:
    return any(
        tuple(tokens[start : start + len(phrase)]) == phrase
        for phrase in UNSURE_PHRASES
        for start in range(len(tokens) - len(phrase) + 1)
    )


def _two_places_and_a_denial(tokens: list[str]) -> bool:
    places = {LOCATIONS[token] for token in tokens if token in LOCATIONS}
    return len(places) > 1 and bool((NEGATION_BEFORE | NEGATION_AFTER) & set(tokens))


def _kind_of(token: str) -> str | None:
    return next((kind for kind, words in LEXICON.items() if token in words), None)


def _topics(tokens: list[str]) -> set[str]:
    """What a doubtful clause was about, so a later correction can settle it."""
    kinds = {_kind_of(token) for token in tokens}
    topics = kinds & set(DEFECT_KINDS)
    if kinds & {"tag", "missing"}:
        topics.add("missing_tag")
    if kinds & {"good_match", "bad_match"}:
        topics.add("item")
    return topics or {"general"}


def _is_direction(tokens: list[str], index: int) -> bool:
    """'right sleeve' and 'right side' are places, not a verdict on the item."""
    following = tokens[index + 1 : index + 2]
    if tokens[index] not in ("right", "राइट") or not following:
        return False
    return following[0] in ("side", "साइड") or following[0] in LOCATIONS


def _negated(tokens: list[str], targets: dict[int, str]) -> set[int]:
    """Give each negation word to one keyword, plus any joined to it by 'or'."""
    negated: set[int] = set()
    for index, token in enumerate(tokens):
        before = [i for i in targets if index - 4 <= i < index]
        after = [i for i in targets if index < i <= index + 3]
        if token in NEGATION_BEFORE:
            chosen = min(after) if after else max(before, default=None)
        elif token in NEGATION_AFTER:
            # "silai nahi khuli": the word right after wins if nothing is right before.
            if index + 1 in targets and index - 1 not in targets:
                chosen = index + 1
            else:
                chosen = max(before) if before else min(after, default=None)
        else:
            continue
        if chosen is None:
            continue
        negated.add(chosen)
        for other in targets:
            low, high = sorted((other, chosen))
            if other != chosen and high - low <= 3 and JOINERS & set(tokens[low + 1 : high]):
                negated.add(other)
    return negated


def _nearest(index: int, candidates: list[int], reach: int) -> int | None:
    close = [i for i in candidates if abs(i - index) <= reach]
    return min(close, key=lambda i: (abs(i - index), i), default=None)


def _parse_clause(tokens: list[str], result: ParseResult, matches: set[str]) -> None:
    targets = {
        i: kind
        for i, token in enumerate(tokens)
        if (kind := _kind_of(token)) and not _is_direction(tokens, i)
    }
    negated = _negated(tokens, targets)
    freed = {i for i, token in enumerate(tokens) if token in FREE and targets.get(i - 1) in FREE_DENIES}
    negated |= {i - 1 for i in freed}
    places = [i for i, token in enumerate(tokens) if token in LOCATIONS]
    nouns = [i for i, token in enumerate(tokens) if token in ITEM_NOUNS | COLOUR_NOUNS | SIZE_NOUNS]
    has_missing_word = "missing" in targets.values()
    has_tag = "tag" in targets.values()
    known = FILLER | NEGATION_BEFORE | NEGATION_AFTER | ITEM_NOUNS | COLOUR_NOUNS | SIZE_NOUNS
    unknown = [
        token
        for index, token in enumerate(tokens)
        if index not in targets and index not in freed and token not in known and token not in LOCATIONS and not token.isdigit()
    ]

    everything = [i for i, token in enumerate(tokens) if token in EVERYTHING]
    says_all_fine = any(
        kind in ("good_condition", "good_match") and i not in negated and _nearest(i, everything, reach=2) is not None
        for i, kind in targets.items()
    )
    denies_any_problem = not places and any(tokens[i] in ANY_PROBLEM for i in negated)
    if says_all_fine or denies_any_problem:
        result.all_clear = result.understood = True

    def observe(kind: str, index: int) -> None:
        place = _nearest(index, places, reach=6)
        found = Observation(type=kind, location=LOCATIONS[tokens[place]] if place is not None else None)
        if found not in result.observations:
            result.observations.append(found)

    def deny(kind: str, index: int) -> None:
        place = _nearest(index, places, reach=6)
        result.denied.add(kind)
        result.denied_at.add((kind, LOCATIONS[tokens[place]] if place is not None else None))

    for index, kind in targets.items():
        denied = index in negated
        if kind in DEFECT_KINDS:
            result.understood = True
            if denied:
                deny(kind, index)
            else:
                observe(kind, index)
        elif kind == "tag":
            result.understood = True
            # "tag nahi hai" / "no tag" means missing. "tag missing" is handled below.
            if denied and not has_missing_word:
                observe("missing_tag", index)
            elif not has_missing_word and not unknown and not set(DEFECT_KINDS) & set(targets.values()):
                deny("missing_tag", index)  # "tag hai"
        elif kind == "missing":
            result.understood = True
            absent = "missing_tag" if has_tag else "other_damage"
            if denied:
                deny(absent, index)
            else:
                observe(absent, index)
        elif kind == "good_condition":
            result.understood = True
            if denied:
                observe("other_damage", index)
        else:
            noun = _nearest(index, nouns, reach=3)
            if noun is None:
                # "match nahi karta" on its own still talks about the item.
                if tokens[index].startswith(("match", "mismatch", "मैच")):
                    result.understood = True
                    good = (kind == "good_match") != denied and tokens[index] != "mismatch"
                    matches.add("yes" if good else "no")
                continue
            result.understood = True
            good = (kind == "good_match") != denied
            word = tokens[noun]
            if good:
                result.denied.add("wrong_colour" if word in COLOUR_NOUNS else "wrong_item")
            if word in COLOUR_NOUNS:
                if not good:
                    observe("wrong_colour", index)
                    matches.add("no")
            elif word in SIZE_NOUNS:
                if not good:
                    observe("wrong_item", index)
                    matches.add("no")
            else:
                matches.add("yes" if good else "no")
                if not good:
                    # "item ka colour galat hai" is a colour problem, not a wrong item.
                    if not COLOUR_NOUNS & set(tokens):
                        observe("wrong_item", index)

    for token in unknown:
        if token not in result.unknown_words:
            result.unknown_words.append(token)
