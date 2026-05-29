# comic-image-assets Specification

## Purpose
TBD - created by archiving change ui-image-grid. Update Purpose after archive.
## Requirements
### Requirement: Comic Image Metadata
The application SHALL maintain image metadata separately from core comic records.

#### Scenario: Store selected thumbnail metadata
- **WHEN** a thumbnail is selected for a comic
- **THEN** the application SHALL record the comic ID, provider name, provider item ID when available, source image URL, provider item URL when available, attribution label when required, cached image path when available, image status, cache permission status, and update timestamp.

#### Scenario: Missing image metadata
- **WHEN** a comic has no image metadata
- **THEN** the application SHALL treat the comic as having no selected thumbnail without changing the comic record.

### Requirement: Comic Vine Image Provider Lookup
The application SHALL be able to request thumbnail candidates from Comic Vine using existing comic metadata when Comic Vine is configured.

#### Scenario: Lookup using Comic Vine
- **WHEN** a user requests image lookup for a comic and Comic Vine is configured
- **THEN** the application SHALL query Comic Vine using the comic title, volume, writer, and artist as search context.

#### Scenario: Normalize provider candidates
- **WHEN** the provider returns possible image matches
- **THEN** the application SHALL normalize each candidate to include provider name, provider item ID when available, title, creators when available, source image URL, displayable thumbnail URL, provider item URL when available, attribution label when required, and cache permission status.

#### Scenario: No provider candidates
- **WHEN** the provider returns no usable thumbnail candidates
- **THEN** the application SHALL mark the lookup as having no image available and preserve existing comic data.

#### Scenario: Provider failure
- **WHEN** the provider request times out, fails, or returns an invalid response
- **THEN** the application SHALL report the lookup failure without preventing normal collection browsing.

### Requirement: Comic Vine Provider Configuration
The application SHALL require Comic Vine configuration for provider-based image lookup.

#### Scenario: Comic Vine API key configured
- **WHEN** a Comic Vine API key is configured and the provider is enabled
- **THEN** the application SHALL allow Comic Vine candidate lookup.

#### Scenario: Comic Vine API key not configured
- **WHEN** no Comic Vine API key is configured
- **THEN** the application SHALL report that provider lookup is unavailable without preventing grid browsing or manual image replacement.

### Requirement: Local Thumbnail Cache
The application SHALL cache selected thumbnails locally for collection grid rendering.

#### Scenario: Cache selected thumbnail
- **WHEN** a user accepts a thumbnail candidate that permits local caching
- **THEN** the application SHALL download the thumbnail to local cache storage and associate the cached path with the comic image metadata.

#### Scenario: Provider disallows local cache
- **WHEN** a user accepts a thumbnail candidate that does not permit local caching
- **THEN** the application SHALL store provider/source metadata and use the provider-hosted thumbnail only when provider requirements can be met.

#### Scenario: Use cached thumbnail
- **WHEN** a comic has a cached thumbnail
- **THEN** the application SHALL use the cached thumbnail for collection display.

#### Scenario: Cached file missing
- **WHEN** image metadata references a cached thumbnail file that is missing
- **THEN** the application SHALL show the fallback thumbnail state and allow the image to be refreshed.

### Requirement: Manual Image Refresh
The application SHALL let users manually request, refresh, replace, or remove thumbnails for comics.

#### Scenario: Select first image candidate
- **WHEN** a user requests image lookup for a comic
- **THEN** the application SHALL perform provider lookup, select the first normalized candidate when available, and persist image metadata for that comic.

#### Scenario: No image candidate found
- **WHEN** a user requests image lookup for a comic and no provider candidate is available
- **THEN** the application SHALL leave existing image metadata unchanged and report that no image was found.

#### Scenario: Replace with manual URL
- **WHEN** a user provides a manual thumbnail URL for a comic
- **THEN** the application SHALL validate the URL, update image metadata for that comic, and cache the thumbnail when caching is permitted.

#### Scenario: Remove selected image
- **WHEN** a user removes the selected image for a comic
- **THEN** the application SHALL clear selected image metadata for that comic and return the comic to the fallback thumbnail state.

#### Scenario: Preserve existing image on failed lookup or replacement
- **WHEN** a comic already has a selected thumbnail and lookup, selection, or manual replacement fails
- **THEN** the application SHALL preserve the existing cached thumbnail unless the user explicitly removes it.

### Requirement: Manual Bulk Image Search
The application SHALL let users manually run image lookup across the existing comic collection without running that lookup during application startup.

#### Scenario: Bulk lookup is not automatic
- **WHEN** the application starts
- **THEN** the application SHALL NOT run bulk image lookup automatically.

#### Scenario: Bulk lookup skips comics with selected images
- **WHEN** a user runs bulk image lookup with default options
- **THEN** the application SHALL skip comics that already have selected image metadata.

#### Scenario: Bulk lookup selects first candidate
- **WHEN** bulk lookup finds one or more candidates for a comic without selected image metadata
- **THEN** the application SHALL select the first normalized candidate and persist image metadata for that comic.

#### Scenario: Bulk lookup no candidate
- **WHEN** bulk lookup finds no usable candidate for a comic
- **THEN** the application SHALL record that comic in the bulk result as no image found without modifying comic data.

#### Scenario: Bulk lookup provider failure
- **WHEN** provider lookup fails for a comic during bulk lookup
- **THEN** the application SHALL record that comic in the bulk result as failed and continue processing remaining comics.

### Requirement: Provider Usage Compliance
The application SHALL honor provider usage requirements when displaying, caching, refreshing, or removing comic image assets.

#### Scenario: Provider attribution required
- **WHEN** a selected image has provider attribution requirements
- **THEN** the application SHALL retain attribution metadata and make it available to the web interface.

#### Scenario: Provider disabled
- **WHEN** a provider is disabled by configuration
- **THEN** the application SHALL avoid calling that provider and continue using cached or manually supplied images where available.

