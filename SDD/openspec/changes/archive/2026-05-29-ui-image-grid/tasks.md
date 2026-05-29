## 1. Image Asset Model and Storage

- [x] 1.1 Define image metadata fields for comic ID, provider, provider item ID, source URL, provider item URL, attribution label, cached path, cache permission, status, and timestamps.
- [x] 1.2 Add local storage for image metadata without changing the core comic duplicate rules.
- [x] 1.3 Add local thumbnail cache directory handling.
- [x] 1.4 Add tests for image metadata load/save and missing-cache behavior.

## 2. Provider Lookup

- [x] 2.1 Add a provider interface for comic image candidate lookup.
- [x] 2.2 Implement Comic Vine lookup using comic title, volume, writer, and artist query context.
- [x] 2.3 Require Comic Vine lookup when an API key is configured.
- [x] 2.4 Normalize provider responses into image candidates.
- [x] 2.5 Add timeout, error, and no-result handling tests.
- [x] 2.6 Add provider disablement and provider usage metadata handling.

## 3. Image Selection and Caching

- [x] 3.1 Add per-comic image lookup that selects the first available Comic Vine candidate.
- [x] 3.2 Add first-candidate selection and caching to local thumbnail files when permitted.
- [x] 3.3 Add manual URL replacement and selected image removal behavior.
- [x] 3.4 Add fallback behavior when no image is available.
- [x] 3.5 Add tests for candidate lookup, selection, manual replacement, removal, provider usage metadata, and fallback states.

## 4. Grid Web Interface

- [x] 4.1 Add a responsive tile grid collection view.
- [x] 4.2 Show thumbnail, title, volume, writer/artist summary, edit action, delete action, and image lookup action on each tile.
- [x] 4.3 Preserve sorting, search, and pagination behavior in the grid view.
- [x] 4.4 Keep a path to the existing detail/list management view.
- [x] 4.5 Add first-image lookup, manual URL replacement, image removal, and provider attribution UI.
- [x] 4.6 Add template and route tests for grid rendering, fallback thumbnails, first-image lookup, and image action statuses.

## 5. API and Integration

- [x] 5.1 Add JSON endpoints for image metadata, first-image lookup, manual URL replacement, selected image removal, and bulk image search.
- [x] 5.2 Add configuration for Comic Vine API key, provider enablement, timeout, and cache directory.
- [x] 5.3 Document provider setup, provider usage/attribution behavior, cache behavior, and expected fallback behavior.
- [x] 5.4 Run OpenSpec validation and the Python test suite.

## 6. Bulk Image Search

- [x] 6.1 Add manual bulk image lookup service behavior that does not run during application startup.
- [x] 6.2 Skip comics with selected image metadata by default.
- [x] 6.3 Select and persist the first normalized Comic Vine candidate for comics without images.
- [x] 6.4 Continue processing remaining comics when one lookup fails and return per-comic result details.
- [x] 6.5 Add a separate web UI action for bulk image search with completion summary.
- [x] 6.6 Add a JSON endpoint for bulk image search.
- [x] 6.7 Add tests for bulk image search success, skip, no-image, and failure behavior.
- [x] 6.8 Run OpenSpec validation and the Python test suite.
