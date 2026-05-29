## Purpose
Define browser-facing behavior for navigation, collection pages, forms, user feedback, and interactive search suggestions.

## Requirements

### Requirement: Navigation
The web interface SHALL provide navigation to the comic list, single add form, bulk add form, and JSON add form.

#### Scenario: Display primary navigation
- **WHEN** a page using the base layout is rendered
- **THEN** the user SHALL be able to navigate to all comics, add comic, add multiple comics, and add JSON.

### Requirement: Collection Page
The web interface SHALL render the collection list with search, sort, pagination, and row actions.

#### Scenario: Render comic rows
- **WHEN** comics are available for the current page
- **THEN** the page SHALL show each comic's title, volume, writer, artist, edit action, and delete action.

#### Scenario: Render search result heading
- **WHEN** a search query is active
- **THEN** the page SHALL show the query and number of matching comics.

#### Scenario: Clear active search
- **WHEN** a search query is active
- **THEN** the page SHALL provide a way to return to the full collection.

#### Scenario: Confirm delete
- **WHEN** a user activates a delete action
- **THEN** the page SHALL ask for confirmation before navigation continues.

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
The web interface SHALL communicate successful and failed actions with flash messages.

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
