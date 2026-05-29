## Purpose
Define how the application loads, saves, and exports comic collection data using CSV and JSON files.

## Requirements

### Requirement: Storage Initialization
The application SHALL initialize its comic collection from configured CSV and JSON storage files.

#### Scenario: Start with no storage files
- **WHEN** neither configured storage file exists
- **THEN** the application SHALL start with an empty collection and next ID 1.

#### Scenario: Load CSV comics
- **WHEN** the configured CSV file exists
- **THEN** the application SHALL load comics from Title, Volume, Writer, and Artist columns and assign IDs in row order starting at 1.

#### Scenario: Load JSON comics
- **WHEN** the configured JSON file exists
- **THEN** the application SHALL load comic records from JSON and advance the next ID beyond the highest loaded ID.

#### Scenario: Load mixed storage
- **WHEN** both CSV and JSON files exist
- **THEN** the application SHALL load CSV comics and then add JSON comics whose IDs were not already loaded.

#### Scenario: Handle storage load errors
- **WHEN** a storage file cannot be loaded
- **THEN** the application SHALL report the load error without crashing initialization.

### Requirement: JSON Persistence
The application SHALL save the current comic collection to JSON after successful mutations.

#### Scenario: Save after add
- **WHEN** a comic is added
- **THEN** the application SHALL write the current collection to the configured JSON file.

#### Scenario: Save after update
- **WHEN** a comic is updated
- **THEN** the application SHALL write the current collection to the configured JSON file.

#### Scenario: Save after delete
- **WHEN** a comic is deleted
- **THEN** the application SHALL write the current collection to the configured JSON file.

#### Scenario: Handle JSON save errors
- **WHEN** the JSON file cannot be written
- **THEN** the application SHALL report the save error.

### Requirement: CSV Export
The application SHALL write the current comic collection to CSV after successful mutations and when export is requested.

#### Scenario: Auto-export after add
- **WHEN** a comic is added
- **THEN** the application SHALL write the current collection to the configured CSV file.

#### Scenario: Auto-export after update
- **WHEN** a comic is updated
- **THEN** the application SHALL write the current collection to the configured CSV file.

#### Scenario: Auto-export after delete
- **WHEN** a comic is deleted
- **THEN** the application SHALL write the current collection to the configured CSV file.

#### Scenario: Export requested
- **WHEN** CSV export is requested without a custom filename
- **THEN** the application SHALL write to the configured CSV file and return that filename.

#### Scenario: Handle CSV save errors
- **WHEN** the CSV file cannot be written
- **THEN** the application SHALL report the save error.
