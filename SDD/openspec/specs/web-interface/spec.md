# web-interface Specification

## Purpose
Define browser-facing behavior for navigation, collection pages, forms, user feedback, and interactive search suggestions.

## Requirements
### Requirement: Navigation
The web interface SHALL provide navigation to the comic list, single add form, bulk add form, and JSON add form.

#### Scenario: Display primary navigation
- **WHEN** a page using the base layout is rendered
- **THEN** the user SHALL be able to navigate to all comics, add comic, add multiple comics, and add JSON.

### Requirement: Collection Page
The web interface SHALL render the collection in a responsive thumbnail tile grid while preserving search, sort, pagination, and row-level management actions.

#### Scenario: Render comic tiles
- **WHEN** comics are available for the current page
- **THEN** the page SHALL show each comic as a tile with thumbnail or fallback image, title, volume, creator summary, edit action, delete action, and image lookup action.

#### Scenario: Render fallback tile image
- **WHEN** a comic has no cached thumbnail
- **THEN** the tile SHALL display a fallback image state that is visually distinct from loaded thumbnails.

#### Scenario: Render search result heading
- **WHEN** a search query is active
- **THEN** the page SHALL show the query and number of matching comics.

#### Scenario: Clear active search
- **WHEN** a search query is active
- **THEN** the page SHALL provide a way to return to the full collection.

#### Scenario: Confirm delete
- **WHEN** a user activates a delete action
- **THEN** the page SHALL ask for confirmation before navigation continues.

#### Scenario: Preserve browsing controls
- **WHEN** the collection is displayed as a grid
- **THEN** the page SHALL preserve sorting, search, and pagination controls.

#### Scenario: Access detail management view
- **WHEN** a user needs table-style detail management
- **THEN** the web interface SHALL provide a path to the existing list/detail view or equivalent detail view.

#### Scenario: Render comic rows
- **WHEN** comics are available for the current page
- **THEN** the page SHALL show each comic's title, volume, writer, artist, edit action, and delete action.

### Requirement: Form Pages
The web interface SHALL render forms for single add, bulk add, JSON add, and edit operations.

#### Scenario: Preserve invalid single add input
- **WHEN** a single add form submission fails validation
- **THEN** the page SHALL repopulate submitted values where available.

#### Scenario: Preserve invalid edit input
- **WHEN** an edit form submission fails validation
- **THEN** the page SHALL repopulate submitted values while retaining the edited comic context.

#### Scenario: Preserve invalid JSON input
- **WHEN** a JSON import submission fails validation
- **THEN** the page SHALL keep the submitted JSON payload visible.

#### Scenario: Bulk add dynamic rows
- **WHEN** a user chooses to add another bulk comic row
- **THEN** the page SHALL add another set of title, volume, writer, and artist inputs.

### Requirement: User Feedback
The web interface SHALL communicate successful and failed comic and image actions with flash messages or inline status.

#### Scenario: Successful image lookup
- **WHEN** thumbnail lookup succeeds
- **THEN** the web interface SHALL show the selected thumbnail without requiring candidate review.

#### Scenario: Failed image lookup
- **WHEN** a thumbnail lookup, selection, manual replacement, or removal fails
- **THEN** the web interface SHALL show error status while preserving normal collection browsing.

#### Scenario: No image available
- **WHEN** no thumbnail candidate is found for a comic
- **THEN** the web interface SHALL show no-image status and keep the fallback tile image.

#### Scenario: Bulk image search failed item
- **WHEN** one or more comics fail during bulk image search
- **THEN** the web interface SHALL show that failures occurred while preserving normal collection browsing.

#### Scenario: Successful mutation
- **WHEN** a comic add, update, delete, bulk import, or JSON import succeeds
- **THEN** the web interface SHALL show a success message.

#### Scenario: Failed mutation
- **WHEN** validation fails, a duplicate is detected, or a comic cannot be found
- **THEN** the web interface SHALL show an error message.

### Requirement: Browser Search Suggestions
The web interface SHALL request and display search suggestions as the user types.

#### Scenario: Show suggestions
- **WHEN** the search input has a query long enough for suggestions
- **THEN** the page SHALL request suggestions and display returned values.

#### Scenario: Select suggestion
- **WHEN** a user selects a suggestion
- **THEN** the page SHALL place the suggestion into the search field and submit or prepare the search.

#### Scenario: Hide suggestions
- **WHEN** the user clears the query, presses escape, or clicks outside the search control
- **THEN** the page SHALL hide suggestions.

### Requirement: Image Selection Interface
The web interface SHALL let users automatically fetch the first Comic Vine image, manually replace thumbnails, and remove comic thumbnails.

#### Scenario: Find first provider image
- **WHEN** image lookup finds a provider candidate for a comic
- **THEN** the web interface SHALL update the tile to show the selected thumbnail and any required provider attribution.

#### Scenario: Manual URL replacement
- **WHEN** a user enters a manual thumbnail URL
- **THEN** the web interface SHALL submit the replacement and show the resulting thumbnail or error status.

#### Scenario: Remove selected image
- **WHEN** a user removes a selected thumbnail
- **THEN** the web interface SHALL return the tile to the fallback image state.

### Requirement: Bulk Image Search Interface
The web interface SHALL provide a separate manual control for running image lookup across the existing comic collection.

#### Scenario: Show bulk image action
- **WHEN** the collection grid is displayed
- **THEN** the web interface SHALL provide a bulk image search action separate from application startup.

#### Scenario: Run bulk image search
- **WHEN** a user starts bulk image search
- **THEN** the web interface SHALL call the bulk image search endpoint and show progress or completion status.

#### Scenario: Show bulk image result
- **WHEN** bulk image search completes
- **THEN** the web interface SHALL show counts for selected images, skipped comics, comics with no image found, and failed lookups.
