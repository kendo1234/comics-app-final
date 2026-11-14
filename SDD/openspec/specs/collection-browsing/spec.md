## Purpose
Define how users browse, sort, and paginate the comic collection and search result lists.

## Requirements

### Requirement: Collection Listing
The application SHALL provide a browsable list of comics in the collection.

#### Scenario: Show collection
- **WHEN** a user opens the collection page
- **THEN** the application SHALL display comics from the current collection.

#### Scenario: Show empty collection
- **WHEN** the collection contains no comics
- **THEN** the application SHALL present an empty state with a path to add a comic.

### Requirement: Collection Sorting
The application SHALL support sorting comics by title, writer, artist, and volume in ascending or descending order.

#### Scenario: Sort text fields case-insensitively
- **WHEN** comics are sorted by title, writer, or artist
- **THEN** the application SHALL compare values case-insensitively.

#### Scenario: Sort numeric volume values
- **WHEN** comics are sorted by volume
- **THEN** the application SHALL sort digit-only volume values numerically.

#### Scenario: Sort non-numeric volume values
- **WHEN** comics with non-numeric volume values are sorted by volume
- **THEN** the application SHALL treat those values as zero for sorting.

#### Scenario: Preserve selected sort direction
- **WHEN** a user requests descending order
- **THEN** the application SHALL reverse the selected sort order.

### Requirement: Collection Pagination
The application SHALL paginate collection and search result lists.

#### Scenario: Default first page
- **WHEN** no page is requested
- **THEN** the application SHALL display page 1.

#### Scenario: Page size
- **WHEN** comics are listed
- **THEN** the application SHALL show up to 50 comics per page.

#### Scenario: Calculate pagination state
- **WHEN** a list contains more comics than fit on the current page
- **THEN** the application SHALL calculate total pages, total comics, previous page availability, and next page availability.

#### Scenario: Preserve navigation context
- **WHEN** a user navigates between pages
- **THEN** the application SHALL preserve the active sort and search context where applicable.
