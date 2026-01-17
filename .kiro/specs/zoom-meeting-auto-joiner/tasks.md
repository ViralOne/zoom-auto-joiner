# Implementation Plan: Zoom Meeting Auto-Joiner

## Overview

This implementation plan breaks down the Zoom Meeting Auto-Joiner into discrete coding tasks. The approach follows a bottom-up strategy: building core data models and utilities first, then configuration and credential management, followed by meeting storage and monitoring, and finally the CLI interface. Each task builds on previous work to ensure incremental progress with no orphaned code.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create Python package structure with `src/zoom_joiner/` directory
  - Create `pyproject.toml` with dependencies: `keyring`, `selenium`, `python-dateutil`, `click`, `hypothesis` (dev)
  - Create `README.md` with installation and usage instructions
  - Set up `.gitignore` for Python projects
  - _Requirements: 7.1_

- [-] 2. Implement core data models
  - [x] 2.1 Create `models.py` with `Meeting` and `Config` dataclasses
    - Implement `Meeting` dataclass with id, title, start_time, zoom_url, password, completed fields
    - Implement `Config` dataclass with display_name, audio_muted, video_enabled, advance_join_minutes, auto_start fields
    - Add `__post_init__` validation for required fields
    - _Requirements: 1.3, 4.1, 4.2, 4.3, 4.4_

  - [x] 2.2 Write property test for Meeting validation
    - **Property 2: Meeting Validation**
    - **Validates: Requirements 1.3**

  - [x] 2.3 Write unit tests for data models
    - Test Meeting creation with valid data
    - Test Meeting validation rejects missing fields
    - Test Config creation with defaults
    - _Requirements: 1.3, 4.1, 4.2, 4.3, 4.4_

- [ ] 3. Implement Configuration Manager
  - [x] 3.1 Create `config_manager.py` with ConfigManager class
    - Implement `load_config()` to read from `~/.zoom-joiner/config.json`
    - Implement `save_config()` to write JSON with proper formatting
    - Implement getter/setter methods for all config fields
    - Handle missing config file by creating with defaults
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [x] 3.2 Write property test for configuration persistence
    - **Property 9: Configuration Persistence**
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5**

  - [x] 3.3 Write unit tests for ConfigManager
    - Test loading existing config file
    - Test creating default config when file missing
    - Test saving config creates valid JSON
    - Test handling invalid JSON in config file
    - _Requirements: 4.5_

- [ ] 4. Implement Credential Manager
  - [x] 4.1 Create `credential_manager.py` with CredentialManager class
    - Implement `store_credentials()` using `keyring` library
    - Implement `get_credentials()` to retrieve from keychain
    - Implement `delete_credentials()` to remove from keychain
    - Implement `has_credentials()` to check existence
    - Use service name "zoom-auto-joiner" for keyring
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

  - [ ]* 4.2 Write property test for credential round-trip
    - **Property 10: Credential Round-Trip**
    - **Validates: Requirements 5.1, 5.4, 5.5**

  - [ ]* 4.3 Write property test for credential encryption
    - **Property 11: Credential Encryption**
    - **Validates: Requirements 5.2, 5.3**

  - [ ]* 4.4 Write unit tests for CredentialManager
    - Test storing and retrieving credentials
    - Test deleting credentials
    - Test has_credentials returns correct status
    - Test handling keychain access errors
    - _Requirements: 5.1, 5.5_

- [ ] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Implement schedule parsing utilities
  - [x] 6.1 Create `parsers.py` with schedule parsing functions
    - Implement `parse_json_schedule()` to parse JSON format
    - Implement `parse_csv_schedule()` to parse CSV format
    - Implement `parse_ics_schedule()` to parse ICS calendar files
    - Extract Zoom URLs and passwords from calendar entries
    - Return list of Meeting objects from each parser
    - _Requirements: 1.1, 1.2_

  - [ ]* 6.2 Write property test for schedule format parsing
    - **Property 1: Schedule Format Parsing**
    - **Validates: Requirements 1.1, 1.2**

  - [ ]* 6.3 Write unit tests for parsers
    - Test parsing valid JSON schedule
    - Test parsing valid CSV schedule
    - Test parsing valid ICS calendar
    - Test handling invalid formats
    - Test extracting passwords from Zoom URLs
    - _Requirements: 1.1, 1.2_

