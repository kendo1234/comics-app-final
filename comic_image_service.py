import json
import os
import re
import time
from dataclasses import asdict, dataclass
from typing import Callable, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass
class ImageCandidate:
    provider: str
    provider_item_id: str
    title: str
    creators: str
    source_image_url: str
    thumbnail_url: str
    provider_item_url: str = ""
    attribution_label: str = ""
    cache_permission: str = "provider-hosted"


@dataclass
class ComicImageMetadata:
    comic_id: int
    provider: str
    provider_item_id: str
    source_image_url: str
    thumbnail_url: str
    provider_item_url: str = ""
    attribution_label: str = ""
    cached_image_path: str = ""
    status: str = "selected"
    cache_permission: str = "provider-hosted"
    updated_at: int = 0


class ComicImageService:
    def __init__(
        self,
        metadata_file: str = "comic_images.json",
        cache_dir: str = "static/comic_thumbnails",
        comic_vine_api_key: str = "",
        provider_enabled: bool = True,
        timeout: int = 8,
        opener: Optional[Callable] = None,
    ):
        self.metadata_file = metadata_file
        self.cache_dir = cache_dir
        self.comic_vine_api_key = comic_vine_api_key
        self.provider_enabled = provider_enabled
        self.timeout = timeout
        self.opener = opener or urlopen
        self.images: Dict[int, ComicImageMetadata] = {}
        self.load_metadata()

    def load_metadata(self):
        if not os.path.exists(self.metadata_file):
            self.images = {}
            return

        try:
            with open(self.metadata_file, "r") as f:
                data = json.load(f)
            self.images = {
                int(comic_id): ComicImageMetadata(**metadata)
                for comic_id, metadata in data.items()
            }
        except Exception as e:
            print(f"Error loading comic image metadata: {e}")
            self.images = {}

    def save_metadata(self):
        try:
            with open(self.metadata_file, "w") as f:
                json.dump(
                    {str(comic_id): asdict(metadata) for comic_id, metadata in self.images.items()},
                    f,
                    indent=2,
                )
        except Exception as e:
            print(f"Error saving comic image metadata: {e}")

    def get_metadata(self, comic_id: int) -> Optional[ComicImageMetadata]:
        return self.images.get(comic_id)

    def get_metadata_map(self, comic_ids: List[int]) -> Dict[int, Dict]:
        return {
            comic_id: self.to_public_dict(self.images[comic_id])
            for comic_id in comic_ids
            if comic_id in self.images
        }

    def to_public_dict(self, metadata: ComicImageMetadata) -> Dict:
        image_url = metadata.cached_image_path or metadata.thumbnail_url
        return {
            "comic_id": metadata.comic_id,
            "image_status": metadata.status,
            "cached_thumbnail_url": metadata.cached_image_path,
            "provider_thumbnail_url": metadata.thumbnail_url if not metadata.cached_image_path else "",
            "thumbnail_url": image_url,
            "provider": metadata.provider,
            "provider_item_id": metadata.provider_item_id,
            "provider_item_url": metadata.provider_item_url,
            "attribution_label": metadata.attribution_label,
            "cache_permission": metadata.cache_permission,
            "updated_at": metadata.updated_at,
        }

    def lookup_candidates(self, comic) -> List[ImageCandidate]:
        if not self.provider_enabled:
            raise ValueError("Image provider is disabled.")
        if not self.comic_vine_api_key:
            raise ValueError("Comic Vine API key is not configured.")

        query = self._build_query(comic)
        params = {
            "api_key": self.comic_vine_api_key,
            "format": "json",
            "query": query,
            "resources": "issue,volume",
            "field_list": "id,name,issue_number,volume,image,site_detail_url,resource_type",
            "limit": 10,
        }
        url = f"https://comicvine.gamespot.com/api/search/?{urlencode(params)}"
        request = Request(url, headers={"User-Agent": "ComicsApp/1.0"})

        try:
            response = self.opener(request, timeout=self.timeout)
            payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as e:
            raise ValueError(f"Comic Vine request failed with HTTP {e.code}.") from e
        except URLError as e:
            raise ValueError(f"Comic Vine request failed: {e.reason}") from e
        except Exception as e:
            raise ValueError(f"Comic Vine response could not be read: {e}") from e

        if payload.get("status_code") not in (1, "1"):
            message = payload.get("error") or "Comic Vine returned an unsuccessful response."
            raise ValueError(message)

        candidates = []
        for item in payload.get("results", []):
            candidate = self._candidate_from_comic_vine_item(item)
            if candidate:
                candidates.append(candidate)
        return candidates

    def select_candidate(self, comic_id: int, candidate_data: Dict) -> ComicImageMetadata:
        candidate = self._candidate_from_payload(candidate_data)
        return self.select_image_candidate(comic_id, candidate)

    def select_image_candidate(self, comic_id: int, candidate: ImageCandidate) -> ComicImageMetadata:
        cached_path = ""
        if candidate.cache_permission == "cache-allowed":
            cached_path = self._cache_image(candidate.source_image_url, comic_id)

        metadata = ComicImageMetadata(
            comic_id=comic_id,
            provider=candidate.provider,
            provider_item_id=candidate.provider_item_id,
            source_image_url=candidate.source_image_url,
            thumbnail_url=candidate.thumbnail_url,
            provider_item_url=candidate.provider_item_url,
            attribution_label=candidate.attribution_label,
            cached_image_path=cached_path,
            status="selected",
            cache_permission=candidate.cache_permission,
            updated_at=int(time.time()),
        )
        self.images[comic_id] = metadata
        self.save_metadata()
        return metadata

    def lookup_and_select_first(self, comic) -> Optional[ComicImageMetadata]:
        candidates = self.lookup_candidates(comic)
        if not candidates:
            return None
        return self.select_image_candidate(comic.id, candidates[0])

    def replace_with_manual_url(self, comic_id: int, image_url: str) -> ComicImageMetadata:
        image_url = image_url.strip()
        if not re.match(r"^https?://", image_url):
            raise ValueError("Manual image URL must start with http:// or https://.")

        cached_path = self._cache_image(image_url, comic_id)
        metadata = ComicImageMetadata(
            comic_id=comic_id,
            provider="manual",
            provider_item_id="",
            source_image_url=image_url,
            thumbnail_url=image_url,
            cached_image_path=cached_path,
            status="selected",
            cache_permission="cache-allowed",
            updated_at=int(time.time()),
        )
        self.images[comic_id] = metadata
        self.save_metadata()
        return metadata

    def remove_image(self, comic_id: int) -> Dict:
        self.images.pop(comic_id, None)
        self.save_metadata()
        return {
            "comic_id": comic_id,
            "image_status": "none",
            "thumbnail_url": "",
            "cached_thumbnail_url": "",
            "provider_thumbnail_url": "",
        }

    def bulk_lookup_and_select(self, comics: List, skip_existing: bool = True) -> Dict:
        results = {
            "selected": [],
            "skipped": [],
            "no_image": [],
            "failed": [],
        }

        for comic in comics:
            if skip_existing and comic.id in self.images:
                results["skipped"].append({
                    "comic_id": comic.id,
                    "title": comic.title,
                    "reason": "image already selected",
                })
                continue

            try:
                candidates = self.lookup_candidates(comic)
                if not candidates:
                    results["no_image"].append({
                        "comic_id": comic.id,
                        "title": comic.title,
                        "reason": "no candidates returned",
                    })
                    continue

                metadata = self.select_image_candidate(comic.id, candidates[0])
                results["selected"].append({
                    "comic_id": comic.id,
                    "title": comic.title,
                    "provider_item_id": metadata.provider_item_id,
                    "thumbnail_url": metadata.thumbnail_url,
                })
            except ValueError as e:
                results["failed"].append({
                    "comic_id": comic.id,
                    "title": comic.title,
                    "error": str(e),
                })

        results["summary"] = {
            "selected": len(results["selected"]),
            "skipped": len(results["skipped"]),
            "no_image": len(results["no_image"]),
            "failed": len(results["failed"]),
            "total": len(comics),
        }
        return results

    def _build_query(self, comic) -> str:
        parts = [comic.title]
        if comic.volume:
            parts.append(str(comic.volume))
        volume_title = getattr(comic, "volume_title", "")
        if volume_title:
            parts.append(volume_title)
        for creator in (comic.writer, comic.artist):
            if creator and creator.lower() not in " ".join(parts).lower():
                parts.append(creator)
        return " ".join(parts)

    def _candidate_from_comic_vine_item(self, item: Dict) -> Optional[ImageCandidate]:
        image = item.get("image") or {}
        thumbnail_url = (
            image.get("small_url")
            or image.get("thumb_url")
            or image.get("screen_url")
            or image.get("medium_url")
        )
        if not thumbnail_url:
            return None

        title = item.get("name") or "Untitled"
        volume = item.get("volume") or {}
        volume_name = volume.get("name") if isinstance(volume, dict) else ""
        issue_number = item.get("issue_number")
        if volume_name and volume_name not in title:
            title = f"{volume_name} #{issue_number}" if issue_number else volume_name

        return ImageCandidate(
            provider="comic_vine",
            provider_item_id=str(item.get("id") or ""),
            title=title,
            creators="",
            source_image_url=thumbnail_url,
            thumbnail_url=thumbnail_url,
            provider_item_url=item.get("site_detail_url") or "",
            attribution_label="Comic Vine",
            cache_permission="provider-hosted",
        )

    def _candidate_from_payload(self, data: Dict) -> ImageCandidate:
        required = ["provider", "source_image_url", "thumbnail_url"]
        missing = [field for field in required if not data.get(field)]
        if missing:
            raise ValueError(f"Candidate is missing required fields: {', '.join(missing)}.")

        return ImageCandidate(
            provider=str(data.get("provider", "")),
            provider_item_id=str(data.get("provider_item_id", "")),
            title=str(data.get("title", "")),
            creators=str(data.get("creators", "")),
            source_image_url=str(data.get("source_image_url", "")),
            thumbnail_url=str(data.get("thumbnail_url", "")),
            provider_item_url=str(data.get("provider_item_url", "")),
            attribution_label=str(data.get("attribution_label", "")),
            cache_permission=str(data.get("cache_permission", "provider-hosted")),
        )

    def _cache_image(self, image_url: str, comic_id: int) -> str:
        os.makedirs(self.cache_dir, exist_ok=True)
        request = Request(image_url, headers={"User-Agent": "ComicsApp/1.0"})
        try:
            response = self.opener(request, timeout=self.timeout)
            content = response.read()
        except Exception as e:
            raise ValueError(f"Could not cache image: {e}") from e

        if not content:
            raise ValueError("Could not cache image: empty response.")

        filename = f"comic_{comic_id}_{int(time.time())}.jpg"
        filesystem_path = os.path.join(self.cache_dir, filename)
        with open(filesystem_path, "wb") as f:
            f.write(content)

        return f"/{filesystem_path}"
