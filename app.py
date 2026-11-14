from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from comic_service import ComicService, Comic
from comic_image_service import ComicImageService
from collection_insights import build_series, dashboard_stats, find_series, related_series, value_stats
from comic_price_service import ComicPriceService, parse_amount
import os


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


def sort_comics(comics, sort_by, sort_order):
    reverse = sort_order == 'desc'
    if sort_by == 'title':
        comics.sort(key=lambda x: x.title.lower(), reverse=reverse)
    elif sort_by == 'writer':
        comics.sort(key=lambda x: x.writer.lower(), reverse=reverse)
    elif sort_by == 'artist':
        comics.sort(key=lambda x: x.artist.lower(), reverse=reverse)
    elif sort_by == 'volume':
        comics.sort(key=lambda x: int(x.volume) if x.volume.isdigit() else 0, reverse=reverse)
    return comics


def render_comic_collection(comics, sort_by, sort_order, page, search_query=None, view_mode='grid'):
    per_page = 50
    sort_comics(comics, sort_by, sort_order)

    total_comics = len(comics)
    total_pages = (total_comics + per_page - 1) // per_page
    if total_pages and page > total_pages:
        page = total_pages
    if page < 1:
        page = 1

    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_comics = comics[start_idx:end_idx]
    image_metadata = comic_image_service.get_metadata_map([comic.id for comic in paginated_comics])

    return render_template(
        'index.html',
        comics=paginated_comics,
        image_metadata=image_metadata,
        search_query=search_query,
        sort_by=sort_by,
        sort_order=sort_order,
        view_mode=view_mode,
        page=page,
        total_pages=total_pages,
        total_comics=total_comics,
        has_prev=page > 1,
        has_next=page < total_pages,
        prev_page=page - 1 if page > 1 else None,
        next_page=page + 1 if page < total_pages else None,
        per_page=per_page
    )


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
    """Main page showing all comics"""
    sort_by = request.args.get('sort', 'title')  # Default sort by title
    sort_order = request.args.get('order', 'asc')  # Default ascending order
    page = int(request.args.get('page', 1))  # Default to page 1
    view_mode = request.args.get('view', 'grid')
    
    comics = comic_service.get_all_comics()
    return render_comic_collection(comics, sort_by, sort_order, page, view_mode=view_mode)

