# persistence Specification

## Purpose
TBD - created by archiving change ui-image-grid. Update Purpose after archive.
## Requirements
### Requirement: Image Metadata Persistence
The application SHALL persist comic image metadata independently from comic catalog storage.

#### Scenario: Save image metadata
- **WHEN** image metadata is created or updated for a comic
- **THEN** the application SHALL save the metadata without rewriting unrelated comic fields.

#### Scenario: Save provider usage metadata
- **WHEN** image metadata is saved for a provider-sourced image
- **THEN** the application SHALL persist source URL, provider item URL when available, attribution label when required, and cache permission status.

#### Scenario: Load image metadata
- **WHEN** the application starts and image metadata storage exists
- **THEN** the application SHALL load image metadata and make it available by comic ID.

#### Scenario: Missing image metadata storage
- **WHEN** image metadata storage does not exist
- **THEN** the application SHALL start with no selected comic thumbnails.

### Requirement: Thumbnail Cache Persistence
The application SHALL store downloaded thumbnail files in a configurable local cache directory.

#### Scenario: Cache directory missing
- **WHEN** a thumbnail is about to be cached and the cache directory does not exist
- **THEN** the application SHALL create the cache directory if permitted.

#### Scenario: Cache write failure
- **WHEN** a thumbnail file cannot be written
- **THEN** the application SHALL report the cache failure and leave existing image metadata unchanged.

#### Scenario: Caching not permitted
- **WHEN** a selected thumbnail is not permitted to be cached locally
- **THEN** the application SHALL avoid writing the thumbnail to the local cache and SHALL preserve source metadata needed for display.

#### Scenario: Remove stale cache reference
- **WHEN** a cached thumbnail reference points to a missing file
- **THEN** the application SHALL treat the thumbnail as unavailable until refreshed.

