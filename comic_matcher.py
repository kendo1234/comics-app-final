"""Match a comic in the collection to the right Comic Vine entry.

A cover is only accepted when the series and the volume (number or name) both
match, so an uncertain lookup returns nothing instead of the wrong book.
"""
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Set

STOPWORDS = {"the", "a", "an", "and", "of", "by", "s", "in", "part"}
# Words that describe a format rather than a story
EDITION_WORDS = {
    "edition", "omnibus", "deluxe", "perfect", "collection", "collected", "complete",
    "new", "tpb", "hc", "vol", "volume", "book", "event", "max", "marvel", "knights",
    "anniversary", "30th",
}
COLLECTED = re.compile(r"\b(vol|volume|book|tpb|hc|gn|omnibus|hardcover)\b", re.I)
# "Volume Two: Old English" is the book "Old English"
SPELLED_VOLUME = re.compile(
    r"\b(vol|volume|book)\.?\s+(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b", re.I
)
SINGLE_ISSUE = re.compile(
    r"\b(part|chapter)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|[ivx]+)\b|\bfinale\b", re.I
)

# Foreign editions often share a series name, so English-language publishers win ties
ENGLISH_PUBLISHERS = {
    "marvel", "dc comics", "image", "viz", "dark horse comics", "vertigo", "boom! studios",
    "idw publishing", "kodansha comics usa", "yen press", "seven seas entertainment",
    "dynamite entertainment", "oni press", "titan comics", "fantagraphics", "valiant",
}


def _foreign(item: Dict) -> bool:
    publisher = item.get("publisher")
    name = (publisher.get("name") if isinstance(publisher, dict) else "") or ""
    return bool(name) and name.lower() not in ENGLISH_PUBLISHERS


def _unasked_omnibus(text: str, target: "Target") -> bool:
    return "omnibus" in text.lower() and not target.omnibus


def tokens(text: str) -> List[str]:
    text = (text or "").replace("\u00d7", " x ").replace("\u2019", "'")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"(?<=\b\w)\.(?=\w\b)|(?<=\b\w)\.(?=\s|$)|'", "", text.lower())
    return [word for word in re.findall(r"[a-z0-9]+", text) if word not in STOPWORDS]


def _same_word(a: str, b: str) -> bool:
    if a == b:
        return True
    # Tolerate typos in longer words, such as "Bizzarre"
    return min(len(a), len(b)) >= 5 and SequenceMatcher(None, a, b).ratio() >= 0.88


def _missing(wanted: Set[str], found: Set[str]) -> Set[str]:
    return {w for w in wanted if not any(_same_word(w, f) for f in found)}


@dataclass
class Target:
    series: str
    name: str
    number: Optional[str]
    creators: Set[str]
    omnibus: bool = False

    @property
    def query(self) -> str:
        return f"{self.series} {self.name}".strip()


def parse_comic(comic) -> Target:
    """Split a comic into series, volume name and volume number."""
    series = re.sub(r"\([^)]*\)", " ", comic.title)
    series = " ".join(series.split())
    volume = " ".join(re.sub(r"\([^)]*\)", " ", str(comic.volume or "")).split())
    number = None

    leading = re.match(r"^(\d+)\s*:\s*(.+)$", volume)
    trailing = re.match(r"^(.*?)\s*(?:\bvol(?:ume)?\.?\s*)?(\d+)$", volume, re.I)
    if leading:
        # The story name identifies the book; the number may be the owner's own
        name = leading.group(2)
    elif trailing:
        name, number = trailing.group(1), trailing.group(2)
    else:
        name = volume

    if not set(tokens(name)) - EDITION_WORDS:
        name = ""
        number = number or "1"
    return Target(series, name.strip(), number, set(tokens(f"{comic.writer} {comic.artist}")),
                  "omnibus" in f"{comic.title} {comic.volume}".lower())


def _series_name(item: Dict) -> str:
    volume = item.get("volume")
    return (volume.get("name") if isinstance(volume, dict) else "") or ""


def _extra_words(wanted: Set[str], found: Set[str], target: Target) -> int:
    allowed = wanted | EDITION_WORDS | {c + "s" for c in target.creators} | target.creators
    return len(_missing(found, allowed))


def rank_series(target: Target, results: List[Dict]) -> List[Dict]:
    """Series that could hold a numbered volume, best first."""
    wanted = set(tokens(target.query)) - EDITION_WORDS
    ranked = []
    for position, item in enumerate(results):
        found = set(tokens(item.get("name")))
        if not wanted or _missing(wanted, found):
            continue
        extra = {w for w in found if not w.isdigit()}
        if _extra_words(wanted, extra, target):
            continue  # a different series, such as "Monster x Monster" for "Monster"
        omnibus = _unasked_omnibus(item.get("name") or "", target)
        ranked.append((_foreign(item), omnibus, position, item))
    return [item for *_, item in sorted(ranked, key=lambda r: r[:3])]


def find_numbered(target: Target, issues: List[Dict]) -> Optional[Dict]:
    """The collected volume with the target's number, ignoring single issues."""
    for issue in issues:
        if str(issue.get("issue_number") or "").strip() != target.number:
            continue
        name = issue.get("name") or ""
        if COLLECTED.search(name) and not SINGLE_ISSUE.search(name):
            return issue
    return None


def rank_named(target: Target, results: List[Dict]) -> List[Dict]:
    """Entries whose name matches a named volume, best first."""
    name = set(tokens(target.name))
    series = set(tokens(target.series)) - EDITION_WORDS
    ranked = []
    for position, item in enumerate(results):
        title = item.get("name") or ""
        full = f"{_series_name(item)} {title}"
        found = set(tokens(SPELLED_VOLUME.sub(r"\1", full)))
        if _missing(name - EDITION_WORDS, found) or SINGLE_ISSUE.search(title):
            continue
        count = item.get("count_of_issues")
        if count and count > 1:
            continue  # a whole series, not one book
        if _extra_words(name | series, {w for w in found if not w.isdigit()}, target):
            continue  # a different story that contains the same words
        if _missing(series, found) and len(name) < 2:
            continue  # one word is too little to match a story outside its series
        collected = bool(count == 1 or COLLECTED.search(full))
        number = str(item.get("issue_number") or "").strip()
        if not collected and number != "1":
            continue  # a single issue that shares the story's name
        omnibus = _unasked_omnibus(full, target)
        ranked.append((_foreign(item), omnibus, not collected, position, item))
    return [item for *_, item in sorted(ranked, key=lambda r: r[:4])]
