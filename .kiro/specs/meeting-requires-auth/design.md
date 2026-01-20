# Design Document: Meeting Authentication Requirement Feature

## Overview

This feature adds the ability to specify whether a meeting requires Zoom account authentication when joining. By adding a `requires_auth` boolean field to the Meeting model and a `--requires-auth` CLI flag, users can control when stored credentials are used during the join process.

The design focuses on three key areas:
1. **Data Model Extension**: Adding the `requires_auth` field to the Meeting dataclass with proper defaults
2. **CLI Enhancement**: Adding the `--requires-auth` flag to the `schedule add` command and displaying auth status in `schedule list`
3. **Join Logic Modification**: Conditionally attempting sign-in based on the `requires_auth` flag during browser-based joins

The default behavior (no flag) maintains backward compatibility by defaulting to `False`, meaning no authentication is attempted unless explicitly requested.

## Architecture

### Component Interaction

```mermaid
graph TD
    A[CLI: schedule add] -->|creates Meeting with requires_auth| B[Meeting Model]
    B -->|serialized to JSON| C[MeetingStore]
    C -->|loads Meeting| D[MeetingMonitor]
    D -->|passes Meeting| E[MeetingJoiner]
    E -->|checks requires_auth| F{requires_auth?}
    F -->|True| G[Attempt Sign-in]
    F -->|False| H[Skip Sign-in]
    G --> I[Join Meeting]
    H --> I
    J[CLI: schedule list] -->|reads from| C
    J -->|displays auth status| K[User]
```

### Key Design Decisions

1. **Default to False**: The `requires_auth` field defaults to `False` to maintain backward compatibility with existing meetings and to reflect that most Zoom meetings are public.

2. **Browser-Only Authentication**: Sign-in attempts only occur during browser-based joins. Native app joins use the system's Zoom client which manages authentication independently.

3. **Graceful Degradation**: If `requires_auth=True` but no credentials are stored, the system logs a warning but continues with the join attempt. This allows flexibility and doesn't block users.

4. **No Validation on Add**: When adding a meeting with `--requires-auth`, we don't validate that credentials exist. This provides flexibility for users who may add credentials later.

## Components and Interfaces

### 1. Meeting Model Extension

**File**: `src/zoom_joiner/models.py`

The `Meeting` dataclass will be extended with a new field:

```python
@dataclass
class Meeting:
    """Represents a scheduled Zoom meeting."""
    id: str
    title: str
    start_time: datetime
    zoom_url: str
    password: str | None = None
    completed: bool = False
    permanent: bool = False
    display_name: str | None = None
    requires_auth: bool = False  # NEW FIELD
```

**Rationale**: Adding the field with a default value of `False` ensures backward compatibility. Existing code that creates Meeting objects without specifying `requires_auth` will continue to work.

### 2. MeetingStore Serialization

**File**: `src/zoom_joiner/meeting_store.py`

The `_save_to_storage()` and `_load_from_storage()` methods need to handle the new field:

**Serialization** (`_save_to_storage`):
```python
{
    'id': m.id,
    'title': m.title,
    'start_time': m.start_time.isoformat(),
    'zoom_url': m.zoom_url,
    'password': m.password,
    'completed': m.completed,
    'permanent': m.permanent,
    'display_name': m.display_name,
    'requires_auth': m.requires_auth  # NEW FIELD
}
```

**Deserialization** (`_load_from_storage`):
```python
meeting = Meeting(
    id=meeting_data.get('id'),
    title=meeting_data.get('title'),
    start_time=start_time,
    zoom_url=meeting_data.get('zoom_url'),
    password=meeting_data.get('password'),
    completed=meeting_data.get('completed', False),
    permanent=meeting_data.get('permanent', False),
    display_name=meeting_data.get('display_name'),
    requires_auth=meeting_data.get('requires_auth', False)  # NEW FIELD with default
)
```

**Backward Compatibility**: Using `.get('requires_auth', False)` ensures that existing JSON files without this field will default to `False`.

### 3. CLI Command Extension

**File**: `src/zoom_joiner/cli.py`

#### schedule add Command

Add the `--requires-auth` flag:

```python
@schedule.command('add')
@click.option('--title', required=True, help='Meeting title')
@click.option('--time', required=True, help='Start time (HH:MM for permanent, YYYY-MM-DD HH:MM for one-time)')
@click.option('--url', required=True, help='Zoom meeting URL')
@click.option('--password', help='Meeting password (optional)')
@click.option('--name', help='Display name for this meeting (overrides global config)')
@click.option('--permanent', is_flag=True, help='Make this a permanent meeting (never marked as completed)')
@click.option('--requires-auth', is_flag=True, help='Require Zoom authentication for this meeting')  # NEW FLAG
def add_meeting(title, time, url, password, name, permanent, requires_auth):  # NEW PARAMETER
    # ... existing code ...
    
    meeting = Meeting(
        id=meeting_id,
        title=title,
        start_time=start_time,
        zoom_url=url,
        password=password,
        completed=False,
        permanent=permanent,
        display_name=name,
        requires_auth=requires_auth  # NEW FIELD
    )
```

