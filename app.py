from flask import Flask, Response, render_template, request, jsonify, redirect, url_for, flash
from comic_service import ComicService, Comic
from comic_image_service import ComicImageService
from collection_backup import CollectionBackup
from collection_insights import build_series, dashboard_stats, find_series, related_series, series_slug, value_stats
from comic_price_service import ComicPriceService
import os

import httpx2


def load_local_env(filename='.env'):
    """Load simple KEY=VALUE pairs from a local .env file without overriding env vars."""
    if not os.path.exists(filename):
        return

    try:
        with open(filename, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or '=' not in line:
                    continue
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except Exception as e:
        print(f"Error loading .env file: {e}")


load_local_env()

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# Initialize the comic service
comic_service = ComicService(
    csv_file=os.environ.get('COMICS_CSV_FILE', 'Comics.csv'),
    json_file=os.environ.get('COMICS_JSON_FILE', 'comics_data.json')
)

comic_image_service = ComicImageService(
    metadata_file=os.environ.get('COMIC_IMAGES_JSON_FILE', 'comic_images.json'),
    cache_dir=os.environ.get('COMIC_IMAGE_CACHE_DIR', 'static/comic_thumbnails'),
    comic_vine_api_key=os.environ.get('COMICVINE_API_KEY', ''),
    provider_enabled=os.environ.get('COMIC_IMAGE_PROVIDER_ENABLED', 'true').lower() != 'false',
    timeout=int(os.environ.get('COMIC_IMAGE_TIMEOUT', '8'))
)

comic_price_service = ComicPriceService(
    metadata_file=os.environ.get('COMIC_PRICES_JSON_FILE', 'comic_prices.json'),
    ebay_app_id=os.environ.get('EBAY_APP_ID', ''),
    ebay_cert_id=os.environ.get('EBAY_CERT_ID', ''),
    marketplace=os.environ.get('EBAY_MARKETPLACE_ID', 'EBAY_GB'),
    currency=os.environ.get('COMIC_PRICE_CURRENCY', 'GBP'),
)

collection_backup = CollectionBackup(os.environ.get('COMIC_BACKUP_DIR', 'backups'))


def data_files():
    return {
        'comics.json': comic_service.json_file,
        'comics.csv': comic_service.csv_file,
        'images.json': comic_image_service.metadata_file,
        'prices.json': comic_price_service.metadata_file,
    }


CURRENCY_SYMBOLS = {'GBP': '£', 'USD': '$', 'EUR': '€'}


@app.template_filter('datetime')
def datetime_filter(timestamp):
    from datetime import datetime
    if not timestamp:
        return 'never'
    return datetime.fromtimestamp(timestamp).strftime('%d %b %Y, %H:%M')


@app.template_filter('money')
def money_filter(value, whole=False):
    """Format an amount in the app currency; whole=True rounds to whole units for compact tiles."""
    symbol = CURRENCY_SYMBOLS.get(comic_price_service.currency, comic_price_service.currency + ' ')
    if value is None:
        return '–'
    return f"{symbol}{value:,.0f}" if whole else f"{symbol}{value:,.2f}"


@app.template_filter('volume_label')
def volume_label_filter(comic):
    """'Vol. 2: Abomination'; named volumes such as 'Failsafe' need no prefix. Matches volumeLabel in library.js."""
    volume = str(comic.volume).strip()
    label = f'Vol. {volume}' if volume[:1].isdigit() else volume
    return f'{label}: {comic.volume_title}' if comic.volume_title else label


def comic_card(comic, image=None, price=None):
    """Everything the library page needs to show one comic."""
    image = image or {}
    price = price or {}
    return {
        'id': comic.id,
        'title': comic.title.strip(),
        'volume': comic.volume.strip(),
        'volume_title': (comic.volume_title or '').strip(),
        'writer': comic.writer.strip(),
        'artist': comic.artist.strip(),
        'series_slug': series_slug(comic.title),
        'thumbnail_url': image.get('thumbnail_url') or '',
        'provider_item_url': image.get('provider_item_url') or '',
        'attribution_label': image.get('attribution_label') or '',
        'amount': price.get('amount'),
        'price_source': price.get('source') or '',
        'sample_size': price.get('sample_size') or 0,
    }


def card_for(comic):
    image = comic_image_service.get_metadata(comic.id)
    price = comic_price_service.get(comic.id)
    return comic_card(
        comic,
        comic_image_service.to_public_dict(image) if image else None,
        comic_price_service.to_public_dict(price) if price else None,
    )


def render_library(search_query=''):
    """The whole collection in one page; static/library.js searches, filters and sorts it"""
    comics = comic_service.get_all_comics()
    ids = [comic.id for comic in comics]
    image_map = comic_image_service.get_metadata_map(ids)
    price_map = comic_price_service.get_map(ids)
    return render_template(
        'index.html',
        cards=[comic_card(c, image_map.get(c.id), price_map.get(c.id)) for c in comics],
        search_query=search_query,
        currency=comic_price_service.currency,
        ebay_configured=comic_price_service.ebay_configured,
    )


def remove_comic(comic_id):
    """Delete a comic with its cover and value, so a later comic can't inherit them"""
    if not comic_service.delete_comic(comic_id):
        return False
    comic_price_service.remove(comic_id)
    comic_image_service.remove_image(comic_id)
    return True


def comic_not_found_response():
    return jsonify({'error': 'Comic not found'}), 404


def collection_overview():
    comics = comic_service.get_all_comics()
    image_map = comic_image_service.get_metadata_map([comic.id for comic in comics])
    return comics, image_map, build_series(comics, image_map)


@app.route('/')
def home():
    """Dashboard: collection stats, series shelf and quick links"""
    comics, image_map, series_list = collection_overview()
    stats = dashboard_stats(comics, series_list, image_map)
    price_map = comic_price_service.get_map([comic.id for comic in comics])
    value = value_stats(comics, series_list, price_map)
    return render_template(
        'home.html',
        stats=stats,
        value=value,
        series_list=series_list,
        ebay_configured=comic_price_service.ebay_configured,
    )


@app.route('/series/<slug>')
def series_detail(slug):
    """One series shelf with its volumes in order"""
    _, _, series_list = collection_overview()
    series = find_series(series_list, slug)
    if not series:
        flash('Series not found!', 'error')
        return redirect(url_for('home'))
    position = series_list.index(series)
    price_map = comic_price_service.get_map([v['comic'].id for v in series['volumes']])
    priced = [price_map[v['comic'].id]['amount'] for v in series['volumes'] if v['comic'].id in price_map]
    return render_template(
        'series.html',
        price_map=price_map,
        series_value=round(sum(priced), 2) if priced else None,
        priced_count=len(priced),
        series=series,
        related=related_series(series, series_list),
        prev_series=series_list[position - 1] if position > 0 else None,
        next_series=series_list[position + 1] if position + 1 < len(series_list) else None,
    )


@app.route('/comics')
def index():
    """Library page showing all comics"""
    return render_library()


ADD_FIELDS = ('title', 'volume', 'volume_title', 'writer', 'artist')


def render_add(mode, rows=None):
    """The add page; each tab posts to its own route"""
    comics = comic_service.get_all_comics()
    known = {name: sorted({getattr(comic, name) for comic in comics}) for name in ('title', 'writer', 'artist')}
    return render_template('add.html', mode=mode, rows=rows or [{}], known=known)


def is_complete(row):
    return all(row[name] for name in ADD_FIELDS if name != 'volume_title')


def added_response(message):
    flash(message, 'success')
    return redirect(url_for('index', sort='added'))


@app.route('/add', methods=['GET', 'POST'])
def add_comic():
    """Add a new comic"""
    if request.method == 'POST':
        row = {name: request.form.get(name, '').strip() for name in ADD_FIELDS}
        if not is_complete(row):
            flash('Title, volume, writer and artist are all needed.', 'error')
            return render_add('one')
        try:
            comic_service.add_comic(**row)
            return added_response(f'Added {row["title"]}, volume {row["volume"]}.')
        except ValueError as e:
            flash(str(e), 'error')
    return render_add('one')


@app.route('/add-multiple', methods=['GET', 'POST'])
def add_multiple_comics():
    """Add several comics at once from numbered rows of fields"""
    if request.method == 'GET':
        return render_add('several')

    numbers = sorted(int(key[6:]) for key in request.form if key.startswith('title_') and key[6:].isdigit())
    rows = [{name: request.form.get(f'{name}_{n}', '').strip() for name in ADD_FIELDS} for n in numbers]
    rows = [row for row in rows if any(row.values())]
    if not rows:
        flash('Fill in at least one comic.', 'error')
        return render_add('several')
    unfinished = [str(i) for i, row in enumerate(rows, start=1) if not is_complete(row)]
    if unfinished:
        flash(f'Title, volume, writer and artist are all needed. Check comic {", ".join(unfinished)}.', 'error')
        return render_add('several', rows)
    try:
        added = comic_service.add_multiple_comics(rows)
    except ValueError as e:
        flash(str(e), 'error')
        return render_add('several', rows)
    return added_response(f'Added {len(added)} comic{"" if len(added) == 1 else "s"}.')


@app.route('/add-json', methods=['GET', 'POST'])
def add_json_comics():
    """Add comics from a pasted JSON payload"""
    if request.method == 'POST':
        payload = request.form.get('json_payload', '').strip()
        try:
            if not payload:
                raise ValueError('Paste some JSON to import.')
            added = comic_service.add_comics_from_json_payload(payload)
            return added_response(f'Added {len(added)} comic{"" if len(added) == 1 else "s"} from JSON.')
        except ValueError as e:
            flash(str(e), 'error')
    return render_add('json')


@app.route('/edit/<int:comic_id>')
def edit_comic(comic_id):
    """Editing happens in the library's side panel; this keeps old links working"""
    if not comic_service.get_comic_by_id(comic_id):
        flash('Comic not found!', 'error')
        return redirect(url_for('index'))
    return redirect(url_for('index', comic=comic_id, edit=1))

@app.route('/delete/<int:comic_id>')
def delete_comic(comic_id):
    """Delete a comic"""
    comic = comic_service.get_comic_by_id(comic_id)
    if comic:
        if remove_comic(comic_id):
            flash(f'Comic "{comic.title}" deleted successfully!', 'success')
        else:
            flash('Error deleting comic!', 'error')
    else:
        flash('Comic not found!', 'error')
    
    return redirect(url_for('index'))

@app.route('/search')
def search():
    """Library page opened with a search already applied"""
    query = request.args.get('q', '').strip()
    if not query:
        return redirect(url_for('index'))
    return render_library(search_query=query)

# API endpoints for potential future use
@app.route('/api/comics')
def api_get_comics():
    """All comics with cover and value details; ?q= searches them"""
    query = request.args.get('q', '').strip()
    comics = comic_service.search_comics(query) if query else comic_service.get_all_comics()
    return jsonify([card_for(comic) for comic in comics])


@app.route('/api/comics', methods=['POST'])
def api_add_comics():
    """Add a list of comics; if any is incomplete or a duplicate, none are added"""
    payload = request.get_json(silent=True)
    items = payload.get('comics') if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items or not all(isinstance(item, dict) for item in items):
        return jsonify({'error': 'Send a "comics" list with at least one comic.'}), 400
    rows = [{name: str(item.get(name) or '').strip() for name in ADD_FIELDS} for item in items]
    unfinished = [str(i) for i, row in enumerate(rows, start=1) if not is_complete(row)]
    if unfinished:
        return jsonify({'error': f'Title, volume, writer and artist are all needed. Check comic {", ".join(unfinished)}.'}), 400
    try:
        added = comic_service.add_multiple_comics(rows)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    return jsonify([card_for(comic) for comic in added]), 201


@app.route('/api/summary')
def api_summary():
    """Collection totals, plus each series with its count, value and missing volumes"""
    comics, image_map, series_list = collection_overview()
    stats = dashboard_stats(comics, series_list, image_map)
    price_map = comic_price_service.get_map([comic.id for comic in comics])
    value = value_stats(comics, series_list, price_map)
    series_rows = []
    for series in series_list:
        amounts = [price_map[v['comic'].id]['amount'] for v in series['volumes'] if v['comic'].id in price_map]
        series_rows.append({
            'title': series['title'],
            'volumes': series['count'],
            'missing_volumes': series['missing'],
            'writers': series['writers'],
            'artists': series['artists'],
            'value': round(sum(amounts), 2) if amounts else None,
            'volumes_with_value': len(amounts),
        })
    return jsonify({
        'volumes': stats['total_volumes'],
        'series_count': stats['total_series'],
        'without_cover': stats['total_volumes'] - stats['with_cover'],
        'without_value': value['unpriced'],
        'total_value': value['total'],
        'average_value': value['average'],
        'currency': comic_price_service.currency,
        'top_writers': [{'name': r['label'], 'volumes': r['value']} for r in stats['top_writers']],
        'top_artists': [{'name': r['label'], 'volumes': r['value']} for r in stats['top_artists']],
        'series': series_rows,
    })


@app.route('/api/backups')
def api_list_backups():
    """Saved copies of the collection, newest first"""
    return jsonify(collection_backup.list())


@app.route('/api/backups', methods=['POST'])
def api_create_backup():
    """Save a copy of the collection as it is now"""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({'error': 'Send JSON.'}), 400
    return jsonify({'name': collection_backup.create(data_files(), str(payload.get('reason') or ''))}), 201


@app.route('/api/backups/restore', methods=['POST'])
def api_restore_backup():
    """Put the whole collection back to a saved copy, saving the current one first"""
    payload = request.get_json(silent=True)
    name = str(payload.get('name') or '') if isinstance(payload, dict) else ''
    if name not in [backup['name'] for backup in collection_backup.list()]:
        return jsonify({'error': 'No backup with that name.'}), 404
    undo = collection_backup.create(data_files(), f'restoring {name}')
    try:
        collection_backup.restore(name, data_files())
    except ValueError as e:  # creating the undo copy can push out the oldest backup
        return jsonify({'error': str(e)}), 409
    comic_service.load_data()
    comic_image_service.load_metadata()
    comic_price_service.load()
    return jsonify({'restored': name, 'undo': undo, 'volumes': len(comic_service.get_all_comics())})


@app.route('/api/comics/<int:comic_id>')
def api_get_comic(comic_id):
    """API endpoint to get a specific comic"""
    comic = comic_service.get_comic_by_id(comic_id)
    if comic:
        return jsonify({
            'id': comic.id,
            'title': comic.title,
            'volume': comic.volume,
            'volume_title': comic.volume_title,
            'writer': comic.writer,
            'artist': comic.artist
        })
    return jsonify({'error': 'Comic not found'}), 404


@app.route('/api/comics/<int:comic_id>', methods=['PUT'])
def api_update_comic(comic_id):
    """API endpoint to edit a comic's details"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()
    payload = request.get_json(silent=True) or {}
    fields = {name: str(payload.get(name) or '').strip()
              for name in ('title', 'volume', 'writer', 'artist', 'volume_title')}
    if not all(fields[name] for name in ('title', 'volume', 'writer', 'artist')):
        return jsonify({'error': 'Title, volume, writer and artist are all needed.'}), 400
    try:
        comic = comic_service.update_comic(comic_id, **fields)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    return jsonify(card_for(comic))


@app.route('/api/comics/<int:comic_id>', methods=['DELETE'])
def api_delete_comic(comic_id):
    """API endpoint to delete a comic"""
    if not remove_comic(comic_id):
        return comic_not_found_response()
    return jsonify({'comic_id': comic_id, 'removed': True})


@app.route('/api/comics/<int:comic_id>/image')
def api_get_comic_image(comic_id):
    """API endpoint to get image metadata for a comic"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()

    metadata = comic_image_service.get_metadata(comic_id)
    if not metadata:
        return jsonify({
            'comic_id': comic_id,
            'image_status': 'none',
            'thumbnail_url': '',
            'cached_thumbnail_url': '',
            'provider_thumbnail_url': ''
        })
    return jsonify(comic_image_service.to_public_dict(metadata))


@app.route('/api/comics/<int:comic_id>/image/candidates', methods=['POST'])
def api_get_comic_image_candidates(comic_id):
    """API endpoint to lookup and select the first image candidate for a comic"""
    comic = comic_service.get_comic_by_id(comic_id)
    if not comic:
        return comic_not_found_response()

    try:
        metadata = comic_image_service.lookup_and_select_first(comic)
        if not metadata:
            return jsonify({
                'comic_id': comic_id,
                'image_status': 'no-image',
                'thumbnail_url': '',
                'cached_thumbnail_url': '',
                'provider_thumbnail_url': ''
            })
        return jsonify(comic_image_service.to_public_dict(metadata))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/comics/<int:comic_id>/image/select', methods=['POST'])
def api_select_comic_image(comic_id):
    """API endpoint to select an image candidate for a comic"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()

    try:
        payload = request.get_json(silent=True) or {}
        metadata = comic_image_service.select_candidate(comic_id, payload)
        return jsonify(comic_image_service.to_public_dict(metadata))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/comics/<int:comic_id>/image/manual', methods=['POST'])
def api_replace_comic_image_manual(comic_id):
    """API endpoint to replace a comic image with a manual URL"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()

    try:
        payload = request.get_json(silent=True) or {}
        metadata = comic_image_service.replace_with_manual_url(comic_id, payload.get('image_url', ''))
        return jsonify(comic_image_service.to_public_dict(metadata))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400


@app.route('/api/comics/<int:comic_id>/image', methods=['DELETE'])
def api_remove_comic_image(comic_id):
    """API endpoint to remove selected image metadata from a comic"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()

    return jsonify(comic_image_service.remove_image(comic_id))


@app.route('/api/comics/images/bulk-search', methods=['POST'])
def api_bulk_search_comic_images():
    """API endpoint to run manual bulk image lookup across existing comics"""
    payload = request.get_json(silent=True) or {}
    skip_existing = payload.get('skip_existing', True)
    comics = comic_service.get_all_comics()
    results = comic_image_service.bulk_lookup_and_select(comics, skip_existing=skip_existing)
    return jsonify(results)

@app.route('/api/comics/<int:comic_id>/price', methods=['GET'])
def api_get_comic_price(comic_id):
    """Current value estimate for a comic"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()
    price = comic_price_service.get(comic_id)
    return jsonify(comic_price_service.to_public_dict(price) if price else {'comic_id': comic_id, 'amount': None})


@app.route('/api/comics/<int:comic_id>/price', methods=['PUT', 'POST'])
def api_set_comic_price(comic_id):
    """Set a manual value for a comic; it is never overwritten by eBay lookups"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()
    payload = request.get_json(silent=True) or {}
    try:
        price = comic_price_service.set_manual(comic_id, payload.get('amount'))
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    return jsonify(comic_price_service.to_public_dict(price))


@app.route('/api/comics/<int:comic_id>/price', methods=['DELETE'])
def api_remove_comic_price(comic_id):
    """Clear a comic's value (manual or eBay)"""
    if not comic_service.get_comic_by_id(comic_id):
        return comic_not_found_response()
    return jsonify({'comic_id': comic_id, 'removed': comic_price_service.remove(comic_id)})


@app.route('/api/comics/<int:comic_id>/price/lookup', methods=['POST'])
def api_lookup_comic_price(comic_id):
    """Estimate a comic's value from current eBay listings"""
    comic = comic_service.get_comic_by_id(comic_id)
    if not comic:
        return comic_not_found_response()
    try:
        price = comic_price_service.lookup(comic)
    except ValueError as e:
        return jsonify({'error': str(e)}), 502
    if not price:
        return jsonify({'comic_id': comic_id, 'amount': None, 'status': 'not-found'})
    return jsonify(comic_price_service.to_public_dict(price))


@app.route('/api/comics/prices/bulk-lookup', methods=['POST'])
def api_bulk_lookup_prices():
    """Price one batch of comics from eBay; call again with next_after_id to continue"""
    if not comic_price_service.ebay_configured:
        return jsonify({'error': 'eBay API credentials are not configured. Add EBAY_APP_ID and EBAY_CERT_ID to .env.'}), 400
    payload = request.get_json(silent=True) or {}
    results = comic_price_service.bulk_lookup(
        comic_service.get_all_comics(),
        after_id=int(payload.get('after_id', 0) or 0),
        limit=min(int(payload.get('limit', 15) or 15), 50),
        refresh=bool(payload.get('refresh', False)),
    )
    return jsonify(results)


# Imported late so that settings in .env are already loaded
import comics_mcp
from comics_chat import Chat, ChatBusy, StaleDecision

# In here the collection's tools call this app directly instead of over the network
comics_mcp.client = httpx2.Client(transport=httpx2.WSGITransport(app=app), base_url='http://localhost')
chat = Chat()


def chat_stream(start):
    try:
        return Response(start(), mimetype='application/x-ndjson', headers={'Cache-Control': 'no-store'})
    except ChatBusy:
        return jsonify({'error': 'Still working on the last reply. Try again in a moment.'}), 409
    except StaleDecision:
        return jsonify({'error': 'That change is no longer waiting for approval.'}), 409


@app.route('/api/chat')
def api_chat():
    """The conversation so far"""
    return jsonify(chat.state())


@app.route('/api/chat', methods=['DELETE'])
def api_new_chat():
    """Forget the conversation and start again"""
    try:
        chat.reset()
    except ChatBusy:
        return jsonify({'error': 'Still working on the last reply. Try again in a moment.'}), 409
    return jsonify(chat.state())


@app.route('/api/chat/messages', methods=['POST'])
def api_chat_message():
    """Send a message; the reply streams back as one JSON event per line"""
    payload = request.get_json(silent=True)
    text = payload.get('text') if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip() or len(text) > 8000:
        return jsonify({'error': 'Write a message of up to 8,000 characters.'}), 400
    return chat_stream(lambda: chat.send(text.strip()))


@app.route('/api/chat/decisions', methods=['POST'])
def api_chat_decisions():
    """Approve or decline every waiting change, by id; the reply then carries on streaming"""
    payload = request.get_json(silent=True)
    decisions = payload.get('decisions') if isinstance(payload, dict) else None
    if not isinstance(decisions, dict) or not all(isinstance(v, bool) for v in decisions.values()):
        return jsonify({'error': 'Send a decision for each change.'}), 400
    return chat_stream(lambda: chat.decide(decisions))


@app.route('/api/chat/events')
def api_chat_events():
    """Pick up the reply being written, for a page opened part-way through it"""
    return chat_stream(chat.follow)


@app.route('/api/chat/stop', methods=['POST'])
def api_chat_stop():
    chat.stop()
    return jsonify({'success': True})


@app.route('/api/search-suggestions')
def api_search_suggestions():
    """API endpoint to get search suggestions"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 3:
        return jsonify([])
    
    results = comic_service.search_comics(query)
    
    # Return unique suggestions from title, writer, artist, and matching volume names
    suggestions = set()
    for comic in results:
        suggestions.add(comic.title)
        suggestions.add(comic.writer)
        suggestions.add(comic.artist)
        for name in (comic.volume, comic.volume_title):
            if name and query.lower() in name.lower():
                suggestions.add(name.strip())
    
    # Return sorted suggestions (limit to 10)
    return jsonify(sorted(list(suggestions))[:10])


def as_candidate_dict(candidate):
    return {
        'provider': candidate.provider,
        'provider_item_id': candidate.provider_item_id,
        'title': candidate.title,
        'creators': candidate.creators,
        'source_image_url': candidate.source_image_url,
        'thumbnail_url': candidate.thumbnail_url,
        'provider_item_url': candidate.provider_item_url,
        'attribution_label': candidate.attribution_label,
        'cache_permission': candidate.cache_permission,
    }

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    # Only this computer can connect; set HOST=0.0.0.0 to open it to your network
    host = os.environ.get('HOST', '127.0.0.1')
    if host == '127.0.0.1':
        # Refuse other names for this computer, which a website could use to get at the app through the browser
        app.config['TRUSTED_HOSTS'] = ['localhost', '127.0.0.1']
    app.run(debug=True, host=host, port=int(os.environ.get('PORT', '5001')))
