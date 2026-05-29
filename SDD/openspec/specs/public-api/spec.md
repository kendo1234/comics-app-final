## Purpose
Define the JSON API contracts exposed by the comic collection application.

## Requirements

### Requirement: Comics Collection Endpoint
The public API SHALL expose the comic collection as JSON.

#### Scenario: Get all comics
- **WHEN** a client requests GET /api/comics
- **THEN** the API SHALL return a JSON array of comics.

#### Scenario: Comic response fields
- **WHEN** the API returns a comic
- **THEN** the comic object SHALL include id, title, volume, writer, and artist fields.

### Requirement: Single Comic Endpoint
The public API SHALL expose individual comics by ID.

#### Scenario: Get existing comic
- **WHEN** a client requests GET /api/comics/{id} for an existing comic
- **THEN** the API SHALL return that comic as JSON.

#### Scenario: Get missing comic
- **WHEN** a client requests GET /api/comics/{id} for a nonexistent comic
- **THEN** the API SHALL return HTTP 404 with a JSON error message.

### Requirement: Search Suggestions Endpoint
The public API SHALL expose search suggestions as JSON.

#### Scenario: Get suggestions
- **WHEN** a client requests GET /api/search-suggestions with query parameter q
- **THEN** the API SHALL return a JSON array of suggestion strings.

#### Scenario: Short suggestion query
- **WHEN** the q parameter is shorter than 3 characters
- **THEN** the API SHALL return an empty JSON array.
