## Purpose
Define how comics enter the catalog through single form entry, bulk form entry, and JSON import.

## Requirements

### Requirement: Single Comic Import
The application SHALL allow a user to add one comic from form input.

#### Scenario: Add valid single comic
- **WHEN** a user submits complete single-comic form data
- **THEN** the application SHALL trim the submitted fields, add the comic, show a success message, and redirect to the collection list.

#### Scenario: Reject invalid single comic
- **WHEN** a user submits incomplete single-comic form data
- **THEN** the application SHALL show an error message and keep the user on the add form.

### Requirement: Bulk Form Import
The application SHALL allow a user to add multiple comics from indexed form rows.

#### Scenario: Process complete rows
- **WHEN** a user submits multiple comic rows
- **THEN** the application SHALL add rows where title, volume, writer, and artist are all present after trimming.

#### Scenario: Stop at first missing title index
- **WHEN** the bulk form parser reaches an indexed row with no title
- **THEN** the application SHALL stop reading further indexed rows.

#### Scenario: Reject no complete rows
- **WHEN** no complete comic rows are submitted
- **THEN** the application SHALL show an error message and keep the user on the bulk add form.

#### Scenario: Reject duplicate in bulk import
- **WHEN** any submitted bulk comic duplicates an existing comic title and volume
- **THEN** the application SHALL reject the bulk import before adding any new comics.

#### Scenario: Add valid bulk import
- **WHEN** all complete submitted rows are valid and non-duplicate
- **THEN** the application SHALL add all valid comics, show the number added, and redirect to the collection list.

### Requirement: JSON Import
The application SHALL allow a user to add comics from a pasted JSON payload.

#### Scenario: Accept JSON array
- **WHEN** the payload is a JSON array of comic objects
- **THEN** the application SHALL import comic entries from that array.

#### Scenario: Accept comics object wrapper
- **WHEN** the payload is a JSON object containing a comics array
- **THEN** the application SHALL import comic entries from the comics array.

#### Scenario: Reject missing comics wrapper
- **WHEN** the payload is a JSON object without a comics array
- **THEN** the application SHALL reject the payload with an explanatory error.

#### Scenario: Reject invalid JSON
- **WHEN** the payload cannot be parsed as JSON
- **THEN** the application SHALL reject the payload with an invalid JSON error.

#### Scenario: Reject non-object comic entries
- **WHEN** a JSON comic entry is not an object
- **THEN** the application SHALL reject the payload and identify the invalid comic entry number.

#### Scenario: Reject no complete JSON entries
- **WHEN** the JSON payload contains no complete comic entries
- **THEN** the application SHALL reject the payload.

#### Scenario: Add valid JSON import
- **WHEN** the JSON payload contains valid non-duplicate comic entries
- **THEN** the application SHALL add the comics, show the number added, and redirect to the collection list.
