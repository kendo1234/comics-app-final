import json
from urllib.parse import parse_qs, urlparse

import pytest

from comic_image_service import ComicImageService
from comic_service import Comic


class FakeResponse:
    def __init__(self, payload=None, content=None):
        self.payload = payload
        self.content = content

    def read(self):
        if self.payload is not None:
            return json.dumps(self.payload).encode("utf-8")
        return self.content or b""


def test_load_missing_metadata_starts_empty(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "missing.json"))

    assert service.get_metadata(1) is None
    assert service.get_metadata_map([1]) == {}


def comic_vine_service(tmp_path, search, issues=None):
    """Service whose Comic Vine returns fixed search results and issues per series."""
    requests = []

    def opener(request, timeout):
        assert "comicvine.gamespot.com" in request.full_url
        requests.append(request.full_url)
        url = urlparse(request.full_url)
        results = search
        if url.path.startswith("/api/issues"):
            series_id = parse_qs(url.query)["filter"][0].split(":")[1]
            results = (issues or {}).get(int(series_id), [])
        return FakeResponse(payload={"status_code": 1, "results": results})

    service = ComicImageService(
        metadata_file=str(tmp_path / "images.json"),
        comic_vine_api_key="test-key",
        opener=opener,
    )
    return service, requests


def entry(item_id, name, number=None, series=None, **extra):
    item = {"id": item_id, "name": name, "image": {"small_url": f"https://example.com/{item_id}.jpg"}, **extra}
    if number:
        item["issue_number"] = number
    if series:
        item["volume"] = {"name": series}
    return item


def test_numbered_volume_uses_collected_edition_of_the_right_series(tmp_path):
    service, _ = comic_vine_service(
        tmp_path,
        search=[entry(9, "Runaways by Brian K. Vaughan"), entry(1, "Saga"), entry(2, "Saga")],
        issues={
            9: [entry(90, "Volume 2", "2")],
            1: [entry(10, None, "2")],  # single issues
            2: [entry(20, "Volume One", "1"), entry(21, "Volume Two", "2 ")],
        },
    )

    candidates = service.lookup_candidates(Comic("Saga", "2", "Brian K. Vaughan", "Fiona Staples", 1))

    assert [c.provider_item_id for c in candidates] == ["21"]
    assert candidates[0].provider == "comic_vine"
    assert candidates[0].thumbnail_url == "https://example.com/21.jpg"
    assert candidates[0].cache_permission == "provider-hosted"


def test_numbered_volume_prefers_english_edition(tmp_path):
    service, _ = comic_vine_service(
        tmp_path,
        search=[
            entry(1, "Berserk", publisher={"name": "Hakusensha"}),
            entry(2, "Berserk", publisher={"name": "Dark Horse Comics"}),
        ],
        issues={1: [entry(10, "Vol. 1", "1")], 2: [entry(20, "Vol. 1", "1")]},
    )

    candidates = service.lookup_candidates(Comic("Berserk", "1", "Kentaro Miura", "Kentaro Miura", 1))

    assert candidates[0].provider_item_id == "20"


def test_named_volume_ignores_single_issues_and_other_series(tmp_path):
    service, _ = comic_vine_service(
        tmp_path,
        search=[
            entry(1, "Lockdown", "1", "Daredevil by Chip Zdarsky"),
            entry(2, "Failsafe: Part One", "125", "Batman"),
            entry(3, "Vol. 1: Failsafe", "1", "Batman"),
        ],
    )

    candidates = service.lookup_candidates(Comic("Batman", "Failsafe", "Chip Zdarsky", "Jorge Jimenez", 1))

    assert [c.provider_item_id for c in candidates] == ["3"]


def test_named_volume_matches_spelled_out_volume_number(tmp_path):
    service, _ = comic_vine_service(
        tmp_path,
        search=[
            entry(1, "Old English", "12", "Once & Future"),
            entry(2, "Volume Two: Old English", "2", "Once & Future"),
        ],
    )

    candidates = service.lookup_candidates(Comic("Once and Future", "Old English", "Kieron Gillen", "Dan Mora", 1))

    assert [c.provider_item_id for c in candidates] == ["2"]


def test_lookup_returns_nothing_without_a_confident_match(tmp_path):
    service, _ = comic_vine_service(tmp_path, search=[entry(9, "Runaways by Brian K. Vaughan")])

    assert service.lookup_candidates(Comic("Saga", "1", "Brian K. Vaughan", "Fiona Staples", 1)) == []


def test_lookup_rejects_series_with_extra_words(tmp_path):
    service, _ = comic_vine_service(
        tmp_path,
        search=[entry(1, "Monster × Monster"), entry(2, "Monster: The Perfect Edition")],
        issues={1: [entry(10, "Vol. 1", "1")], 2: [entry(20, "Volume 1", "1")]},
    )

    candidates = service.lookup_candidates(Comic("Monster", "1", "Naoki Urasawa", "Naoki Urasawa", 1))

    assert [c.provider_item_id for c in candidates] == ["20"]


def test_bulk_lookup_shares_requests_between_volumes_of_a_series(tmp_path):
    service, requests = comic_vine_service(
        tmp_path,
        search=[entry(2, "Saga")],
        issues={2: [entry(20 + n, f"Volume {n}", str(n)) for n in range(1, 4)]},
    )
    comics = [Comic("Saga", str(n), "Brian K. Vaughan", "Fiona Staples", n) for n in range(1, 4)]

    results = service.bulk_lookup_and_select(comics)

    assert results["summary"]["selected"] == 3
    assert [service.get_metadata(n).provider_item_id for n in range(1, 4)] == ["21", "22", "23"]
    assert len(requests) == 2


