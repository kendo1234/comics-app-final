"""Derived views of the comic collection: series shelves and dashboard stats."""
import re
from collections import Counter
from typing import Dict, List, Optional


def series_key(title: str) -> str:
    """Normalise a title so 'Batman' and 'Batman ' land on the same shelf."""
    return " ".join(str(title).split()).lower()


def series_slug(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", series_key(title)).strip("-")
    return slug or "untitled"


def split_creators(value: str) -> List[str]:
    return [name.strip() for name in str(value).split(",") if name.strip()]


def _volume_sort_key(comic):
    volume = str(comic.volume).strip()
    if volume.isdigit():
        return (0, int(volume), "")
    return (1, 0, volume.lower())


def _thumbnail(image_map: Dict, comic_id) -> str:
    image = image_map.get(comic_id) or {}
    return image.get("thumbnail_url") or ""


def _with_gaps(volumes: List[Dict], missing: List[int]) -> List[Dict]:
    """Volumes in order with a placeholder slot for each missing number."""
    slots, pending = [], list(missing)
    for entry in volumes:
        volume = str(entry["comic"].volume).strip()
        if volume.isdigit():
            while pending and pending[0] < int(volume):
                slots.append({"missing": pending.pop(0)})
        slots.append(entry)
    slots.extend({"missing": n} for n in pending)
    return slots


def build_series(comics: List, image_map: Optional[Dict] = None) -> List[Dict]:
    """Group comics into series shelves, volumes in reading order."""
    image_map = image_map or {}
    groups: Dict[str, List] = {}
    for comic in comics:
        groups.setdefault(series_key(comic.title), []).append(comic)

    series_list = []
    for key, items in groups.items():
        items = sorted(items, key=_volume_sort_key)
        title = Counter(" ".join(c.title.split()) for c in items).most_common(1)[0][0]
        numbers = sorted({int(c.volume) for c in items if str(c.volume).strip().isdigit()})
        missing = []
        if numbers:
            present = set(numbers)
            missing = [n for n in range(1, numbers[-1] + 1) if n not in present]

        writers = Counter(name for c in items for name in split_creators(c.writer))
        artists = Counter(name for c in items for name in split_creators(c.artist))
        volumes = [
            {"comic": c, "thumbnail_url": _thumbnail(image_map, c.id)}
            for c in items
        ]
        covers = [v["thumbnail_url"] for v in volumes if v["thumbnail_url"]]
        shelf = _with_gaps(volumes, missing)

        series_list.append({
            "key": key,
            "slug": series_slug(title),
            "title": title,
            "volumes": volumes,
            "shelf": shelf,
            "count": len(items),
            "writers": [name for name, _ in writers.most_common()],
            "artists": [name for name, _ in artists.most_common()],
            "covers": covers[:3],
            "cover_count": len(covers),
            "missing": missing,
            "latest_id": max((c.id or 0) for c in items),
        })

    series_list.sort(key=lambda s: s["title"].lower())
    return series_list


def find_series(series_list: List[Dict], slug: str) -> Optional[Dict]:
    return next((s for s in series_list if s["slug"] == slug), None)


def related_series(series: Dict, series_list: List[Dict], limit: int = 8) -> List[Dict]:
    """Other shelves that share a writer or artist, strongest overlap first."""
    creators = set(series["writers"]) | set(series["artists"])
    scored = []
    for other in series_list:
        if other["key"] == series["key"]:
            continue
        shared = creators & (set(other["writers"]) | set(other["artists"]))
        if shared:
            scored.append((len(shared), other["count"], other, sorted(shared)))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]["title"].lower()))
    return [{"series": other, "shared": shared} for _, _, other, shared in scored[:limit]]


def _ranked(counter: Counter, limit: int) -> List[Dict]:
    rows = counter.most_common(limit)
    top = rows[0][1] if rows else 0
    return [
        {"label": label, "value": value, "pct": round(value / top * 100) if top else 0}
        for label, value in rows
    ]


