# Implementation Plan: Meeting Authentication Requirement Feature

## Overview

This implementation plan breaks down the meeting-requires-auth feature into discrete coding tasks. Each task builds on previous steps and includes references to the specific requirements being addressed. The plan follows a logical progression: data model → storage → CLI → join logic → testing.

## Tasks

- [x] 1. Extend Meeting model with requires_auth field
  - Add `requires_auth: bool = False` field to the Meeting dataclass in `src/zoom_joiner/models.py`
  - Ensure the field has a default value of `False` for backward compatibility
  - Update the docstring to document the new field
  - _Requirements: 1.1, 1.2, 1.3_

- [ ]* 1.1 Write property test for Meeting model field
  - **Property 1: CLI Flag Correctly Sets requires_auth Field**
  - **Validates: Requirements 1.1, 1.2, 1.3**
  - Test that meetings created with the flag have requires_auth=True, without have False

- [ ] 2. Update MeetingStore serialization
  - [x] 2.1 Update `_save_to_storage()` method to include `requires_auth` in JSON output
    - Add `'requires_auth': m.requires_auth` to the dictionary in `src/zoom_joiner/meeting_store.py`
    - _Requirements: 1.4_
  
  - [x] 2.2 Update `_load_from_storage()` method to read `requires_auth` from JSON
    - Add `requires_auth=meeting_data.get('requires_auth', False)` when creating Meeting objects
    - Use `.get()` with default `False` for backward compatibility
    - _Requirements: 1.4_

- [ ]* 2.3 Write property test for serialization round-trip
  - **Property 2: Serialization Round-Trip Preserves requires_auth**
  - **Validates: Requirements 1.4, 3.3**
  - Test that for any Meeting, serializing then deserializing preserves requires_auth value

- [ ] 3. Add --requires-auth flag to CLI schedule add command
  - [x] 3.1 Add `--requires-auth` flag to the `add_meeting` command in `src/zoom_joiner/cli.py`
    - Add `@click.option('--requires-auth', is_flag=True, help='Require Zoom authentication for this meeting')`
    - Add `requires_auth` parameter to the function signature
    - Pass `requires_auth=requires_auth` when creating the Meeting object
    - _Requirements: 1.1, 1.2_

- [ ]* 3.2 Write unit tests for CLI flag handling
  - Test adding a meeting with `--requires-auth` flag
  - Test adding a meeting without the flag (default behavior)
  - Verify the Meeting object has the correct requires_auth value
  - _Requirements: 1.1, 1.2_

- [ ] 4. Update schedule list command to display authentication status
  - [x] 4.1 Modify `list_meetings` command in `src/zoom_joiner/cli.py`
    - After displaying meeting details, add conditional display of auth status
    - If `meeting.requires_auth` is True, display "🔐 Authentication Required"
    - If `meeting.requires_auth` is False, display "○ Public (No Auth)"
    - _Requirements: 3.1, 3.2_

- [ ]* 4.2 Write property test for display format
  - **Property 4: Display Format Shows Authentication Status**
  - **Validates: Requirements 3.1, 3.2**
  - Test that output contains correct indicator based on requires_auth value

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 6. Modify browser join logic to conditionally attempt sign-in
  - [x] 6.1 Update `_try_browser_join()` method in `src/zoom_joiner/meeting_joiner.py`
    - After navigating to Zoom web client, check `meeting.requires_auth`
    - If `requires_auth=True` and credentials exist: attempt sign-in (existing logic)
    - If `requires_auth=True` and no credentials: log warning and continue
    - If `requires_auth=False`: skip sign-in entirely, log info message
    - _Requirements: 2.1, 2.2, 2.3_

- [ ]* 6.2 Write property test for conditional sign-in behavior
  - **Property 3: Conditional Sign-In Based on requires_auth**
  - **Validates: Requirements 2.1, 2.2, 2.3**
  - Test that sign-in is attempted/skipped based on requires_auth and credential availability

- [ ]* 6.3 Write unit tests for join logic edge cases
  - Test joining with requires_auth=True and credentials present
  - Test joining with requires_auth=True and no credentials (warning logged)
  - Test joining with requires_auth=False (sign-in skipped)
  - _Requirements: 2.1, 2.2, 2.3_

- [ ] 7. Add backward compatibility test
  - [x] 7.1 Create test for loading meetings from JSON without requires_auth field
    - Create a test JSON file with meetings missing the `requires_auth` field
    - Load the schedule and verify all meetings default to `requires_auth=False`
    - _Requirements: 1.4_

- [x] 8. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties
- Unit tests validate specific examples and edge cases
- The implementation follows a logical order: model → storage → CLI → join logic
- Backward compatibility is maintained throughout by defaulting requires_auth to False

