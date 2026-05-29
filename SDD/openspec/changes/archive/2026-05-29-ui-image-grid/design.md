## Context

The app currently stores comic records with title, volume, writer, artist, and ID fields, then renders a paginated table. It has no cover image field and no static image cache. The new feature should make browsing visual without turning every page load into a remote API call.

Chosen public provider:

- Comic Vine is comic-specific and exposes structured issue/volume data with image metadata. It requires a user API key, is non-commercial, rate-limited, and requires credit/link-back where its data is displayed.

## Goals / Non-Goals

**Goals:**

- Show comics in a responsive grid of image tiles.
- Fetch thumbnail candidates from Comic Vine using existing comic metadata.
- Let the user manually trigger image lookup or refresh.
- Populate the first available Comic Vine candidate when a user requests image lookup.
- Let the user manually replace or remove a selected thumbnail.
- Cache selected thumbnails locally and persist image metadata.
- Store source and attribution metadata needed to honor provider requirements.
- Provide clear fallback tiles when no image is available.
- Avoid blocking the collection page on slow or failed provider calls.

**Non-Goals:**

- Fully automate perfect cover matching for every comic.
- Replace the comic catalog model with a third-party data model.
- Require users to create an account or API key for the default image lookup path.
- Download or store full-resolution comic artwork unless explicitly added later.
- Remove the existing edit and delete workflows.

## Decisions

Use a separate image asset service from the existing comic service.

The image service should own provider lookup, candidate normalization, cache writes, metadata persistence, and refresh behavior. The comic catalog remains responsible for comic records and duplicate rules.

Use Comic Vine as the provider behind a small provider boundary.

Comic Vine lookup should search by a composed query such as comic title, volume, writer, and artist. Provider responses should be normalized into candidate records with provider name, provider item ID, image URL, title, creators when available, source URL, attribution label, and cache policy.

Require a configured Comic Vine API key for provider lookup.

If the API key is missing or provider access is disabled, the app should keep grid browsing available and report that provider lookup is unavailable. Manually supplied image URLs should continue to work.

Cache selected images locally.

After Comic Vine lookup selects the first available candidate or a user saves a manual image URL, the app should store image metadata. Collection grid rendering should use stored image metadata whenever available.

Keep image lookup user-driven at first.

The safest initial version is a manual per-comic "find image" action that selects the first available Comic Vine image. A later change can add richer candidate review if wrong matches become common.

Use asynchronous endpoints for image actions.

The collection grid should render only stored thumbnail state and fallback tiles. Provider lookup, first-candidate selection, manual URL replacement, and image removal should happen through JSON endpoints so slow provider calls do not block the grid page.

Honor provider usage requirements.

Provider integrations should store provider name, source URL, provider item URL when available, attribution label when needed, and cache policy. If a provider does not permit local caching for a returned image, the app should either display the provider-hosted thumbnail with required attribution or mark the candidate as unavailable for caching.

## Risks / Trade-offs

- Public provider search results may be inaccurate, especially for volume numbers that do not map cleanly to issue or book metadata.
- Comic Vine adds API key setup, non-commercial usage constraints, rate-limit handling, and credit/link-back obligations.
- Provider terms can affect whether thumbnails may be cached or require attribution/source links.
- Caching remote images improves performance but introduces local file management and stale image concerns.
- Bulk image fetching can be slow, so the UI should communicate progress and avoid long blocking requests where practical.
