import json

from comic_image_service import ComicImageMetadata
from comic_price_service import ComicPriceService
from collection_backup import CollectionBackup
from comic_service import Comic, ComicService
import app as app_module


class StubImageService:
    metadata_file = "no-such-images.json"

    def __init__(self):
        self.metadata = {}

    def get_metadata_map(self, comic_ids):
        return {}

    def load_metadata(self):
        pass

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
    monkeypatch.setattr(app_module, "collection_backup", CollectionBackup(str(tmp_path / "backups")))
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


def test_library_page_carries_the_collection_and_search(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    app_module.comic_service.add_comic("</script><b>Odd", "2", "A", "B")

    html = client.get("/search?q=fiona").get_data(as_text=True)
    data = json.loads(html.split('type="application/json">')[1].split("</script>")[0])

    assert 'value="fiona"' in html
    assert [card["title"] for card in data["comics"]] == ["Saga", "</script><b>Odd"]
    assert data["comics"][0]["series_slug"] == "saga"
    assert data["comics"][0]["amount"] is None
    assert client.get("/search?q=").status_code == 302


def test_update_comic_endpoint(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    app_module.comic_service.add_comic("Saga", "2", "Brian K. Vaughan", "Fiona Staples")
    details = {"title": "Saga", "volume": "3", "writer": "BKV", "artist": "FS", "volume_title": "Three"}

    updated = client.put("/api/comics/1", json=details)

    assert updated.status_code == 200
    assert updated.get_json()["volume_title"] == "Three"
    assert app_module.comic_service.get_comic_by_id(1).volume == "3"
    assert client.put("/api/comics/1", json={**details, "volume": "2"}).status_code == 400  # duplicate
    assert client.put("/api/comics/1", json={**details, "writer": " "}).status_code == 400
    assert client.put("/api/comics/99", json=details).status_code == 404


def test_deleting_a_comic_also_removes_its_cover_and_value(monkeypatch, tmp_path):
    client, images = configure_test_app(monkeypatch, tmp_path)
    client.post("/api/comics/1/image/manual", json={"image_url": "https://example.com/manual.jpg"})
    client.put("/api/comics/1/price", json={"amount": 5})

    assert client.delete("/api/comics/1").status_code == 200

    assert app_module.comic_service.get_all_comics() == []
    assert images.get_metadata(1) is None
    assert app_module.comic_price_service.get(1) is None
    assert client.delete("/api/comics/1").status_code == 404
