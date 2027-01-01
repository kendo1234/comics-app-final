# Comic Collection Manager

A Python web application for managing your comic book collection with Excel integration.

## Features

- **Add, Edit, Delete Comics**: Full CRUD operations for your comic collection
- **Bulk Add Comics**: Add multiple comics at once through an intuitive interface
- **CSV Integration**: Import from and export to CSV files
- **Search Functionality**: Search comics by title, writer, or artist
- **Image Tile Grid**: Browse comics as thumbnail tiles with Comic Vine image lookup
- **Web Interface**: Clean, responsive web UI built with Flask
- **Local Storage**: Data persistence using JSON and CSV files
- **RESTful API**: JSON API endpoints for potential integrations

## Project Structure

```
ComicsApp/
├── app.py                 # Flask web application
├── comic_service.py       # Core service layer with business logic
├── comic_image_service.py # Comic image lookup and metadata service
├── test_comic_service.py  # Unit tests for the service layer
├── Comics.csv            # Original CSV file with existing comics
├── comics_data.json      # JSON storage for new/modified comics
├── comic_images.json      # JSON storage for selected image metadata
├── templates/            # HTML templates
│   ├── base.html         # Base template with common layout
│   ├── index.html        # Main page showing all comics
│   ├── add_comic.html    # Add new comic form
│   └── edit_comic.html   # Edit existing comic form
└── README.md            # This file
```

## Installation

1. **Clone or download the project files**

2. **Install required Python packages:**

   ```bash
   pip3 install -r requirements.txt
   ```

3. **Verify your Comics.csv file is in the project directory**

4. **Configure Comic Vine image lookup:**

   ```bash
   export COMICVINE_API_KEY="your-comic-vine-api-key"
   ```