- [ ] 7. Implement Meeting Store
  - [x] 7.1 Create `meeting_store.py` with MeetingStore class
    - Implement `load_schedule()` to load from file using parsers
    - Implement `add_meeting()` to add individual meetings
    - Implement `get_upcoming_meetings()` to filter by time window
    - Implement `mark_completed()` to update meeting status
    - Implement `get_all_meetings()` to retrieve full schedule
    - Implement `clear_past_meetings()` to remove old entries
    - Store meetings in `~/.zoom-joiner/schedule.json`
    - _Requirements: 1.1, 1.2, 1.4, 1.5_

  - [ ]* 7.2 Write property test for schedule storage round-trip
    - **Property 3: Schedule Storage Round-Trip**
    - **Validates: Requirements 1.4**

  - [ ]* 7.3 Write property test for multiple meetings per day
    - **Property 4: Multiple Meetings Per Day**
    - **Validates: Requirements 1.5**

  - [ ]* 7.4 Write property test for completion tracking
    - **Property 6: Completion Tracking**
    - **Validates: Requirements 2.4**

  - [ ]* 7.5 Write unit tests for MeetingStore
    - Test loading schedule from JSON file
    - Test adding individual meetings
    - Test retrieving upcoming meetings
    - Test marking meetings as completed
    - Test clearing past meetings
    - _Requirements: 1.4, 1.5, 2.4_

- [ ] 8. Implement Zoom URL utilities
  - [x] 8.1 Create `zoom_utils.py` with URL handling functions
    - Implement `extract_meeting_id()` to parse meeting ID from URL
    - Implement `extract_password()` to parse password parameter
    - Implement `build_zoom_url_scheme()` to create `zoommtg://` URL
    - Handle URLs with and without passwords
    - _Requirements: 3.3_

  - [ ]* 8.2 Write property test for password extraction
    - **Property 7: Password Extraction**
    - **Validates: Requirements 3.3**

  - [ ]* 8.3 Write unit tests for zoom_utils
    - Test extracting meeting ID from various URL formats
    - Test extracting password from URL parameters
    - Test handling URLs without passwords
    - Test building URL scheme with display name
    - _Requirements: 3.3_

- [ ] 9. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 10. Implement Meeting Joiner
  - [x] 10.1 Create `meeting_joiner.py` with MeetingJoiner class
    - Implement `join_meeting()` as main entry point
    - Implement `_try_native_client()` to launch via URL scheme
    - Implement `_try_browser_join()` using Selenium as fallback
    - Use `subprocess` to launch Zoom with `zoommtg://` URL
    - Configure Selenium to automate web-based joining
    - Return `JoinResult` with success status and error message
    - _Requirements: 3.1, 3.2, 3.3, 3.4_

  - [ ]* 10.2 Write property test for invalid link error handling
    - **Property 12: Invalid Link Error Handling**
    - **Validates: Requirements 6.2**

  - [ ]* 10.3 Write unit tests for MeetingJoiner
    - Test URL scheme generation for native client
    - Test password inclusion in join URL
    - Test handling missing Zoom client
    - Test error handling for invalid URLs
    - _Requirements: 3.1, 3.3, 6.1, 6.2_

- [ ] 11. Implement logging system
  - [x] 11.1 Create `logger.py` with logging configuration
    - Configure Python logging to write to `~/.zoom-joiner/logs.txt`
    - Implement log rotation (keep last 7 days)
    - Add log levels: INFO, WARNING, ERROR
    - Format logs with timestamp, level, and message
    - _Requirements: 3.5, 6.2, 6.3, 6.4_

  - [ ]* 11.2 Write property test for join event logging
    - **Property 8: Join Event Logging**
    - **Validates: Requirements 3.5**

  - [ ]* 11.3 Write unit tests for logger
    - Test log file creation
    - Test log entry formatting
    - Test log rotation
    - _Requirements: 3.5_