SIZE_BUCKETS = [("1", 1, 1), ("2–4", 2, 4), ("5–9", 5, 9), ("10–19", 10, 19), ("20+", 20, None)]


def dashboard_stats(comics: List, series_list: List[Dict], image_map: Dict) -> Dict:
    total = len(comics)
    with_cover = sum(1 for c in comics if _thumbnail(image_map, c.id))
    writers = Counter(name for c in comics for name in split_creators(c.writer))
    artists = Counter(name for c in comics for name in split_creators(c.artist))

    buckets = []
    for label, low, high in SIZE_BUCKETS:
        value = sum(1 for s in series_list if s["count"] >= low and (high is None or s["count"] <= high))
        buckets.append({"label": label, "value": value})
    bucket_top = max((b["value"] for b in buckets), default=0)
    for bucket in buckets:
        bucket["pct"] = round(bucket["value"] / bucket_top * 100) if bucket_top else 0

    series_counts = Counter({s["title"]: s["count"] for s in series_list})
    gaps = sorted(
        (s for s in series_list if s["missing"]),
        key=lambda s: (-len(s["missing"]), s["title"].lower()),
    )
    by_id = {c.id: c for c in comics}
    recent_ids = sorted((c.id for c in comics if c.id is not None), reverse=True)[:10]
    slug_for = {s["key"]: s["slug"] for s in series_list}

    return {
        "total_volumes": total,
        "total_series": len(series_list),
        "total_writers": len(writers),
        "total_artists": len(artists),
        "with_cover": with_cover,
        "cover_pct": round(with_cover / total * 100) if total else 0,
        "top_series": [
            dict(row, slug=series_slug(row["label"])) for row in _ranked(series_counts, 10)
        ],
        "top_writers": _ranked(writers, 8),
        "top_artists": _ranked(artists, 8),
        "size_buckets": buckets,
        "gaps": gaps,
        "recent": [
            {
                "comic": by_id[i],
                "thumbnail_url": _thumbnail(image_map, i),
                "slug": slug_for.get(series_key(by_id[i].title), ""),
            }
            for i in recent_ids
        ],
    }


def value_stats(comics: List, series_list: List[Dict], price_map: Dict) -> Dict:
    """Collection value from per-volume prices (manual or eBay estimates)."""
    priced = [(c, price_map[c.id]) for c in comics if c.id in price_map]
    total = round(sum(p["amount"] for _, p in priced), 2)
    count = len(priced)
    by_source = Counter(p["source"] for _, p in priced)

    series_rows = []
    for series in series_list:
        amounts = [price_map[v["comic"].id]["amount"] for v in series["volumes"] if v["comic"].id in price_map]
        if amounts:
            series_rows.append({
                "label": series["title"],
                "slug": series["slug"],
                "value": round(sum(amounts), 2),
                "priced": len(amounts),
                "count": series["count"],
            })
    series_rows.sort(key=lambda r: -r["value"])
    top = series_rows[:10]
    top_value = top[0]["value"] if top else 0
    for row in top:
        row["pct"] = round(row["value"] / top_value * 100) if top_value else 0

    slug_for = {s["key"]: s["slug"] for s in series_list}
    priciest = sorted(priced, key=lambda cp: -cp[1]["amount"])[:8]
    ebay_times = [p.get("updated_at") or 0 for _, p in priced if p["source"] == "ebay"]
    return {
        "last_updated": max(ebay_times) if ebay_times else None,
        "total": total if count else None,
        "average": round(total / count, 2) if count else None,
        "priced": count,
        "unpriced": len(comics) - count,
        "priced_pct": round(count / len(comics) * 100) if comics else 0,
        "manual": by_source.get("manual", 0),
        "ebay": by_source.get("ebay", 0),
        "top_series": top,
        "priciest": [
            {"comic": c, "price": p, "slug": slug_for.get(series_key(c.title), "")}
            for c, p in priciest
        ],
    }
