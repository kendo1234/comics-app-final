from comic_image_service import ComicImageMetadata
from comic_price_service import ComicPriceService
from comic_service import Comic, ComicService
import app as app_module


class StubImageService:
    def __init__(self):
        self.metadata = {}

    def get_metadata_map(self, comic_ids):
        return {}

    def get_metadata(self, comic_id):
        return self.metadata.get(comic_id)

    def to_public_dict(self, metadata):
        return {
            "comic_id": metadata.comic_id,
            "image_status": metadata.status,
            "thumbnail_url": metadata.thumbnail_url,
            "cached_thumbnail_url": metadata.cached_image_path,
            "provider_thumbnail_url": metadata.thumbnail_url,
            "provider": metadata.provider,
            "attribution_label": metadata.attribution_label,
            "updated_at": metadata.updated_at,
        }

    def lookup_candidates(self, comic):
        return [
            type(
                "Candidate",
                (),
                {
                    "provider": "comic_vine",
                    "provider_item_id": "123",
                    "title": comic.title,
                    "creators": "",
                    "source_image_url": "https://example.com/candidate.jpg",
                    "thumbnail_url": "https://example.com/candidate.jpg",
                    "provider_item_url": "https://comicvine.gamespot.com/item/123/",
                    "attribution_label": "Comic Vine",
                    "cache_permission": "provider-hosted",
                },
            )()
        ]

    def select_candidate(self, comic_id, payload):
        metadata = ComicImageMetadata(
            comic_id=comic_id,
            provider=payload["provider"],
            provider_item_id=payload["provider_item_id"],
            source_image_url=payload["source_image_url"],
            thumbnail_url=payload["thumbnail_url"],
            provider_item_url=payload["provider_item_url"],
            attribution_label=payload["attribution_label"],
            status="selected",
            cache_permission=payload["cache_permission"],
            updated_at=1,
        )
        self.metadata[comic_id] = metadata
        return metadata

    def lookup_and_select_first(self, comic):
        candidate = self.lookup_candidates(comic)[0]
        return self.select_candidate(
            comic.id,
            {
                "provider": candidate.provider,
                "provider_item_id": candidate.provider_item_id,
                "source_image_url": candidate.source_image_url,
                "thumbnail_url": candidate.thumbnail_url,
                "provider_item_url": candidate.provider_item_url,
                "attribution_label": candidate.attribution_label,
                "cache_permission": candidate.cache_permission,
            },
        )

    def replace_with_manual_url(self, comic_id, image_url):
        metadata = ComicImageMetadata(
            comic_id=comic_id,
            provider="manual",
            provider_item_id="",
            source_image_url=image_url,
            thumbnail_url=image_url,
            cached_image_path="/static/comic_thumbnails/manual.jpg",
            status="selected",
            cache_permission="cache-allowed",
            updated_at=1,
        )
        self.metadata[comic_id] = metadata
        return metadata

    def remove_image(self, comic_id):
        self.metadata.pop(comic_id, None)
        return {"comic_id": comic_id, "image_status": "none", "thumbnail_url": ""}

    def bulk_lookup_and_select(self, comics, skip_existing=True):
        return {
            "selected": [{"comic_id": comics[0].id, "title": comics[0].title}],
            "skipped": [],
            "no_image": [],
            "failed": [],
            "summary": {
                "selected": 1,
                "skipped": 0,
                "no_image": 0,
                "failed": 0,
                "total": len(comics),
            },
        }


def configure_test_app(monkeypatch, tmp_path):
    comic_service = ComicService(str(tmp_path / "comics.csv"), str(tmp_path / "comics.json"))
    comic_service.add_comic("Saga", "1", "Brian K. Vaughan", "Fiona Staples")
    image_service = StubImageService()

    monkeypatch.setattr(app_module, "comic_service", comic_service)
    monkeypatch.setattr(app_module, "comic_image_service", image_service)
    monkeypatch.setattr(app_module, "comic_price_service", ComicPriceService(str(tmp_path / "prices.json")))
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client(), image_service


def test_grid_page_renders_image_actions(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.get("/comics")

    assert response.status_code == 200
    assert b"comic-grid" in response.data
    assert b"Find Image" in response.data
    assert b"Bulk Find Missing Images" in response.data
    assert b"Manual URL" in response.data


def test_image_lookup_endpoint_selects_first_candidate(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.post("/api/comics/1/image/candidates")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["image_status"] == "selected"
    assert payload["provider"] == "comic_vine"
    assert payload["thumbnail_url"] == "https://example.com/candidate.jpg"


def test_image_selection_endpoint(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.post(
        "/api/comics/1/image/select",
        json={
            "provider": "comic_vine",
            "provider_item_id": "123",
            "source_image_url": "https://example.com/candidate.jpg",
            "thumbnail_url": "https://example.com/candidate.jpg",
            "provider_item_url": "https://comicvine.gamespot.com/item/123/",
            "attribution_label": "Comic Vine",
            "cache_permission": "provider-hosted",
        },
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["thumbnail_url"] == "https://example.com/candidate.jpg"
    assert payload["attribution_label"] == "Comic Vine"


def test_manual_and_remove_image_endpoints(monkeypatch, tmp_path):
    client, image_service = configure_test_app(monkeypatch, tmp_path)

    response = client.post("/api/comics/1/image/manual", json={"image_url": "https://example.com/manual.jpg"})

    assert response.status_code == 200
    assert response.get_json()["cached_thumbnail_url"] == "/static/comic_thumbnails/manual.jpg"
    assert image_service.get_metadata(1) is not None

    response = client.delete("/api/comics/1/image")

    assert response.status_code == 200
    assert response.get_json()["image_status"] == "none"
    assert image_service.get_metadata(1) is None


def test_image_endpoint_missing_comic(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.get("/api/comics/999/image")

    assert response.status_code == 404


def test_bulk_image_search_endpoint(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.post("/api/comics/images/bulk-search", json={"skip_existing": True})

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["summary"]["selected"] == 1
    assert payload["summary"]["total"] == 1
