## Why

The current collection view presents comics as a detail-heavy table. That works for management tasks, but it does not make the collection feel browsable or visually scannable. A tile grid of cover thumbnails would let users recognize comics faster and make the app feel more like a comic collection.

Comic cover data is not currently stored by the app, so the change also needs a way to discover and retain thumbnail images. The preferred approach is to fetch candidate images from a publicly available metadata service and cache the selected image locally so the app does not depend on a live remote request for every page render.

## What Changes

- Add a comic image asset capability that can look up thumbnail candidates for a comic using title, volume, writer, and artist context.
- Use Comic Vine as the image provider because it is comic-specific and exposes issue/volume image metadata through its API.
- Add local image metadata/cache storage so selected thumbnails persist after lookup.
- Add a tile grid collection view that displays comic thumbnails instead of the current table-first detail layout.
- Populate the first available Comic Vine image automatically when users run single-comic or bulk image lookup.
- Keep manual control for corrections: users can replace an image with a manual URL or remove a selected image.
- Use asynchronous image lookup endpoints so collection grid rendering uses cached data and does not wait on remote providers.
- Store provider/source metadata and follow provider usage requirements for attribution, source links, cache permissions, and provider disablement.
- Keep the existing list/detail management workflow available for editing and deletion.

## Capabilities

### New Capabilities

- `comic-image-assets`: Discover, select, cache, refresh, and fall back for comic thumbnail images.

### Modified Capabilities

- `web-interface`: Add a thumbnail tile grid collection view and user controls for image lookup/refresh.
- `persistence`: Persist comic image metadata and locally cached thumbnails separately from core comic records.
- `public-api`: Expose image metadata, first-image lookup, manual replacement, removal, and bulk image lookup endpoints for asynchronous grid interactions.

## Impact

- Affected code areas: Flask routes in `app.py`, catalog/image service code, templates, static assets, and tests.
- New storage concern: local thumbnail cache and image metadata mapping comic IDs to provider/source/cache information.
- New external dependency concern: outbound HTTP requests to public metadata services, provider rate limits, missing images, and provider errors.
- Configuration: Comic Vine API key, provider enablement, cache directory, and request timeout.
- UX impact: collection browsing shifts toward image tiles while preserving edit/delete access and fallback states.
