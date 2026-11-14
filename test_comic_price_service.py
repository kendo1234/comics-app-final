import io
import json
from urllib.error import HTTPError

import app as app_module
from comic_price_service import ComicPriceService, listing_matches, trim_outliers
from comic_service import Comic
from test_image_api import configure_test_app


def comic(id=1, title="The Sandman", volume="3", volume_title="Dream Country"):
    return Comic(title=title, volume=volume, writer="Neil Gaiman", artist="Kelley Jones", id=id, volume_title=volume_title)


class FakeEbay:
    """Answers the token call and returns canned listings for searches."""

    def __init__(self, listings=None, fail_token=False, flaky_token=0):
        self.listings = listings or []
        self.fail_token = fail_token
        self.flaky_token = flaky_token
        self.token_calls = 0
        self.searches = []

    def __call__(self, request, timeout=None):
        url = request.full_url
        if "oauth2/token" in url:
            self.token_calls += 1
            if self.fail_token or self.token_calls <= self.flaky_token:
                raise HTTPError(url, 401, "Unauthorized", {}, io.BytesIO(b"{}"))
            return io.BytesIO(json.dumps({"access_token": "t", "expires_in": 7200}).encode())
        self.searches.append(url)
        items = [
            {"title": title, "price": {"value": str(price), "currency": currency}, "itemWebUrl": f"https://ebay/{i}"}
            for i, (title, price, currency) in enumerate(self.listings)
        ]
        return io.BytesIO(json.dumps({"itemSummaries": items}).encode())


def service(tmp_path, fake, **kwargs):
    kwargs.setdefault("sleep", lambda seconds: None)
    return ComicPriceService(str(tmp_path / "prices.json"), ebay_app_id="app", ebay_cert_id="cert", opener=fake, **kwargs)


def test_listing_filter_keeps_single_copies_of_the_right_volume():
    c = comic()
    assert listing_matches("The Sandman Vol 3 Dream Country Neil Gaiman paperback", c)
    assert listing_matches("SANDMAN: DREAM COUNTRY - Neil Gaiman TPB", c)
    assert not listing_matches("The Sandman Vol 1-10 complete set", c)
    assert not listing_matches("Sandman graphic novels job lot", c)
    assert not listing_matches("The Sandman Vol 4 Season of Mists", c)
    assert not listing_matches("Hellboy Vol 3 The Chained Coffin", c)


def test_listing_filter_handles_bare_volume_numbers():
    c = comic(title="Berserk", volume="7", volume_title="")
    assert listing_matches("Berserk 7 Kentaro Miura Dark Horse", c)
    assert listing_matches("Berserk Volume 07 manga", c)
    assert not listing_matches("Berserk Volume 8 manga", c)
    assert not listing_matches("Berserk Deluxe Edition Volume 1-3 bundle", c)


def test_trim_outliers_drops_extreme_listings():
    assert trim_outliers([10, 11, 12, 13, 95]) == [10, 11, 12, 13]
    assert trim_outliers([5, 200]) == [5, 200]  # too few to judge


def test_lookup_stores_median_of_matching_gbp_listings(tmp_path):
    fake = FakeEbay([
        ("The Sandman Vol 3 Dream Country", 12.00, "GBP"),
        ("The Sandman Vol 3 Dream Country TPB", 14.00, "GBP"),
        ("Sandman Dream Country paperback", 16.00, "GBP"),
        ("The Sandman Vol 3 Dream Country", 30.00, "USD"),
        ("The Sandman complete set vol 1-10", 150.00, "GBP"),
    ])
    prices = service(tmp_path, fake)

    price = prices.lookup(comic())

    assert price.amount == 14.00
    assert (price.sample_size, price.low, price.high, price.source) == (3, 12.0, 16.0, "ebay")
    assert "priceCurrency%3AGBP" in fake.searches[0]
    reloaded = ComicPriceService(str(tmp_path / "prices.json"))
    assert reloaded.get(1).amount == 14.00


def test_lookup_never_overwrites_manual_values(tmp_path):
    fake = FakeEbay([("The Sandman Vol 3 Dream Country", 99.0, "GBP")])
    prices = service(tmp_path, fake)
    prices.set_manual(1, "£7.50")

    assert prices.lookup(comic()).amount == 7.50
    assert fake.searches == []


def test_lookup_without_matches_returns_none(tmp_path):
    prices = service(tmp_path, FakeEbay([("Hellboy Vol 3", 10.0, "GBP")]))
    assert prices.lookup(comic()) is None
    assert prices.get(1) is None


def test_token_is_reused_between_searches(tmp_path):
    fake = FakeEbay([("The Sandman Vol 3 Dream Country", 10.0, "GBP")])
    prices = service(tmp_path, fake)
    prices.lookup(comic(id=1))
    prices.lookup(comic(id=2))
    assert fake.token_calls == 1


def test_bad_credentials_raise_clear_error(tmp_path):
    prices = service(tmp_path, FakeEbay(fail_token=True))
    try:
        prices.lookup(comic())
    except ValueError as e:
        assert "credentials" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_bulk_lookup_pages_by_id_and_skips_priced(tmp_path):
    fake = FakeEbay([("The Sandman Vol 3 Dream Country", 10.0, "GBP")])
    prices = service(tmp_path, fake)
    comics = [comic(id=i) for i in (1, 2, 3, 4)]
    prices.set_manual(2, 5)

    first = prices.bulk_lookup(comics, after_id=0, limit=2)
    second = prices.bulk_lookup(comics, after_id=first["next_after_id"], limit=2)

    assert first["priced"] == [1, 3] and first["remaining"] == 1
    assert second["priced"] == [4] and second["remaining"] == 0
    assert prices.get(2).source == "manual"


