"""Per-volume value estimates: eBay UK asking prices, with manual overrides.

Prices live in their own metadata file keyed by comic id (like image
metadata), so the comic records and CSV stay unchanged.
"""
import base64
import json
import os
import re
import statistics
import unicodedata
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

EBAY_TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
EBAY_SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"
EBAY_SCOPE = "https://api.ebay.com/oauth/api_scope"

# Listings that are not a single copy of the volume we are pricing.
EXCLUDE_PATTERNS = [
    r"\blots?\b", r"\bbundles?\b", r"\bjob\s*lots?\b", r"\bsets?\b", r"\bcomplete\b",
    r"\bcollection of\b", r"\bcgc\b", r"\bcbcs\b", r"\bgraded\b", r"\bsigned\b",
    r"\bsketch\b", r"\bwholesale\b", r"\bfacsimile\b", r"\bposter\b", r"\bfigures?\b",
    r"\bt-?shirt\b", r"\bart\s*prints?\b", r"\bdvd\b", r"\bblu-?ray\b",
    r"\bkey\s*(?:ring|chain)s?\b", r"\bstickers?\b", r"\bleather\b", r"\bpins?\b",
    r"\b\d+\s*(?:-|–|to)\s*\d+(?!\d)",  # ranges like "1-9", "1 to 4", "1-30vol"
    r"\bvols?\.?\s*\d+\s*(?:,|&|\+|and)\s*\d+",  # "vol 1 & 2"
]
# A different product or language edition, unless the comic itself is that edition
# (e.g. "Absolute Batman" or a "Deluxe" title keeps those words).
EDITION_WORDS = {
    "deluxe", "omnibus", "absolute", "compendium", "hardcover", "hardback",
    "japanese", "french", "german", "spanish", "italian", "polish", "portuguese",
    "korean", "chinese", "japan", "francais", "deutsch", "edizione", "edicion",
}
STOPWORDS = {"the", "a", "an", "of", "and", "by", "vol", "volume", "new", "edition"}


@dataclass
class ComicPrice:
    comic_id: int
    amount: float
    currency: str = "GBP"
    source: str = "manual"  # "manual" or "ebay"
    sample_size: int = 0
    low: Optional[float] = None
    high: Optional[float] = None
    query: str = ""
    listing_urls: List[str] = field(default_factory=list)
    updated_at: int = 0