5. **(Optional) Configure eBay price estimates** - see [Collection Value (eBay)](#collection-value-ebay) below.

Keys can also go in a `.env` file in the project folder (one `KEY=value` per line); the app loads it on startup and git ignores it.

## Usage

### Running the Web Application

1. **Start the Flask server:**

   ```bash
   python3 app.py
   ```

2. **Open your web browser and navigate to:**

   ```
   http://localhost:5001
   ```

3. **Use the web interface to:**
   - View all comics in your collection
   - Search for specific comics
   - Find, select, replace, or remove comic thumbnail images
   - Add new comics to your collection
   - Add multiple comics at once using the bulk add feature
   - Edit existing comic information
   - Delete comics from your collection
   - Export your collection to CSV

### Web Interface Features

- **Home Page**: Displays all comics in a searchable image grid with a list-view toggle
- **Search**: Real-time search by title, writer, or artist
- **Image Lookup**: Fetch and select the first available cover thumbnail from Comic Vine
- **Bulk Image Lookup**: Manually run Comic Vine lookup for comics that do not already have images
- **Manual Image URL**: Replace a comic thumbnail with a manually supplied image URL
- **Add Comic**: Form to add new comics with validation
- **Add Multiple Comics**: Bulk add interface with dynamic form fields
- **Edit Comic**: Modify existing comic information
- **Delete Comic**: Remove comics with confirmation
- **Export**: Download your collection as a CSV file

### Ask Claude (in-app chat)

**Ask**, at the top of every page, opens a chat that can search the collection, find patterns in it, look things up on the web, and add, edit or delete comics. Every change is shown first and only happens if you approve it. A copy of the collection is saved in `backups/` before each one.

To connect it, sign in to the [Claude API](https://platform.claude.com) and restart the app:

```
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

The key can also go in `.env`. Use is billed to that account, and the panel shows a running estimate for each chat. Your messages, and the comic details needed to answer them, are sent to Anthropic. Chats are kept only until you start a new one or restart the app.

It uses Claude Opus 5.6, which requires 30-day data retention; if its safety checks stop a reply, another Claude model may answer instead. Set `COMICS_CHAT_MODEL` to use a different model.

### Using your own assistant (MCP)

`comics_mcp.py` is an [MCP](https://modelcontextprotocol.io) server that lets an assistant such as Claude search the collection, add, edit and delete comics, and find covers. The app must be running, because every change goes through it.

- **Claude Code**: `.mcp.json` sets it up. Start a new session in this folder and approve the `comics` server when asked.
- **Other MCP apps**: run `.venv/bin/python` with the full path to `comics_mcp.py`. Set `COMICS_APP_URL` if the app isn't at `http://127.0.0.1:5001`.

Your assistant's own permission settings decide whether it asks before each change, so keep approval on for everything except searching. Each change first saves a copy of the collection in `backups/` (the latest 50 are kept), and the assistant can restore one.

The app only accepts connections from this computer. Start it with `HOST=0.0.0.0` to open it to your network; it has no login, so anyone there could change the collection.

### Collection Value (eBay)

The home page shows an estimated value for the collection and the average per volume. Values come from two places:

- **eBay estimates**: the median asking price of matching eBay UK listings (lots, sets, graded and signed copies are filtered out). These are asking prices, not sold prices, so treat them as a rough guide.
- **Manual values**: type a value on any volume's Edit page. Manual values are never overwritten by eBay lookups; clear the box to remove one.

**Setting up eBay lookups:**

1. Sign in at [developer.ebay.com](https://developer.ebay.com) and open **Application Keys**.
2. Create a **Production** keyset (Sandbox keys only see test listings). If eBay asks about marketplace account deletion notifications, choose the exemption for apps that don't store eBay user data.
3. Add the keyset's App ID and Cert ID to `.env`:

   ```
   EBAY_APP_ID=your-app-id
   EBAY_CERT_ID=your-cert-id
   ```

4. Restart the app and open the *Collection value* section on the home page. Prices never update on their own; run a search when you want one:
   - **Recalculate entire collection** searches eBay again for every volume without a manual value (a few minutes for ~300 volumes; you can cancel part-way).
   - **Price missing only** searches just the volumes that have no value yet.

   The section shows when estimates were last calculated.

Optional settings: `EBAY_MARKETPLACE_ID` (default `EBAY_GB`) and `COMIC_PRICE_CURRENCY` (default `GBP`). Keep the Cert ID secret; if it is ever exposed, reset it in the eBay developer portal and update `.env`.

### Bulk Add Feature

The bulk add functionality allows you to add multiple comics efficiently:

1. **Dynamic Form Fields**: Start with one comic entry and add more as needed
2. **Keyboard Shortcuts**: Use Ctrl/Cmd + Enter to quickly add another comic form
3. **Smart Validation**: Only complete entries (all fields filled) are processed
4. **Responsive Design**: Works well on both desktop and mobile devices
5. **Auto-focus**: Automatically focuses on the first field of new entries

**Usage Tips:**

- Fill in complete information for each comic before adding more fields
- Use the "Add Another Comic" button or keyboard shortcut to add more entries
- Incomplete entries (missing any field) will be skipped during submission
- You can remove the last comic entry if you added too many fields

### JSON Import Example

You can also paste JSON into the `Add JSON` screen in the web UI.

Example JSON array:

```json
[
  {
    "title": "Saga",
    "volume": "1",
    "writer": "Brian K. Vaughan",
    "artist": "Fiona Staples"
  },
  {
    "title": "Saga",
    "volume": "2",
    "writer": "Brian K. Vaughan",
    "artist": "Fiona Staples"
  }
]
```

Object wrapper format is also accepted:

```json
{
  "comics": [
    {
      "title": "Hellboy",
      "volume": "1",
      "writer": "Mike Mignola",
      "artist": "Mike Mignola"
    }
  ]
}
```

Each comic entry must include `title`, `volume`, `writer`, and `artist`.

### API Endpoints

The application also provides REST API endpoints:

- `GET /api/comics` - Get all comics as JSON
- `GET /api/comics/<id>` - Get a specific comic by ID
- `GET /api/comics/<id>/image` - Get image metadata for a comic
- `POST /api/comics/<id>/image/candidates` - Fetch and select the first available Comic Vine image
- `POST /api/comics/<id>/image/select` - Select an explicit image candidate payload
- `POST /api/comics/<id>/image/manual` - Replace the image with a manual URL
- `DELETE /api/comics/<id>/image` - Remove selected image metadata
- `POST /api/comics/images/bulk-search` - Manually run image lookup for existing comics missing images
- `GET /api/comics/<id>/price` - Get a comic's value
- `PUT /api/comics/<id>/price` - Set a manual value (`{"amount": 12.99}`)
- `DELETE /api/comics/<id>/price` - Remove a comic's value
- `POST /api/comics/<id>/price/lookup` - Estimate a comic's value from eBay
- `POST /api/comics/prices/bulk-lookup` - Price a batch of comics from eBay (`{"after_id": 0, "limit": 15, "refresh": false}`)

## Data Storage

The application uses a hybrid storage approach:

1. **CSV File (Comics.csv)**: Your original comic data is preserved
2. **JSON File (comics_data.json)**: New additions and modifications are stored here
3. **Image Metadata File (comic_images.json)**: Selected thumbnail metadata is stored separately from comic records
4. **Price File (comic_prices.json)**: Manual values and eBay estimates, keyed by comic id
5. **Thumbnail Cache (static/comic_thumbnails/)**: Manually supplied image URLs are cached locally
5. **Export Function**: Combines comic sources into a single CSV file

Comic Vine images are stored as provider-hosted thumbnail URLs with Comic Vine attribution rather than downloaded by default. Manual image URLs are cached locally.

Single-comic and bulk image lookup choose the first available Comic Vine candidate automatically. Bulk image lookup is a manual web action. It does not run during application startup. By default, it skips comics that already have selected image metadata.

## Testing

### Running Unit Tests

Execute the test suite to verify functionality:

```bash
python3 -m pytest test_comic_service.py test_comic_image_service.py test_image_api.py -v
```

### Test Coverage

The test suite covers:

- Comic creation and data validation
- Service initialization with various data sources
- CRUD operations (Create, Read, Update, Delete)
- Search functionality
- Comic image lookup, selection, manual replacement, and removal
- Data persistence (JSON and CSV)
- Error handling for edge cases

### Sample Test Output

```
test_comic_service.py::TestComicService::test_comic_creation PASSED
test_comic_service.py::TestComicService::test_service_initialization_empty PASSED
test_comic_service.py::TestComicService::test_add_comic PASSED
test_comic_service.py::TestComicService::test_get_all_comics PASSED
test_comic_service.py::TestComicService::test_search_comics PASSED
...
```

## Development

### Service Layer (comic_service.py)

The `ComicService` class provides:

- Data loading from CSV and JSON sources
- CRUD operations for comic management
- Search functionality
- Data persistence and export capabilities

### Web Layer (app.py)

The Flask application provides:

- Web routes for all user interactions
- Form handling and validation
- Template rendering
- API endpoints for programmatic access

### Key Classes

**Comic**: Data class representing a comic book

```python
@dataclass
class Comic:
    title: str
    volume: str
    writer: str
    artist: str
    id: Optional[int] = None
```

**ComicService**: Main service class for comic management

- `add_comic()`: Add a new comic
- `get_all_comics()`: Retrieve all comics
- `update_comic()`: Modify existing comic
- `delete_comic()`: Remove a comic
- `search_comics()`: Search by title/writer/artist
- `export_to_csv()`: Export collection to CSV

## Troubleshooting

### Common Issues

1. **Module not found errors**: Ensure all required packages are installed

   ```bash
   pip3 install pandas openpyxl flask pytest
   ```

2. **Port already in use**: If port 5000 is busy, modify the port in app.py:

   ```python
   app.run(debug=True, host='0.0.0.0', port=5001)
   ```

3. **CSV file permissions**: Ensure the Comics.csv file is not open in a spreadsheet application when running the app

4. **Data not persisting**: Check that the application has write permissions in the project directory

### File Permissions

Ensure the application can read/write these files:

- `Comics.xlsx` (read access)
- `comics_data.json` (read/write access)

## Future Enhancements

Potential improvements for the application:

- User authentication and multiple collections
- Image upload for comic covers
- Advanced filtering and sorting options
- Backup and restore functionality
- Integration with comic databases (e.g., Comic Vine API)
- Mobile-responsive design improvements

## License

This project is provided as-is for educational and personal use.