def test_set_manual_rejects_bad_values(tmp_path):
    prices = ComicPriceService(str(tmp_path / "prices.json"))
    for bad in ("abc", "-3", None):
        try:
            prices.set_manual(1, bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")


def test_price_api_and_edit_form(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)

    assert client.put("/api/comics/1/price", json={"amount": "12.5"}).get_json()["amount"] == 12.5
    assert client.put("/api/comics/1/price", json={"amount": "x"}).status_code == 400
    assert client.put("/api/comics/99/price", json={"amount": 1}).status_code == 404

    client.post("/edit/1", data={"title": "Saga", "volume": "1", "writer": "Brian K. Vaughan",
                                 "artist": "Fiona Staples", "price": "20", "original_price": "12.50"})
    assert app_module.comic_price_service.get(1).amount == 20.0

    client.post("/edit/1", data={"title": "Saga", "volume": "1", "writer": "Brian K. Vaughan",
                                 "artist": "Fiona Staples", "price": "", "original_price": "20.00"})
    assert app_module.comic_price_service.get(1) is None


def test_home_shows_value_and_ebay_setup_hint(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    client.put("/api/comics/1/price", json={"amount": 9.99})

    html = client.get("/").get_data(as_text=True)

    assert "£9.99" in html
    assert "Average per volume" in html
    assert "EBAY_APP_ID" in html
    assert client.post("/api/comics/prices/bulk-lookup", json={}).status_code == 400


def test_token_request_retries_occasional_rejections(tmp_path):
    fake = FakeEbay([("The Sandman Vol 3 Dream Country", 10.0, "GBP")], flaky_token=2)
    prices = service(tmp_path, fake)

    assert prices.lookup(comic()).amount == 10.0
    assert fake.token_calls == 3


def test_listing_filter_drops_merch_other_editions_and_languages():
    berserk = comic(title="Berserk", volume="1", volume_title="")
    assert not listing_matches("Berserk Vol 1 Anime Manga Book Inspired Keyring/Key Guts", berserk)
    assert not listing_matches("Berserk Manga 1-30vol", berserk)
    assert not listing_matches("Berserk Deluxe Edition Vol 1 Hardcover", berserk)
    assert not listing_matches("Berserk Vol. 1 - Japanese version", berserk)
    assert listing_matches("Berserk Vol 1 Manga Kentaro Miura English Paperback", berserk)

    sandman = comic()
    assert listing_matches("The Sandman: Dream Country TPB Vol 3 DC (1991) 5th Print", sandman)
    assert not listing_matches("The Sandman Vol. 3: Dream Country [Premium Leather Bound]", sandman)

    absolute = comic(title="Absolute Batman", volume="1", volume_title="The Zoo")
    assert listing_matches("Absolute Batman Vol 1 The Zoo TPB Snyder", absolute)


def test_volume_names_in_the_volume_field_and_accents():
    bprd = comic(title="B.P.R.D.", volume="Plague of Frogs Omnibus Vol. 2", volume_title="")
    assert listing_matches("BPRD Plague of Frogs Omnibus Volume 2 Mignola Dark Horse", bprd)
    assert not listing_matches("BPRD Plague of Frogs Omnibus Volume 3 Mignola", bprd)

    event = comic(title="X of Swords", volume="Complete Event", volume_title="")
    assert listing_matches("X of Swords Complete Event TPB Marvel", event)

    icm = comic(title="Ice Cream Man", volume="3", volume_title="Hopscotch Mélange")
    assert listing_matches("Ice Cream Man Vol 3 Hopscotch Melange Image", icm)

    numbered = comic(title="Hellboy", volume="10: Hellboy in Hell", volume_title="")
    assert listing_matches("Hellboy Vol 10 Hellboy in Hell TPB Mignola", numbered)
    assert not listing_matches("Hellboy Vol 9 The Storm and the Fury", numbered)

    named = comic(title="Black Science", volume="God World", volume_title="")
    assert listing_matches("Black Science Vol 2 Welcome God World Remender", named)


def test_home_page_never_triggers_price_lookups(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(app_module.comic_price_service, "lookup", lambda comic: calls.append(comic))
    monkeypatch.setattr(app_module.comic_price_service, "bulk_lookup", lambda *a, **k: calls.append(a))

    html = client.get("/").get_data(as_text=True)
    client.get("/series/saga")
    client.get("/comics")

    assert calls == []
    assert "Recalculate entire collection" not in html  # hidden until eBay is configured


def test_recalculate_control_shown_when_ebay_configured(monkeypatch, tmp_path):
    client, _ = configure_test_app(monkeypatch, tmp_path)
    monkeypatch.setattr(app_module.comic_price_service, "ebay_app_id", "app")
    monkeypatch.setattr(app_module.comic_price_service, "ebay_cert_id", "cert")

    html = client.get("/").get_data(as_text=True)

    assert "Recalculate entire collection" in html
    assert "last calculated: never" in html
