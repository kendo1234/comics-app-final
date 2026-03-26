# Comics App - End-to-End Tests

Automated UI testing suite for the Comics App using Playwright, organized with Page Object Model (POM) pattern and shared fixtures.

## 📁 Project Structure

```
e2e/
├── pages/                  # Page Object Models
│   ├── IndexPage.js       # Main page showing all comics
│   ├── AddComicPage.js    # Add new comic form
│   └── EditComicPage.js   # Edit existing comic form
├── fixtures/              # Shared test fixtures
│   └── test.js            # Base fixtures with page objects
├── tests/                 # Test suites
│   ├── home.spec.js       # Tests for main page
│   ├── add-comic.spec.js  # Tests for adding comics
│   └── edit-comic.spec.js # Tests for editing comics
├── playwright.config.js   # Playwright configuration
├── package.json          # Project dependencies
├── run-tests.sh          # Convenient test runner script
└── README.md             # This file
```

## 🚀 Quick Start

### Prerequisites
- Node.js 16+ installed
- Comics Flask app running on `http://localhost:5000`
- Python dependencies installed for the main app

### Installation

1. **Install dependencies:**
   ```bash
   cd e2e
   npm install
   ```

2. **Verify Playwright setup:**
   ```bash
   npx playwright install
   ```

## ▶️ Running Tests

### Standard Test Run
The tests will automatically start the Flask app before running:

```bash
npm test
```

Or use the convenience script:
```bash
./run-tests.sh
```

### UI Mode (Interactive)
Run tests with a visual interface to watch execution:

```bash
npm run test:ui
# or
./run-tests.sh ui
```

### Headed Mode (Browser Visible)
Run tests with browser windows visible:

```bash
npm run test:headed
# or
./run-tests.sh headed
```

### Debug Mode
Run tests step-by-step for debugging:

```bash
npm run test:debug
# or
./run-tests.sh debug
```

### Generate Tests (Codegen)
Record new tests by interacting with the browser:

```bash
npm run codegen
# or
./run-tests.sh codegen
```

### View Test Report
Open the HTML report of the last test run:

```bash
npm run report
# or
./run-tests.sh report
```

## 📄 Test Organization

### Page Object Models (POM)

Page Objects encapsulate the UI elements and interactions for each page:

- **IndexPage.js**: Home page with comic listings
  - `goto()` - Navigate to home
  - `getComicCount()` - Get number of comics
  - `searchForComic(term)` - Search by title
  - `editComicByTitle(title)` - Edit a specific comic
  - `deleteComicByTitle(title)` - Delete a specific comic

- **AddComicPage.js**: Add new comic form
  - `goto()` - Navigate to add page
  - `fillComicForm(data)` - Fill all fields
  - `submitForm()` - Submit the form
  - `hasSuccessMessage()` - Check for success
  - `hasErrorMessage()` - Check for errors

- **EditComicPage.js**: Edit existing comic
  - `goto(comicId)` - Navigate to edit page
  - `updateComicField(field, value)` - Update a specific field
  - `submitForm()` - Submit changes
  - `deleteComic()` - Delete via modal

### Fixtures

Fixtures in `fixtures/test.js` provide page objects to tests automatically:

```javascript
import { test, expect } from '../fixtures/test.js';

test('example', async ({ page, indexPage, addComicPage }) => {
  // indexPage and addComicPage are automatically instantiated
  await indexPage.goto();
  await indexPage.clickAddComicButton();
  // ...
});
```

### Test Suites

- **home.spec.js**: Homepage functionality
  - Page loads and displays title
  - Comics table renders with data
  - Add comic button is visible
  - Comic titles display correctly

- **add-comic.spec.js**: Adding new comics
  - Navigate to add page
  - Fill and submit form
  - Handle validation errors
  - Cancel operation

- **edit-comic.spec.js**: Editing existing comics
  - Load existing comic data
  - Update fields
  - Submit changes
  - Delete via modal

## 🔧 Configuration

### Base URL
Tests run against `http://localhost:5000` by default. Change in `playwright.config.js`:

```javascript
use: {
  baseURL: 'http://localhost:5000',
}
```

### Browsers
Tests run on Chromium, Firefox, and WebKit by default. Configure in `playwright.config.js`:

```javascript
projects: [
  { name: 'chromium', ...},
  { name: 'firefox', ...},
  { name: 'webkit', ...},
]
```

### Auto-start Flask App
The config automatically starts the Flask app before tests if not already running:

```javascript
webServer: {
  command: 'cd .. && python3 app.py',
  url: 'http://localhost:5000',
  reuseExistingServer: !process.env.CI,
}
```

## 📝 Writing New Tests

### Add a new test file:

```javascript
// tests/my-feature.spec.js
import { test, expect } from '../fixtures/test.js';

test.describe('My Feature', () => {
  test('should do something', async ({ page, indexPage }) => {
    await indexPage.goto();
    // Use page objects and assertions
    await expect(indexPage.pageTitle).toBeVisible();
  });
});
```

### Add a new page object:

```javascript
// pages/MyPage.js
export class MyPage {
  constructor(page) {
    this.page = page;
    this.myElement = page.locator('[data-testid="my-element"]');
  }

  async myAction() {
    await this.myElement.click();
  }
}
```

### Add fixture:

```javascript
// Append to fixtures/test.js
export const test = base.extend({
  myPage: async ({ page }, use) => {
    const myPage = new MyPage(page);
    await use(myPage);
  },
});
```

## 🔌 Playwright MCP Integration

The Playwright MCP server is configured in `.vscode/settings.json` for VS Code integration:

```json
{
  "modelContextProtocol": {
    "servers": {
      "playwright": {
        "command": "npx",
        "args": ["@modelcontextprotocol/server-playwright"]
      }
    }
  }
}
```

This enables Copilot to interact with Playwright for test generation and automation.

## 📊 Test Reports

After each test run, an HTML report is generated in `playwright-report/`. View with:

```bash
npm run report
```

Reports include:
- Test results and duration
- Screenshots on failure
- Video recordings (if enabled)
- Browser logs

## 🐛 Troubleshooting

### Tests fail to connect to Flask app
- Ensure Flask is running: `python3 app.py` in the main project directory
- Verify port 5000 is available
- Check `baseURL` in `playwright.config.js`

### Browser downloads fail
- Run: `npx playwright install`
- Check internet connection
- Verify disk space for ~1GB of browser binaries

### Import errors with page objects
- Ensure `.js` file extensions in imports (required for ES modules)
- Check file paths are correct relative to import location

## 📚 Resources

- [Playwright Documentation](https://playwright.dev)
- [Page Object Model Pattern](https://playwright.dev/docs/pom)
- [Playwright Test Fixtures](https://playwright.dev/docs/test-fixtures)
- [Best Practices](https://playwright.dev/docs/best-practices)
