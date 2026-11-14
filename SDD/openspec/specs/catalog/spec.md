## Purpose
Define the core comic catalog rules, including comic record shape, required fields, duplicate detection, and comic lifecycle behavior.

## Requirements

### Requirement: Comic Records
The application SHALL represent each comic as a record with an optional integer ID, title, volume, writer, and artist.

#### Scenario: Create comic record
- **WHEN** a comic is created with title, volume, writer, artist, and ID values
- **THEN** the comic SHALL expose those same values without transformation.

### Requirement: Required Comic Fields
The application SHALL require title, volume, writer, and artist when creating or replacing user-submitted comic details.

#### Scenario: Reject incomplete single comic submission
- **WHEN** a user submits a single comic with any required field missing or blank
- **THEN** the application SHALL reject the submission and preserve the user on the entry form.

#### Scenario: Accept complete comic submission
- **WHEN** a user submits title, volume, writer, and artist values
- **THEN** the application SHALL be able to create or update the comic.

### Requirement: Duplicate Comic Detection
The application SHALL prevent two comics from sharing the same title and volume using case-insensitive comparison.

#### Scenario: Reject duplicate title and volume
- **WHEN** a comic exists with a title and volume
- **AND** another comic is added with the same title and volume using any letter casing
- **THEN** the application SHALL reject the new comic as a duplicate.

#### Scenario: Allow same title with different volume
- **WHEN** a comic exists with a title and volume
- **AND** another comic is added with the same title but a different volume
- **THEN** the application SHALL accept the new comic.

#### Scenario: Allow different title with same volume
- **WHEN** a comic exists with a title and volume
- **AND** another comic is added with a different title but the same volume
- **THEN** the application SHALL accept the new comic.

#### Scenario: Ignore current comic during update duplicate check
- **WHEN** a comic is updated without changing to another comic's title and volume pair
- **THEN** the application SHALL allow the update.

### Requirement: Comic Lifecycle
The application SHALL support adding, reading, updating, and deleting comics.

#### Scenario: Add comic
- **WHEN** a valid non-duplicate comic is added
- **THEN** the application SHALL assign the next available ID, store the comic, increment the next ID, and return the created comic.

#### Scenario: Get all comics
- **WHEN** all comics are requested
- **THEN** the application SHALL return the current comic collection.

#### Scenario: Get comic by ID
- **WHEN** an existing comic ID is requested
- **THEN** the application SHALL return that comic.

#### Scenario: Missing comic by ID
- **WHEN** a nonexistent comic ID is requested
- **THEN** the application SHALL indicate that no comic was found.

#### Scenario: Update comic
- **WHEN** an existing comic is updated with valid non-duplicate values
- **THEN** the application SHALL change only the provided fields and keep unspecified fields unchanged.

#### Scenario: Delete comic
- **WHEN** an existing comic is deleted
- **THEN** the application SHALL remove the comic and report success.

#### Scenario: Delete missing comic
- **WHEN** a nonexistent comic ID is deleted
- **THEN** the application SHALL report that no comic was deleted.