class ComicPriceService:
    def __init__(
        self,
        metadata_file: str = "comic_prices.json",
        ebay_app_id: str = "",
        ebay_cert_id: str = "",
        marketplace: str = "EBAY_GB",
        currency: str = "GBP",
        timeout: int = 10,
        opener: Optional[Callable] = None,
        clock: Callable[[], float] = time.time,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.metadata_file = metadata_file
        self.ebay_app_id = ebay_app_id
        self.ebay_cert_id = ebay_cert_id
        self.marketplace = marketplace
        self.currency = currency
        self.timeout = timeout
        self.opener = opener or urlopen
        self.clock = clock
        self.sleep = sleep
        self._token = ""
        self._token_expires = 0.0
        self.prices: Dict[int, ComicPrice] = {}
        self.load()

    # ---------- storage ----------
    def load(self):
        self.prices = {}
        if not os.path.exists(self.metadata_file):
            return
        try:
            with open(self.metadata_file, "r") as f:
                data = json.load(f)
            self.prices = {int(k): ComicPrice(**v) for k, v in data.items()}
        except Exception as e:
            print(f"Error loading comic prices: {e}")

    def save(self):
        try:
            with open(self.metadata_file, "w") as f:
                json.dump({str(k): asdict(v) for k, v in self.prices.items()}, f, indent=2)
        except Exception as e:
            print(f"Error saving comic prices: {e}")

    @property
    def ebay_configured(self) -> bool:
        return bool(self.ebay_app_id and self.ebay_cert_id)

    def get(self, comic_id: int) -> Optional[ComicPrice]:
        return self.prices.get(comic_id)

    def get_map(self, comic_ids: List[int]) -> Dict[int, Dict]:
        return {i: self.to_public_dict(self.prices[i]) for i in comic_ids if i in self.prices}

    def to_public_dict(self, price: ComicPrice) -> Dict:
        return asdict(price)

    # ---------- manual ----------
    def set_manual(self, comic_id: int, amount) -> ComicPrice:
        value = parse_amount(amount)
        if value is None:
            raise ValueError("Price must be a number of 0 or more.")
        price = ComicPrice(comic_id=comic_id, amount=value, currency=self.currency,
                           source="manual", updated_at=int(self.clock()))
        self.prices[comic_id] = price
        self.save()
        return price

    def remove(self, comic_id: int) -> bool:
        removed = self.prices.pop(comic_id, None) is not None
        if removed:
            self.save()
        return removed

    # ---------- eBay ----------
    def lookup(self, comic) -> Optional[ComicPrice]:
        """Estimate a comic's value from eBay listings and store it.

        Never overwrites a manual price. Returns None when no usable listing
        is found (any earlier eBay estimate is kept).
        """
        existing = self.prices.get(comic.id)
        if existing and existing.source == "manual":
            return existing

        query = build_query(comic)
        items = self._search(query)
        prices, urls = [], []
        for item in items:
            if not listing_matches(item.get("title", ""), comic):
                continue
            amount = _item_amount(item, self.currency)
            if amount is None:
                continue
            prices.append(amount)
            if item.get("itemWebUrl"):
                urls.append(item["itemWebUrl"])

        prices = trim_outliers(prices)
        if not prices:
            return None

        price = ComicPrice(
            comic_id=comic.id,
            amount=round(statistics.median(prices), 2),
            currency=self.currency,
            source="ebay",
            sample_size=len(prices),
            low=min(prices),
            high=max(prices),
            query=query,
            listing_urls=urls[:5],
            updated_at=int(self.clock()),
        )
        self.prices[comic.id] = price
        self.save()
        return price

    def bulk_lookup(self, comics: List, after_id: int = 0, limit: int = 15, refresh: bool = False) -> Dict:
        """Price one batch of comics, walking the collection in id order.

        Manual prices are never touched; existing eBay estimates are skipped
        unless refresh is set. Pass the returned next_after_id to continue.
        """
        def wanted(comic):
            existing = self.prices.get(comic.id)
            if existing and existing.source == "manual":
                return False
            return refresh or existing is None

        pending = sorted((c for c in comics if c.id > after_id and wanted(c)), key=lambda c: c.id)
        batch = pending[:max(1, limit)]
        results = {"priced": [], "not_found": [], "failed": []}
        for comic in batch:
            try:
                price = self.lookup(comic)
                (results["priced"] if price else results["not_found"]).append(comic.id)
            except ValueError as e:
                results["failed"].append({"comic_id": comic.id, "error": str(e)})
                if not self.ebay_configured or "credentials" in str(e):
                    results["stopped"] = str(e)
                    break
        results["next_after_id"] = batch[-1].id if batch else after_id
        results["remaining"] = max(0, len(pending) - len(batch))
        return results

    def _get_token(self) -> str:
        if not self.ebay_configured:
            raise ValueError("eBay API credentials are not configured.")
        if self._token and self.clock() < self._token_expires - 60:
            return self._token
        basic = base64.b64encode(f"{self.ebay_app_id}:{self.ebay_cert_id}".encode()).decode()
        request = Request(
            EBAY_TOKEN_URL,
            data=urlencode({"grant_type": "client_credentials", "scope": EBAY_SCOPE}).encode(),
            headers={"Authorization": f"Basic {basic}",
                     "Content-Type": "application/x-www-form-urlencoded"},
        )
        # eBay occasionally rejects valid credentials (e.g. while a new keyset
        # propagates), so retry a couple of times before giving up.
        attempts = 3
        for attempt in range(attempts):
            try:
                payload = json.loads(self.opener(request, timeout=self.timeout).read().decode("utf-8"))
                break
            except HTTPError as e:
                if e.code == 401 and attempt < attempts - 1:
                    self.sleep(1.5)
                    continue
                raise ValueError(f"eBay rejected the API credentials (HTTP {e.code}).") from e
            except URLError as e:
                raise ValueError(f"Could not reach eBay: {e.reason}") from e
        self._token = payload.get("access_token", "")
        self._token_expires = self.clock() + int(payload.get("expires_in", 7200))
        if not self._token:
            raise ValueError("eBay did not return an access token.")
        return self._token

    def _search(self, query: str) -> List[Dict]:
        token = self._get_token()
        params = {
            "q": query,
            "limit": 50,
            "filter": f"buyingOptions:{{FIXED_PRICE}},priceCurrency:{self.currency}",
        }
        request = Request(
            f"{EBAY_SEARCH_URL}?{urlencode(params)}",
            headers={"Authorization": f"Bearer {token}",
                     "X-EBAY-C-MARKETPLACE-ID": self.marketplace},
        )
        try:
            payload = json.loads(self.opener(request, timeout=self.timeout).read().decode("utf-8"))
        except HTTPError as e:
            raise ValueError(f"eBay search failed (HTTP {e.code}).") from e
        except URLError as e:
            raise ValueError(f"Could not reach eBay: {e.reason}") from e
        return payload.get("itemSummaries", []) or []


# ---------- helpers (pure, tested directly) ----------
def parse_amount(value) -> Optional[float]:
    try:
        amount = round(float(str(value).replace("£", "").replace(",", "").strip()), 2)
    except (TypeError, ValueError):
        return None
    return amount if amount >= 0 else None


def _fold(text: str) -> str:
    """Lower-case and strip accents so 'Mélange' matches 'Melange'."""
    decomposed = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower().replace("'", "").replace("’", "")


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", _fold(text))


VOLUME_LABEL = r"(?:vol(?:ume)?\.?|v|book|omnibus|#|no\.?)"


def _split_volume(volume: str):
    """'7' -> (7, ''); '3: Demon Star (New 52)' -> (3, 'Demon Star (New 52)');
    'Plague of Frogs Omnibus Vol. 1' -> (1, 'Plague of Frogs Omnibus'); 'God World' -> (None, 'God World')."""
    volume = str(volume).strip()
    if volume.isdigit():
        return int(volume), ""
    leading = re.match(r"^0*(\d{1,3})\s*[:.\-–]\s*(.+)$", volume)
    if leading:
        return int(leading.group(1)), leading.group(2)
    trailing = re.match(rf"^(.*?)(?:\s*{VOLUME_LABEL})?\s*0*(\d{{1,3}})$", volume, re.I)
    if trailing and trailing.group(1).strip():
        return int(trailing.group(2)), trailing.group(1)
    return None, volume


def build_query(comic) -> str:
    parts = [" ".join(str(comic.title).split())]
    volume = str(comic.volume).strip()
    if volume:
        parts.append(f"vol {volume}" if volume.isdigit() else volume)
    volume_title = getattr(comic, "volume_title", "")
    if volume_title:
        parts.append(volume_title)
    return " ".join(parts)


def listing_matches(listing_title: str, comic) -> bool:
    """A listing counts if it names the series, this volume, and is a single copy."""
    text = _fold(listing_title)
    volume_title = getattr(comic, "volume_title", "") or ""
    comic_text = _fold(f"{comic.title} {comic.volume} {volume_title}")

    # Skip lots, sets, merch... unless the comic itself is described that way
    # (e.g. "X of Swords: Complete Event").
    if any(re.search(p, text) and not re.search(p, comic_text) for p in EXCLUDE_PATTERNS):
        return False

    listing_words = set(_words(text))
    if (listing_words & EDITION_WORDS) - set(_words(comic_text)):
        return False
    series_words = [w for w in _words(comic.title) if w not in STOPWORDS] or _words(comic.title)
    if not all(w in listing_words for w in series_words):
        # Dotted acronyms: "B.P.R.D." is listed as "BPRD"
        acronym = "".join(w for w in series_words if len(w) == 1)
        if len(acronym) < 2 or acronym not in listing_words:
            return False
        if not all(w in listing_words for w in series_words if len(w) > 1):
            return False

    number, volume_name = _split_volume(comic.volume)
    title_words = [
        w for w in _words(f"{volume_name} {volume_title}")
        if w not in STOPWORDS and w not in series_words and not w.isdigit()
    ]
    has_title = bool(title_words) and all(w in listing_words for w in title_words)

    if number is None:
        return has_title or not title_words

    labelled = [int(n) for n in re.findall(rf"\b{VOLUME_LABEL}\s*0*(\d{{1,3}})\b", text)]
    numbers = [int(n) for n in re.findall(r"(?<![\d.£$])0*(\d{1,3})(?![\d.])", text)]
    if labelled and number not in labelled:
        return False
    if number in labelled:
        return has_title or not volume_name
    if has_title:
        return True
    # Bare number, e.g. "Berserk 7 Kentaro Miura"
    return not volume_name and number in numbers


def _item_amount(item: Dict, currency: str) -> Optional[float]:
    price = item.get("price") or {}
    if price.get("currency") != currency:
        return None
    return parse_amount(price.get("value"))


def trim_outliers(prices: List[float]) -> List[float]:
    """Drop listings far from the median (wrong edition, damaged, collector bait)."""
    if len(prices) < 4:
        return sorted(prices)
    median = statistics.median(prices)
    return sorted(p for p in prices if median / 2.5 <= p <= median * 2.5)
