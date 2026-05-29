## Purpose
Define the bounded-context map for the comic collection application so requirements can be owned by focused domains during spec-driven development.

## Requirements

### Requirement: Domain Boundary Map
The application SHALL separate baseline specifications into bounded domains that describe comic catalog rules, collection browsing, search, import, persistence, web interface behavior, and public API contracts.

#### Scenario: Identify catalog responsibilities
- **WHEN** defining requirements for comic identity, fields, duplicate detection, creation, updates, deletion, or lookup by ID
- **THEN** those requirements SHALL belong to the catalog domain.

#### Scenario: Identify browsing responsibilities
- **WHEN** defining requirements for listing, sorting, pagination, counts, or empty collection presentation
- **THEN** those requirements SHALL belong to the collection browsing domain.

#### Scenario: Identify search responsibilities
- **WHEN** defining requirements for query matching or search suggestions
- **THEN** those requirements SHALL belong to the search domain.

#### Scenario: Identify import responsibilities
- **WHEN** defining requirements for adding comics from form rows or JSON payloads
- **THEN** those requirements SHALL belong to the import domain.

#### Scenario: Identify persistence responsibilities
- **WHEN** defining requirements for CSV loading, JSON loading, saving, exporting, or storage error handling
- **THEN** those requirements SHALL belong to the persistence domain.

#### Scenario: Identify delivery responsibilities
- **WHEN** defining requirements for browser pages, form handling, redirects, flash messages, navigation, or JSON endpoints
- **THEN** browser-facing requirements SHALL belong to the web interface domain and JSON endpoint contracts SHALL belong to the public API domain.