def test_lookup_requires_comic_vine_key(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "images.json"))

    with pytest.raises(ValueError, match="Comic Vine API key is not configured"):
        service.lookup_candidates(Comic("Saga", "1", "Writer", "Artist", 1))


def test_select_candidate_persists_provider_metadata(tmp_path):
    metadata_file = tmp_path / "images.json"
    service = ComicImageService(metadata_file=str(metadata_file))

    metadata = service.select_candidate(
        7,
        {
            "provider": "comic_vine",
            "provider_item_id": "123",
            "source_image_url": "https://example.com/saga.jpg",
            "thumbnail_url": "https://example.com/saga.jpg",
            "provider_item_url": "https://comicvine.gamespot.com/saga/123/",
            "attribution_label": "Comic Vine",
            "cache_permission": "provider-hosted",
        },
    )

    assert metadata.provider == "comic_vine"
    assert metadata.cached_image_path == ""

    reloaded = ComicImageService(metadata_file=str(metadata_file))
    public_metadata = reloaded.to_public_dict(reloaded.get_metadata(7))
    assert public_metadata["provider_thumbnail_url"] == "https://example.com/saga.jpg"
    assert public_metadata["attribution_label"] == "Comic Vine"


def test_lookup_and_select_first_populates_first_candidate(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "images.json"), comic_vine_api_key="test-key")
    comic = Comic("Saga", "1", "Writer", "Artist", 7)

    service.lookup_candidates = lambda requested_comic: [
        service._candidate_from_payload({
            "provider": "comic_vine",
            "provider_item_id": "first",
            "source_image_url": "https://example.com/first.jpg",
            "thumbnail_url": "https://example.com/first.jpg",
            "attribution_label": "Comic Vine",
            "cache_permission": "provider-hosted",
        }),
        service._candidate_from_payload({
            "provider": "comic_vine",
            "provider_item_id": "second",
            "source_image_url": "https://example.com/second.jpg",
            "thumbnail_url": "https://example.com/second.jpg",
            "attribution_label": "Comic Vine",
            "cache_permission": "provider-hosted",
        }),
    ]

    metadata = service.lookup_and_select_first(comic)

    assert metadata.provider_item_id == "first"
    assert service.get_metadata(7).thumbnail_url == "https://example.com/first.jpg"


def test_manual_url_caches_image_and_can_be_removed(tmp_path):
    def opener(request, timeout):
        return FakeResponse(content=b"image-bytes")

    service = ComicImageService(
        metadata_file=str(tmp_path / "images.json"),
        cache_dir=str(tmp_path / "cache"),
        opener=opener,
    )

    metadata = service.replace_with_manual_url(2, "https://example.com/manual.jpg")

    assert metadata.provider == "manual"
    assert metadata.cached_image_path
    assert service.get_metadata(2) is not None

    removed = service.remove_image(2)
    assert removed["image_status"] == "none"
    assert service.get_metadata(2) is None


def test_manual_url_requires_http_url(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "images.json"))

    with pytest.raises(ValueError, match="must start with"):
        service.replace_with_manual_url(2, "file:///tmp/image.jpg")


def test_bulk_lookup_selects_first_candidate_and_skips_existing(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "images.json"), comic_vine_api_key="test-key")
    comics = [
        Comic("Saga", "1", "Writer", "Artist", 1),
        Comic("Batman", "1", "Writer", "Artist", 2),
    ]
    service.select_candidate(
        2,
        {
            "provider": "comic_vine",
            "provider_item_id": "existing",
            "source_image_url": "https://example.com/existing.jpg",
            "thumbnail_url": "https://example.com/existing.jpg",
            "cache_permission": "provider-hosted",
        },
    )

    def lookup(comic):
        return [
            service._candidate_from_payload({
                "provider": "comic_vine",
                "provider_item_id": f"{comic.id}-candidate",
                "source_image_url": f"https://example.com/{comic.id}.jpg",
                "thumbnail_url": f"https://example.com/{comic.id}.jpg",
                "attribution_label": "Comic Vine",
                "cache_permission": "provider-hosted",
            })
        ]

    service.lookup_candidates = lookup

    results = service.bulk_lookup_and_select(comics)

    assert results["summary"] == {"selected": 1, "skipped": 1, "no_image": 0, "failed": 0, "total": 2}
    assert service.get_metadata(1).provider_item_id == "1-candidate"
    assert service.get_metadata(2).provider_item_id == "existing"


def test_bulk_lookup_records_no_image_and_continues_after_failure(tmp_path):
    service = ComicImageService(metadata_file=str(tmp_path / "images.json"), comic_vine_api_key="test-key")
    comics = [
        Comic("No Image", "1", "Writer", "Artist", 1),
        Comic("Failure", "1", "Writer", "Artist", 2),
        Comic("Success", "1", "Writer", "Artist", 3),
    ]

    def lookup(comic):
        if comic.id == 1:
            return []
        if comic.id == 2:
            raise ValueError("provider exploded")
        return [
            service._candidate_from_payload({
                "provider": "comic_vine",
                "provider_item_id": "success",
                "source_image_url": "https://example.com/success.jpg",
                "thumbnail_url": "https://example.com/success.jpg",
                "cache_permission": "provider-hosted",
            })
        ]

    service.lookup_candidates = lookup

    results = service.bulk_lookup_and_select(comics)

    assert results["summary"] == {"selected": 1, "skipped": 0, "no_image": 1, "failed": 1, "total": 3}
    assert results["no_image"][0]["comic_id"] == 1
    assert results["failed"][0]["comic_id"] == 2
    assert service.get_metadata(3).provider_item_id == "success"