#### schedule list Command

Update the display to show authentication status:

```python
@schedule.command('list')
def list_meetings():
    # ... existing code ...
    
    for meeting in meetings:
        # ... existing status display ...
        
        click.echo(f"\n{status} {meeting.title}")
        click.echo(f"  Time: {meeting.start_time.strftime('%Y-%m-%d %H:%M')}")
        click.echo(f"  URL: {meeting.zoom_url}")
        if meeting.password:
            click.echo(f"  Password: {meeting.password}")
        if meeting.display_name:
            click.echo(f"  Display Name: {meeting.display_name}")
        
        # NEW: Display authentication requirement
        if meeting.requires_auth:
            click.echo(f"  🔐 Authentication Required")
        else:
            click.echo(f"  ○ Public (No Auth)")
        
        click.echo(f"  ID: {meeting.id}")
```

### 4. Join Logic Modification

**File**: `src/zoom_joiner/meeting_joiner.py`

The `_try_browser_join()` method needs to conditionally attempt sign-in based on `meeting.requires_auth`:

**Current Flow**:
1. Navigate to Zoom web client
2. Always check if sign-in is available and attempt it if credentials exist
3. Enter display name and join

**New Flow**:
1. Navigate to Zoom web client
2. **Check `meeting.requires_auth`**:
   - If `True` and credentials exist: Attempt sign-in
   - If `True` and no credentials: Log warning, continue without sign-in
   - If `False`: Skip sign-in entirely
3. Enter display name and join

**Implementation**:

```python
def _try_browser_join(self, meeting: Meeting) -> tuple[bool, Optional[Any]]:
    # ... existing setup code ...
    
    # Navigate to Zoom web client
    web_url = f"https://zoom.us/wc/join/{meeting_id}"
    driver.get(web_url)
    
    # NEW: Conditional sign-in based on requires_auth
    if meeting.requires_auth:
        if self.creds.has_credentials():
            print("Meeting requires authentication, attempting sign-in...")
            try:
                # ... existing sign-in logic ...
            except Exception as e:
                print(f"Warning: Sign-in failed but continuing: {e}")
        else:
            print("Warning: Meeting requires authentication but no credentials stored")
            print("Continuing without authentication...")
    else:
        print("Meeting does not require authentication, skipping sign-in")
    
    # ... rest of join logic ...
```

## Data Models

### Meeting Model

```python
@dataclass
class Meeting:
    """Represents a scheduled Zoom meeting.
    
    Attributes:
        id: Unique identifier for the meeting
        title: Meeting title/name
        start_time: Scheduled start time
        zoom_url: Zoom meeting URL
        password: Optional meeting password
        completed: Whether the meeting has been joined
        permanent: If True, meeting won't be marked as completed (for recurring meetings)
        display_name: Optional custom display name for this specific meeting (overrides global config)
        requires_auth: If True, attempt Zoom account sign-in when joining via browser
    """
    id: str
    title: str
    start_time: datetime
    zoom_url: str
    password: str | None = None
    completed: bool = False
    permanent: bool = False
    display_name: str | None = None
    requires_auth: bool = False
```

### JSON Storage Format

