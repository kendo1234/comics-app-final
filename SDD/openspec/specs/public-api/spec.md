# public-api Specification

## Purpose
TBD - created by archiving change ui-image-grid. Update Purpose after archive.
## Requirements
### Requirement: Comic Image Metadata Endpoint
The public API SHALL provide comic image metadata for grid rendering and asynchronous UI updates.

#### Scenario: Get image metadata for comic
- **WHEN** a client requests image metadata for an existing comic
- **THEN** the API SHALL return the comic ID, image status, cached thumbnail URL when available, provider-hosted thumbnail URL when allowed, provider name when available, attribution label when required, and update timestamp when available.

#### Scenario: Get image metadata for missing comic
- **WHEN** a client requests image metadata for a nonexistent comic
- **THEN** the API SHALL return HTTP 404 with a JSON error message.

### Requirement: Comic Image First Lookup Endpoint
The public API SHALL provide a manual image lookup action that selects the first available Comic Vine image.

#### Scenario: Lookup and select first image for comic
- **WHEN** a client requests image lookup for an existing comic
- **THEN** the API SHALL perform provider lookup, select the first normalized candidate when available, update image metadata, and return the resulting image status and thumbnail URL when available.

#### Scenario: Lookup image for missing comic
- **WHEN** a client requests image lookup for a nonexistent comic
- **THEN** the API SHALL return HTTP 404 with a JSON error message.

#### Scenario: Provider failure during lookup
- **WHEN** provider lookup fails during image lookup
- **THEN** the API SHALL return a JSON error or no-image status without modifying existing cached thumbnail metadata.

### Requirement: Comic Image Selection Endpoint
The public API SHALL provide actions to replace the selected image with a manual URL and remove the selected image.

#### Scenario: Replace with manual URL
- **WHEN** a client submits a manual thumbnail URL for an existing comic
- **THEN** the API SHALL validate the URL, update image metadata, and return the resulting image status and thumbnail URL when available.

#### Scenario: Remove selected image
- **WHEN** a client requests selected image removal for an existing comic
- **THEN** the API SHALL clear selected image metadata and return a no-image status.

#### Scenario: Selection action for missing comic
- **WHEN** a client requests image selection, manual replacement, or removal for a nonexistent comic
- **THEN** the API SHALL return HTTP 404 with a JSON error message.

#### Scenario: Selection action fails
- **WHEN** image selection or manual replacement fails
- **THEN** the API SHALL return a JSON error without modifying existing cached thumbnail metadata.

### Requirement: Bulk Comic Image Search Endpoint
The public API SHALL provide a manual bulk image search action for existing comics.

#### Scenario: Bulk search all comics
- **WHEN** a client requests bulk image search
- **THEN** the API SHALL run provider lookup for existing comics without selected images and return a summary of selected, skipped, no-image, and failed counts.

#### Scenario: Bulk search preserves existing images
- **WHEN** bulk image search encounters a comic with selected image metadata
- **THEN** the API SHALL skip that comic by default.

#### Scenario: Bulk search provider failure
- **WHEN** provider lookup fails for one comic during bulk image search
- **THEN** the API SHALL include that comic in the failed result set and continue processing remaining comics.

