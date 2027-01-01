import asyncio
import json

import httpx2
from mcp import Client

import app as app_module
import comics_mcp
from test_image_api import configure_test_app

CREATORS = {"writer": "Brian K. Vaughan", "artist": "Fiona Staples"}


def connect(monkeypatch, tmp_path):
    """Call tools through a real MCP client, against the Flask app with temporary data."""
    configure_test_app(monkeypatch, tmp_path)
    transport = httpx2.WSGITransport(app=app_module.app)
    monkeypatch.setattr(comics_mcp, "client", httpx2.Client(transport=transport, base_url="http://test"))

    def use(tool, **arguments):
        async def run():
            async with Client(comics_mcp.mcp) as session:
                return await session.call_tool(tool, arguments)
        result = asyncio.run(run())
        if result.is_error:
            return result.content[0].text
        if result.structured_content:
            return result.structured_content["result"]
        return json.loads(result.content[0].text)

    return use


def owned():
    return sorted((c.title, c.volume) for c in app_module.comic_service.get_all_comics())


def test_tools_say_which_ones_change_things():
    async def run():
        async with Client(comics_mcp.mcp) as session:
            return {t.name: t.annotations for t in (await session.list_tools()).tools}
    hints = asyncio.run(run())
    assert {n for n, a in hints.items() if a.read_only_hint} == {"search_comics", "collection_summary", "list_backups"}
    assert {n for n, a in hints.items() if a.destructive_hint} == {
        "edit_comics", "delete_comics", "find_covers", "restore_backup"}


def test_search_and_summary(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    use("add_comics", comics=[{"title": "Saga", "volume": v, **CREATORS} for v in ("10", "3")]
        + [{"title": "Batman", "volume": "Failsafe", "writer": "Chip Zdarsky", "artist": "Jorge Jiménez"}])

    found = use("search_comics", query="saga")
    volumes = [v for group in found["comics"] for v in group["volumes"]]
    assert [v["volume"] for v in volumes] == ["1", "3", "10"]
    assert volumes[1] == {"id": volumes[1]["id"], "volume": "3", "value": None, "no_cover": True}
    assert all(group["title"] == "Saga" and group["writer"] for group in found["comics"])
    assert use("search_comics", query="jimenez")["total"] == 1
    limited = use("search_comics", limit=1)
    assert limited["total"] == 4 and len(limited["comics"]) == 1

    summary = use("collection_summary")
    saga = next(s for s in summary["series"] if s["title"] == "Saga")
    assert summary["volumes"] == 4 and saga["missing_volumes"] == [2, 4, 5, 6, 7, 8, 9]


def test_add_is_all_or_nothing(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    new = {"title": "Saga", "volume": "2", **CREATORS}
    assert "Duplicate" in use("add_comics", comics=[new, {**new, "volume": "1"}])
    assert "Duplicate" in use("add_comics", comics=[new, new])
    assert "Check comic 2" in use("add_comics", comics=[new, {**new, "volume": "3", "writer": " "}])
    assert owned() == [("Saga", "1")]


def test_edit_changes_only_what_is_sent(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    result = use("edit_comics", edits=[{"id": 1, "volume_title": "Chapter One", "value": 9.5}])
    after = result["edited"][0]["after"]
    assert (after["title"], after["volume_title"], after["value"]) == ("Saga", "Chapter One", 9.5)
    assert use("edit_comics", edits=[{"id": 1, "title": " "}])["failed"][0]["id"] == 1
    assert "No comic has id 99" in use("edit_comics", edits=[{"id": 1, "title": "X"}, {"id": 99, "title": "Y"}])
    assert owned() == [("Saga", "1")]


def test_delete_checks_the_comic_and_can_be_undone(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    use("edit_comics", edits=[{"id": 1, "value": 9.5}])
    assert "Nothing was deleted" in use("delete_comics", comics=[{"id": 1, "title": "Saga", "volume": "2"}])

    backup = use("delete_comics", comics=[{"id": 1, "title": "saga", "volume": "1"}])["backup"]
    assert owned() == [] and app_module.comic_price_service.get(1) is None
    assert use("list_backups")[0] == {**use("list_backups")[0], "name": backup, "before": "deleting 1 comic(s)"}

    undo = use("restore_backup", name=backup)["undo"]
    assert owned() == [("Saga", "1")] and app_module.comic_price_service.get(1).amount == 9.5
    use("restore_backup", name=undo)
    assert owned() == []
    assert "No backup" in use("restore_backup", name="../../etc")


def test_find_covers_keeps_existing_ones(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    assert use("find_covers", ids=[1])["found"] == [1]
    assert use("find_covers", ids=[1])["already_had_one"] == [1]


def test_explains_when_the_app_is_closed(monkeypatch, tmp_path):
    use = connect(monkeypatch, tmp_path)
    monkeypatch.setattr(comics_mcp, "client", httpx2.Client(base_url="http://127.0.0.1:9"))
    assert "isn't running" in use("search_comics")
