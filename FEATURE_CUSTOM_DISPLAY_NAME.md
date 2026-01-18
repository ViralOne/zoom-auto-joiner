# Custom Display Name Per Meeting Feature

## Overview
Added the ability to specify a custom display name for individual meetings, overriding the global display name configuration.

## Changes Made

### 1. Model Updates (`src/zoom_joiner/models.py`)
- Added optional `display_name` field to the `Meeting` dataclass
- Field is `None` by default, allowing backward compatibility

### 2. CLI Updates (`src/zoom_joiner/cli.py`)
- Added `--name` option to `schedule add` command
- Updated `schedule list` command to display custom display names
- Updated help text and examples

### 3. Meeting Joiner Updates (`src/zoom_joiner/meeting_joiner.py`)
- Modified browser join logic to use meeting-specific display name if provided
- Falls back to global config display name if not specified

### 4. Documentation Updates (`README.md`)
- Added examples showing `--name` usage
- Added FAQ entry explaining the feature
- Updated JSON format example to show `display_name` field
- Updated Quick Start section with custom name example

### 5. Tests (`tests/test_models.py`)
- Added `TestMeetingDisplayName` test class with 3 tests
- Updated test data generation to include `display_name`
- All 25 tests pass

## Usage Examples

### Add a meeting with custom display name:
```bash
zoom-joiner schedule add \
  --title "Client Call" \
  --time "14:00" \
  --url "https://zoom.us/j/555555555" \
  --name "John Smith" \
  --permanent
```

### Add a meeting using global display name:
```bash
zoom-joiner schedule add \
  --title "Team Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123456789" \
  --permanent
```

### JSON format with custom display name:
```json
{
  "meetings": [
    {
      "id": "meeting-1",
      "title": "Client Call",
      "start_time": "2026-01-20T14:00:00",
      "zoom_url": "https://zoom.us/j/555555555",
      "display_name": "John Smith"
    }
  ]
}
```

## Use Cases
- Using different professional names for different clients
- Joining meetings with client-facing names vs internal names
- Testing with different identities
- Maintaining separate professional personas

## Backward Compatibility
- Existing meetings without `display_name` will continue to work
- Falls back to global config display name when not specified
- No breaking changes to existing functionality
