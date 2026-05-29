## Purpose
Define comic search behavior and search suggestion behavior.

## Requirements

### Requirement: Comic Search
The application SHALL search comics by title, writer, and artist.

#### Scenario: Search by title
- **WHEN** a query matches part of a comic title using any letter casing
- **THEN** the application SHALL include that comic in the results.

#### Scenario: Search by writer
- **WHEN** a query matches part of a comic writer using any letter casing
- **THEN** the application SHALL include that comic in the results.

#### Scenario: Search by artist
- **WHEN** a query matches part of a comic artist using any letter casing
- **THEN** the application SHALL include that comic in the results.

#### Scenario: Search with no matches
- **WHEN** a query matches no title, writer, or artist
- **THEN** the application SHALL return an empty result list.

#### Scenario: Empty search query
- **WHEN** a user submits an empty search query
- **THEN** the application SHALL return the user to the full collection list.

### Requirement: Search Result Browsing
The application SHALL allow search results to be sorted and paginated using the same supported fields and page size as the full collection list.

#### Scenario: Sort search results
- **WHEN** a user searches and chooses a supported sort field and order
- **THEN** the application SHALL sort only the matching search results.

#### Scenario: Paginate search results
- **WHEN** search results exceed one page
- **THEN** the application SHALL paginate the matching search results.

### Requirement: Search Suggestions
The application SHALL provide search suggestions for sufficiently long queries.

#### Scenario: Query too short
- **WHEN** the suggestion query is shorter than 3 characters
- **THEN** the application SHALL return no suggestions.

#### Scenario: Return unique suggestions
- **WHEN** the suggestion query is at least 3 characters
- **THEN** the application SHALL search matching comics and return unique title, writer, and artist values.

#### Scenario: Limit suggestions
- **WHEN** more than 10 suggestions are available
- **THEN** the application SHALL return no more than 10 sorted suggestions.
