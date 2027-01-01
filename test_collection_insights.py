import app as app_module
from comic_service import Comic
from collection_insights import (
    build_series,
    dashboard_stats,
    find_series,
    related_series,
    series_slug,
)
from test_image_api import configure_test_app


def comic(id, title, volume, writer="W", artist="A"):
    return Comic(title=title, volume=volume, writer=writer, artist=artist, id=id)


def test_titles_with_stray_whitespace_share_a_shelf():
    series = build_series([comic(1, "Batman", "1"), comic(2, "Batman ", "2")])

    assert len(series) == 1
    assert series[0]["title"] == "Batman"
    assert series[0]["count"] == 2
    assert series[0]["slug"] == "batman"


def test_volumes_are_ordered_numerically_with_gap_placeholders():
    series = build_series([
        comic(1, "Saga", "10"),
        comic(2, "Saga", "2"),
        comic(3, "Saga", "1"),
        comic(4, "Saga", "4"),
    ])[0]

    assert [v["comic"].volume for v in series["volumes"]] == ["1", "2", "4", "10"]
    assert series["missing"] == [3, 5, 6, 7, 8, 9]
    shelf = [v.get("missing") or v["comic"].volume for v in series["shelf"]]
    assert shelf == ["1", "2", 3, "4", 5, 6, 7, 8, 9, "10"]


def test_covers_come_from_image_metadata():
    image_map = {2: {"thumbnail_url": "https://img/2.jpg"}}
    series = build_series([comic(1, "Saga", "1"), comic(2, "Saga", "2")], image_map)[0]

    assert series["covers"] == ["https://img/2.jpg"]
    assert series["cover_count"] == 1


def test_related_series_share_a_split_creator():
    series_list = build_series([
        comic(1, "Dawn of X", "1", writer="Jonathan Hickman, Gerry Duggan", artist="Leinil Yu"),
        comic(2, "Reign of X", "1", writer="Jonathan Hickman, Tini Howard", artist="Pepe Larraz"),
        comic(3, "Saga", "1", writer="Brian K. Vaughan", artist="Fiona Staples"),
    ])
    dawn = find_series(series_list, series_slug("Dawn of X"))

    related = related_series(dawn, series_list)

    assert [r["series"]["title"] for r in related] == ["Reign of X"]
    assert related[0]["shared"] == ["Jonathan Hickman"]


def test_dashboard_stats_counts_and_coverage():
    comics = [comic(1, "Saga", "1"), comic(2, "Saga", "3"), comic(3, "Monster", "1", writer="Naoki Urasawa")]
    image_map = {1: {"thumbnail_url": "x"}}
    series_list = build_series(comics, image_map)

    stats = dashboard_stats(comics, series_list, image_map)

    assert stats["total_volumes"] == 3
    assert stats["total_series"] == 2
    assert stats["cover_pct"] == 33
    assert stats["top_series"][0]["label"] == "Saga"
    assert stats["top_series"][0]["slug"] == "saga"
    assert [s["title"] for s in stats["gaps"]] == ["Saga"]
    assert [r["comic"].id for r in stats["recent"]] == [3, 2, 1]


def test_home_page_shows_dashboard_shelf_and_links(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.get("/")

    assert response.status_code == 200
    for text in (b"Shelf", b"Collection insights", b"/series/saga", b"/add", b"/comics"):
        assert text in response.data


def test_series_page_and_unknown_series(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    response = client.get("/series/saga")
    assert response.status_code == 200
    assert b"Vol. 1" in response.data

    missing = client.get("/series/not-a-series")
    assert missing.status_code == 302


def test_add_pages_save_comics_and_keep_input_on_errors(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    titles = lambda: [(c.title, c.volume, c.volume_title) for c in app_module.comic_service.get_all_comics()]
    creators = {"writer": "W", "artist": "A"}

    for path in ("/add", "/add-multiple", "/add-json"):
        assert b"Add comics" in client.get(path).data

    client.post("/add", data={"title": "Bone", "volume": "1", "volume_title": "Out from Boneville", **creators})
    assert ("Bone", "1", "Out from Boneville") in titles()

    # Gaps in the numbering are fine, and an unfinished row stops the save without losing anything
    rows = {"title_0": "Bone", "volume_0": "2", "writer_0": "W", "artist_0": "A",
            "title_2": "Bone", "volume_2": "", "writer_2": "W", "artist_2": "A"}
    html = client.post("/add-multiple", data=rows).get_data(as_text=True)
    assert "Check comic 2" in html and 'name="volume_0" value="2"' in html
    assert ("Bone", "2", "") not in titles()
    client.post("/add-multiple", data={**rows, "volume_2": "3", "volume_title_2": "Eyes of the Storm"})
    assert {("Bone", "2", ""), ("Bone", "3", "Eyes of the Storm")} <= set(titles())

    html = client.post("/add-json", data={"json_payload": "nope"}).get_data(as_text=True)
    assert ">nope</textarea>" in html