- [ ] 12. Implement Meeting Monitor
  - [x] 12.1 Create `meeting_monitor.py` with MeetingMonitor class
    - Implement `start()` to begin monitoring in background thread
    - Implement `stop()` to gracefully stop monitoring
    - Implement `is_running()` to check monitor status
    - Implement monitoring loop that checks every 30 seconds
    - Use `get_upcoming_meetings()` to find meetings to join
    - Call `MeetingJoiner.join_meeting()` for meetings in window
    - Mark meetings as completed after join attempt
    - Log all join attempts and outcomes
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 3.5_

  - [ ]* 12.2 Write property test for meeting trigger detection
    - **Property 5: Meeting Trigger Detection**
    - **Validates: Requirements 2.2**

  - [ ]* 12.3 Write property test for error resilience
    - **Property 13: Error Resilience**
    - **Validates: Requirements 6.5**

  - [ ]* 12.4 Write unit tests for MeetingMonitor
    - Test starting and stopping monitor
    - Test identifying meetings in join window
    - Test skipping completed meetings
    - Test handling errors without crashing
    - Test monitoring continues after errors
    - _Requirements: 2.2, 2.4, 6.5_

- [ ] 13. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 14. Implement CLI interface
  - [x] 14.1 Create `cli.py` with Click command groups
    - Implement `config` command group with set-name, set-audio, set-video, set-advance subcommands
    - Implement `creds` command group with set and remove subcommands
    - Implement `schedule` command group with load, add, list, clear-past subcommands
    - Implement `start`, `stop`, `status` commands for monitor control
    - Implement `logs` command to display recent log entries
    - Wire all commands to appropriate manager classes
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

  - [ ]* 14.2 Write property test for service state management
    - **Property 15: Service State Management**
    - **Validates: Requirements 7.3, 7.4**

  - [ ]* 14.3 Write property test for schedule display completeness
    - **Property 14: Schedule Display Completeness**
    - **Validates: Requirements 7.2**

  - [ ]* 14.4 Write property test for log display completeness
    - **Property 16: Log Display Completeness**
    - **Validates: Requirements 7.5**

  - [ ]* 14.5 Write unit tests for CLI commands
    - Test config commands update configuration
    - Test creds commands store/remove credentials
    - Test schedule commands manage meetings
    - Test start/stop commands control monitor
    - Test status command shows correct state
    - Test logs command displays recent entries
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [ ] 15. Implement graceful shutdown handling
  - [x] 15.1 Add signal handlers to `meeting_monitor.py`
    - Implement signal handlers for SIGINT and SIGTERM
    - Save current state on shutdown signal
    - Stop monitor gracefully
    - Flush logs before exit
    - _Requirements: 8.5_

  - [ ] 15.2 Write property test for graceful shutdown
    - **Property 17: Graceful Shutdown State Preservation**
    - **Validates: Requirements 8.5**

  - [ ]* 15.3 Write unit tests for shutdown handling
    - Test signal handlers save state
    - Test monitor stops gracefully
    - Test state restored after restart
    - _Requirements: 8.5_

- [ ] 16. Create main entry point
  - [x] 16.1 Create `__main__.py` to wire everything together
    - Import CLI from `cli.py`
    - Set up application entry point
    - Handle uncaught exceptions with logging
    - Create `zoom-joiner` console script in `pyproject.toml`
    - _Requirements: 7.1_

- [ ] 17. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 18. Create installation and usage documentation
  - [x] 18.1 Update README.md with comprehensive documentation
    - Add installation instructions
    - Add configuration examples
    - Add usage examples for all CLI commands
    - Add troubleshooting section
    - Add example schedule files (JSON, CSV, ICS)
    - _Requirements: 7.1_

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties
- Unit tests validate specific examples and edge cases
- The implementation uses Python with `keyring`, `selenium`, `click`, and `hypothesis` libraries