@app.route('/add', methods=['GET', 'POST'])
def add_comic():
    """Add a new comic"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        volume = request.form.get('volume', '').strip()
        writer = request.form.get('writer', '').strip()
        artist = request.form.get('artist', '').strip()
        volume_title = request.form.get('volume_title', '').strip()
        
        if not all([title, volume, writer, artist]):
            flash('All fields are required!', 'error')
            return render_template('add_comic.html')
        
        try:
            comic = comic_service.add_comic(title, volume, writer, artist, volume_title)
            flash(f'Comic "{title}" added successfully!', 'success')
            return redirect(url_for('index'))
        except ValueError as e:
            flash(str(e), 'error')
            return render_template('add_comic.html')
    
    return render_template('add_comic.html')

@app.route('/add-multiple', methods=['GET', 'POST'])
def add_multiple_comics():
    """Add multiple comics at once"""
    if request.method == 'POST':
        # Get the number of comics to process
        comic_count = 0
        comics_data = []
        
        # Process form data - look for comic entries
        i = 0
        while True:
            title = request.form.get(f'title_{i}', '').strip()
            volume = request.form.get(f'volume_{i}', '').strip()
            writer = request.form.get(f'writer_{i}', '').strip()
            artist = request.form.get(f'artist_{i}', '').strip()
            
            # If no title for this index, we've reached the end
            if not title:
                break
                
            # Only add if all fields are filled
            if all([title, volume, writer, artist]):
                comics_data.append({
                    'title': title,
                    'volume': volume,
                    'writer': writer,
                    'artist': artist
                })
            i += 1
        
        if not comics_data:
            flash('Please fill in at least one complete comic entry!', 'error')
            return render_template('add_multiple_comics.html')
        
        try:
            # Add all comics
            added_comics = comic_service.add_multiple_comics(comics_data)
            
            if added_comics:
                flash(f'Successfully added {len(added_comics)} comics!', 'success')
                return redirect(url_for('index'))
            else:
                flash('No comics were added. Please check your entries.', 'error')
        except ValueError as e:
            flash(str(e), 'error')
            return render_template('add_multiple_comics.html')
    
    return render_template('add_multiple_comics.html')

@app.route('/add-json', methods=['GET', 'POST'])
def add_json_comics():
    """Add comics from a pasted JSON payload"""
    if request.method == 'POST':
        payload = request.form.get('json_payload', '').strip()

        if not payload:
            flash('JSON payload is required!', 'error')
            return render_template('add_json_comics.html')

        try:
            added_comics = comic_service.add_comics_from_json_payload(payload)

            if added_comics:
                flash(f'Successfully added {len(added_comics)} comics from JSON!', 'success')
                return redirect(url_for('index'))
            else:
                flash('No comics were added. Please check your JSON entries.', 'error')
        except ValueError as e:
            flash(str(e), 'error')
            return render_template('add_json_comics.html')

    return render_template('add_json_comics.html')

@app.route('/edit/<int:comic_id>', methods=['GET', 'POST'])
def edit_comic(comic_id):
    """Edit an existing comic"""
    comic = comic_service.get_comic_by_id(comic_id)
    if not comic:
        flash('Comic not found!', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        volume = request.form.get('volume', '').strip()
        writer = request.form.get('writer', '').strip()
        artist = request.form.get('artist', '').strip()
        volume_title = request.form.get('volume_title', '').strip()
        price_text = request.form.get('price', '').strip()
        original_price = request.form.get('original_price', '').strip()
        
        if not all([title, volume, writer, artist]):
            flash('All fields are required!', 'error')
            return render_edit_comic(comic)

        if price_text and price_text != original_price and parse_amount(price_text) is None:
            flash('Value must be a number of 0 or more.', 'error')
            return render_edit_comic(comic)
        
        try:
            updated_comic = comic_service.update_comic(comic_id, title, volume, writer, artist, volume_title)
            if updated_comic and price_text != original_price:
                if price_text:
                    comic_price_service.set_manual(comic_id, price_text)
                else:
                    comic_price_service.remove(comic_id)
            if updated_comic:
                flash(f'Comic "{title}" updated successfully!', 'success')
            else:
                flash('Error updating comic!', 'error')
        except ValueError as e:
            flash(str(e), 'error')
            return render_edit_comic(comic)
        
        return redirect(url_for('index'))
    
    return render_edit_comic(comic)


def render_edit_comic(comic):
    price = comic_price_service.get(comic.id)
    return render_template('edit_comic.html', comic=comic, price=price)

@app.route('/delete/<int:comic_id>')
def delete_comic(comic_id):
    """Delete a comic"""
    comic = comic_service.get_comic_by_id(comic_id)
    if comic:
        if comic_service.delete_comic(comic_id):
            comic_price_service.remove(comic_id)
            flash(f'Comic "{comic.title}" deleted successfully!', 'success')
        else:
            flash('Error deleting comic!', 'error')
    else:
        flash('Comic not found!', 'error')
    
    return redirect(url_for('index'))

@app.route('/search')
def search():
    """Search comics"""
    query = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'title')  # Default sort by title
    sort_order = request.args.get('order', 'asc')  # Default ascending order
    page = int(request.args.get('page', 1))  # Default to page 1
    view_mode = request.args.get('view', 'grid')
    
    if query:
        comics = comic_service.search_comics(query)
        return render_comic_collection(comics, sort_by, sort_order, page, search_query=query, view_mode=view_mode)
    else:
        return redirect(url_for('index'))

# API endpoints for potential future use
@app.route('/api/comics')
def api_get_comics():
    """API endpoint to get all comics"""
    comics = comic_service.get_all_comics()
    return jsonify([{
        'id': comic.id,
        'title': comic.title,
        'volume': comic.volume,
        'volume_title': comic.volume_title,
        'writer': comic.writer,
        'artist': comic.artist
    } for comic in comics])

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


@app.route('/api/search-suggestions')
def api_search_suggestions():
    """API endpoint to get search suggestions"""
    query = request.args.get('q', '').strip()
    
    if len(query) < 3:
        return jsonify([])
    
    results = comic_service.search_comics(query)
    
    # Return unique suggestions from title, writer, and artist
    suggestions = set()
    for comic in results:
        suggestions.add(comic.title)
        suggestions.add(comic.writer)
        suggestions.add(comic.artist)
    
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
    
    app.run(debug=True, host='0.0.0.0', port=int(os.environ.get('PORT', '5001')))