```json
{
  "meetings": [
    {
      "id": "meeting-abc123",
      "title": "Client Call",
      "start_time": "2026-01-20T14:00:00",
      "zoom_url": "https://zoom.us/j/555",
      "password": null,
      "completed": false,
      "permanent": true,
      "display_name": null,
      "requires_auth": true
    },
    {
      "id": "meeting-def456",
      "title": "Team Standup",
      "start_time": "2026-01-20T09:00:00",
      "zoom_url": "https://zoom.us/j/123",
      "password": null,
      "completed": false,
      "permanent": true,
      "display_name": null,
      "requires_auth": false
    }
  ]
}
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: CLI Flag Correctly Sets requires_auth Field

*For any* meeting created via the CLI `schedule add` command, when the `--requires-auth` flag is provided, the resulting Meeting object SHALL have `requires_auth=True`, and when the flag is omitted, the Meeting object SHALL have `requires_auth=False`.

**Validates: Requirements 1.1, 1.2, 1.3**

### Property 2: Serialization Round-Trip Preserves requires_auth

*For any* Meeting object with a `requires_auth` value, serializing to JSON then deserializing SHALL produce a Meeting object with the same `requires_auth` value.

**Validates: Requirements 1.4, 3.3**

### Property 3: Conditional Sign-In Based on requires_auth

*For any* meeting being joined via browser:
- When `requires_auth=True` and credentials are stored, the sign-in code path SHALL be executed
- When `requires_auth=False`, the sign-in code path SHALL NOT be executed
- When `requires_auth=True` and no credentials are stored, a warning SHALL be logged and the join SHALL continue without sign-in

**Validates: Requirements 2.1, 2.2, 2.3**

### Property 4: Display Format Shows Authentication Status

*For any* meeting displayed by the `schedule list` command:
- When `requires_auth=True`, the output SHALL contain "🔐 Authentication Required"
- When `requires_auth=False`, the output SHALL contain "○ Public (No Auth)"

**Validates: Requirements 3.1, 3.2**

## Error Handling

### Missing Credentials with requires_auth=True

**Scenario**: User adds a meeting with `--requires-auth` but has not stored credentials.

**Behavior**:
- Meeting is added successfully (no validation at add time)
- When joining, if credentials are not found:
  - Log warning: "Warning: Meeting requires authentication but no credentials stored"
  - Log info: "Continuing without authentication..."
  - Continue with join attempt (enter display name and join)

**Rationale**: This provides flexibility. Users may add meetings before setting up credentials, or they may want to join without authentication despite the flag.

### Backward Compatibility with Existing JSON

**Scenario**: User has existing `schedule.json` file without `requires_auth` field.

**Behavior**:
- When loading meetings, use `.get('requires_auth', False)` to default to `False`
- All existing meetings will be treated as not requiring authentication
- No migration needed

**Rationale**: Defaulting to `False` maintains the current behavior where sign-in is attempted opportunistically but not required.

### Invalid requires_auth Value in JSON

**Scenario**: JSON file contains non-boolean value for `requires_auth`.

**Behavior**:
- Python's type system will catch this during Meeting object creation
- Meeting validation in `__post_init__` could be extended to validate the type
- For now, rely on Python's dataclass type checking

**Rationale**: The dataclass will enforce the type annotation, and any type mismatch will raise a TypeError.

## Testing Strategy

### Dual Testing Approach

This feature will use both unit tests and property-based tests to ensure comprehensive coverage:

**Unit Tests**: Focus on specific examples, edge cases, and integration points:
- Test adding a meeting with `--requires-auth` flag
- Test adding a meeting without the flag
- Test loading meetings from JSON with and without `requires_auth` field
- Test display output for meetings with different `requires_auth` values
- Test join behavior with different combinations of `requires_auth` and credential availability

**Property-Based Tests**: Verify universal properties across all inputs:
- Property 1: CLI flag handling (generate random meeting data with/without flag)
- Property 2: Serialization round-trip (generate random Meeting objects)
- Property 3: Conditional sign-in (generate random meetings with different requires_auth values)
- Property 4: Display format (generate random meetings and verify output format)

### Property-Based Testing Configuration

**Library**: Use `hypothesis` for Python property-based testing

**Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with: `# Feature: meeting-requires-auth, Property N: [property text]`

**Example Test Structure**:

```python
from hypothesis import given, strategies as st
import pytest

# Feature: meeting-requires-auth, Property 1: CLI flag correctly sets requires_auth field
@given(
    title=st.text(min_size=1),
    time_str=st.text(min_size=1),
    url=st.text(min_size=1),
    requires_auth=st.booleans()
)
@pytest.mark.property_test
def test_cli_flag_sets_requires_auth(title, time_str, url, requires_auth):
    """Property: CLI flag correctly sets requires_auth field."""
    # Test that the CLI correctly sets requires_auth based on flag
    # This would involve invoking the CLI command and checking the result
    pass

# Feature: meeting-requires-auth, Property 2: Serialization round-trip preserves requires_auth
@given(
    meeting=st.builds(Meeting, requires_auth=st.booleans())
)
@pytest.mark.property_test
def test_serialization_roundtrip(meeting):
    """Property: Serialization round-trip preserves requires_auth."""
    # Serialize to JSON
    serialized = meeting_to_json(meeting)
    # Deserialize back
    deserialized = json_to_meeting(serialized)
    # Check requires_auth is preserved
    assert deserialized.requires_auth == meeting.requires_auth
```

### Test Coverage Goals

- 100% coverage of new code (requires_auth field handling)
- All four correctness properties implemented as property-based tests
- Unit tests for edge cases (missing credentials, backward compatibility)
- Integration test for end-to-end flow (add meeting with flag → join → verify behavior)

