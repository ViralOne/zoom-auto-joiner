# Design Document: Zoom Meeting Auto-Joiner

## Overview

The Zoom Meeting Auto-Joiner is a Python-based automation tool that monitors a meeting schedule and automatically launches Zoom meetings at the appropriate times. The system uses the Zoom URL scheme protocol (`zoommtg://`) to launch the native Zoom client, combined with browser automation (Selenium) as a fallback for web-based joining when needed.

The tool operates as a background service that continuously monitors scheduled meetings and triggers the join process at the configured time before each meeting starts. It handles credential management securely using the system keychain and provides a command-line interface for configuration and monitoring.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    CLI[CLI Interface] --> Scheduler[Meeting Scheduler]
    CLI --> Config[Configuration Manager]
    CLI --> Creds[Credential Manager]
    
    Scheduler --> Monitor[Meeting Monitor]
    Monitor --> Timer[Time Checker]
    Monitor --> Store[Meeting Store]
    
    Monitor --> Joiner[Meeting Joiner]
    Joiner --> Native[Native Client Launcher]
    Joiner --> Browser[Browser Automation]
    
    Config --> Storage[(Config File)]
    Creds --> Keychain[(System Keychain)]
    Store --> Schedule[(Schedule File)]
    
    Native --> Zoom[Zoom Client]
    Browser --> Selenium[Selenium WebDriver]
    Selenium --> ZoomWeb[Zoom Web Client]
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Monitor
    participant Joiner
    participant Zoom
    
    User->>CLI: Load schedule
    CLI->>Monitor: Start monitoring
    
    loop Every 30 seconds
        Monitor->>Monitor: Check current time
        Monitor->>Monitor: Find upcoming meetings
    end
    
    Monitor->>Joiner: Join meeting (2 min before)
    Joiner->>Zoom: Launch with URL scheme
    alt Native client available
        Zoom-->>Joiner: Meeting joined
    else Native client fails
        Joiner->>Joiner: Fallback to browser
        Joiner->>Zoom: Join via web
    end
    
    Joiner->>Monitor: Log join result
    Monitor->>User: Notify success/failure
```

## Components and Interfaces

### 1. Configuration Manager

**Responsibility**: Manages user preferences and system configuration.

**Interface**:
```python
class ConfigManager:
    def load_config() -> Config
    def save_config(config: Config) -> None
    def get_display_name() -> str
    def set_display_name(name: str) -> None
    def get_audio_default() -> bool
    def set_audio_default(muted: bool) -> None
    def get_video_default() -> bool
    def set_video_default(enabled: bool) -> None
    def get_advance_join_minutes() -> int
    def set_advance_join_minutes(minutes: int) -> None
```

**Configuration Schema**:
```python
@dataclass
class Config:
    display_name: str
    audio_muted: bool = True
    video_enabled: bool = False
    advance_join_minutes: int = 2
    auto_start: bool = False
```

### 2. Credential Manager

**Responsibility**: Securely stores and retrieves Zoom credentials using system keychain.

**Interface**:
```python
class CredentialManager:
    def store_credentials(email: str, password: str) -> None
    def get_credentials() -> tuple[str, str] | None
    def delete_credentials() -> None
    def has_credentials() -> bool
```

**Implementation Notes**:
- Uses `keyring` library for cross-platform keychain access
- Credentials stored under service name "zoom-auto-joiner"
- Email stored as username, password stored securely

### 3. Meeting Store

**Responsibility**: Manages the schedule of meetings to be joined.

**Interface**:
```python
class MeetingStore:
    def load_schedule(file_path: str) -> None
    def add_meeting(meeting: Meeting) -> None
    def get_upcoming_meetings(within_minutes: int) -> list[Meeting]
    def mark_completed(meeting_id: str) -> None
    def get_all_meetings() -> list[Meeting]
    def clear_past_meetings() -> None
```

**Meeting Schema**:
```python
@dataclass
class Meeting:
    id: str
    title: str
    start_time: datetime
    zoom_url: str
    password: str | None = None
    completed: bool = False
```

**Supported Schedule Formats**:
- **JSON**: Array of meeting objects
- **CSV**: Columns for title, start_time, zoom_url, password
- **ICS**: Standard calendar format (parsed for Zoom links)

### 4. Meeting Monitor

**Responsibility**: Continuously monitors the schedule and triggers meeting joins.

**Interface**:
```python
class MeetingMonitor:
    def __init__(self, store: MeetingStore, joiner: MeetingJoiner, config: Config)
    def start() -> None
    def stop() -> None
    def is_running() -> bool
    def get_status() -> MonitorStatus
```

**Monitoring Logic**:
- Runs in a separate thread/process
- Checks schedule every 30 seconds
- Triggers join when meeting is within configured advance time
- Prevents duplicate joins using meeting completion tracking

### 5. Meeting Joiner

**Responsibility**: Handles the actual process of joining Zoom meetings.

**Interface**:
```python
class MeetingJoiner:
    def __init__(self, config: Config, creds: CredentialManager)
    def join_meeting(meeting: Meeting) -> JoinResult
    def _try_native_client(meeting: Meeting) -> bool
    def _try_browser_join(meeting: Meeting) -> bool
```

**Join Strategy**:
1. **Primary**: Use Zoom URL scheme (`zoommtg://`) to launch native client
2. **Fallback**: Use Selenium to automate web-based joining

**URL Scheme Format**:
```
zoommtg://zoom.us/join?confno={meeting_id}&pwd={password}&uname={display_name}
```

**Browser Automation Steps**:
1. Launch Chrome/Firefox with Selenium
2. Navigate to Zoom web client URL
3. Enter meeting ID and password
4. Click "Join from Browser"
5. Enter display name
6. Configure audio/video settings
7. Join meeting

### 6. CLI Interface

**Responsibility**: Provides command-line interface for user interaction.

**Commands**:
```bash
# Configuration
zoom-joiner config set-name "John Doe"
zoom-joiner config set-audio muted
zoom-joiner config set-video off
zoom-joiner config set-advance 2

# Credentials
zoom-joiner creds set
zoom-joiner creds remove

# Schedule management
zoom-joiner schedule load meetings.json
zoom-joiner schedule add --title "Team Standup" --time "2026-01-20 09:00" --url "https://zoom.us/j/123456789"
zoom-joiner schedule list
zoom-joiner schedule clear-past

# Monitoring
zoom-joiner start
zoom-joiner stop
zoom-joiner status
zoom-joiner logs

# System service
zoom-joiner install-service
zoom-joiner uninstall-service
```

## Data Models

### Configuration File (`~/.zoom-joiner/config.json`)

```json
{
  "display_name": "John Doe",
  "audio_muted": true,
  "video_enabled": false,
  "advance_join_minutes": 2,
  "auto_start": false
}
```

### Schedule File (`~/.zoom-joiner/schedule.json`)

```json
{
  "meetings": [
    {
      "id": "meeting-1",
      "title": "Team Standup",
      "start_time": "2026-01-20T09:00:00",
      "zoom_url": "https://zoom.us/j/123456789?pwd=abc123",
      "password": "abc123",
      "completed": false
    }
  ]
}
```

### Log File (`~/.zoom-joiner/logs.txt`)

```
2026-01-20 08:58:00 - INFO - Monitor started
2026-01-20 08:58:00 - INFO - Loaded 3 meetings from schedule
2026-01-20 08:58:30 - INFO - Checking schedule (3 meetings pending)
2026-01-20 09:00:00 - INFO - Joining meeting: Team Standup
2026-01-20 09:00:01 - SUCCESS - Meeting joined via native client
2026-01-20 09:00:01 - INFO - Marked meeting-1 as completed
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*


### Property 1: Schedule Format Parsing
*For any* valid meeting schedule in JSON, CSV, or ICS format, parsing the schedule should successfully extract all meeting information without data loss.
**Validates: Requirements 1.1, 1.2**

### Property 2: Meeting Validation
*For any* meeting entry, validation should correctly accept entries with both time and Zoom link, and reject entries missing either field.
**Validates: Requirements 1.3**

### Property 3: Schedule Storage Round-Trip
*For any* valid meeting schedule, loading and then retrieving the schedule should produce an equivalent schedule with all meetings preserved.
**Validates: Requirements 1.4**

### Property 4: Multiple Meetings Per Day
*For any* schedule containing multiple meetings on the same day, all meetings should be stored and retrievable without loss.
**Validates: Requirements 1.5**

### Property 5: Meeting Trigger Detection
*For any* set of meetings at various times relative to the current time, the system should correctly identify which meetings fall within the configured advance join window.
**Validates: Requirements 2.2**

### Property 6: Completion Tracking
*For any* meeting marked as completed, subsequent checks should not attempt to join that meeting again.
**Validates: Requirements 2.4**

### Property 7: Password Extraction
*For any* Zoom URL containing an embedded password parameter, the system should correctly extract the password value.
**Validates: Requirements 3.3**

### Property 8: Join Event Logging
*For any* meeting join attempt, a log entry should be created with a timestamp and meeting identifier.
**Validates: Requirements 3.5**

### Property 9: Configuration Persistence
*For any* valid configuration values (display name, audio settings, video settings, advance time), saving and then loading the configuration should produce equivalent values.
**Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5**

### Property 10: Credential Round-Trip
*For any* valid email and password pair, storing credentials and then retrieving them should produce the original values.
**Validates: Requirements 5.1, 5.4, 5.5**

### Property 11: Credential Encryption
*For any* stored credentials, the persisted form in the keychain should not contain plaintext password values.
**Validates: Requirements 5.2, 5.3**

### Property 12: Invalid Link Error Handling
*For any* invalid or malformed Zoom URL, attempting to join should log an error without crashing the system.
**Validates: Requirements 6.2**

### Property 13: Error Resilience
*For any* error during a meeting join attempt, the monitoring service should continue running and process subsequent meetings.
**Validates: Requirements 6.5**

### Property 14: Schedule Display Completeness
*For any* schedule with meetings, displaying the schedule should include all meeting titles, times, and URLs.
**Validates: Requirements 7.2**

### Property 15: Service State Management
*For any* sequence of start and stop commands, the service status should accurately reflect the current running state.
**Validates: Requirements 7.3, 7.4**

### Property 16: Log Display Completeness
*For any* join attempt, the displayed logs should contain the meeting identifier, timestamp, and outcome.
**Validates: Requirements 7.5**

### Property 17: Graceful Shutdown State Preservation
*For any* system state at shutdown time, restarting the system should restore the schedule and configuration without loss.
**Validates: Requirements 8.5**

## Error Handling

### Error Categories

**1. Configuration Errors**
- Missing or invalid configuration file
- Invalid configuration values (e.g., negative advance time)
- **Handling**: Use default values, log warning, prompt user to fix

**2. Credential Errors**
- Missing credentials
- Invalid credential format
- Keychain access denied
- **Handling**: Prompt user for credentials, provide clear error messages

**3. Schedule Errors**
- Invalid schedule file format
- Missing required fields in meeting entries
- Unparseable date/time values
- **Handling**: Skip invalid entries, log errors, continue with valid entries

**4. Meeting Join Errors**
- Zoom client not installed
- Invalid meeting URL
- Network connectivity issues
- Meeting expired or invalid
- **Handling**: Log error, notify user, continue monitoring other meetings

**5. System Errors**
- File system permission errors
- Insufficient system resources
- Unexpected exceptions
- **Handling**: Log error with stack trace, attempt graceful degradation

### Error Recovery Strategies

**Retry Logic**:
- Meeting join failures: Retry once after 30 seconds
- Network errors: Retry with exponential backoff (30s, 60s, 120s)
- File I/O errors: Retry up to 3 times

**Fallback Mechanisms**:
- Native client fails → Browser automation
- Keychain unavailable → Prompt for credentials each time
- Schedule file corrupted → Use last known good schedule

**User Notification**:
- Critical errors: System notification + log entry
- Warnings: Log entry only
- Info: Log entry only (verbose mode)

## Testing Strategy

### Unit Testing

Unit tests will verify specific examples and edge cases for individual components:

**Configuration Manager**:
- Test loading valid configuration files
- Test handling missing configuration files (use defaults)
- Test invalid configuration values (negative numbers, empty strings)
- Test configuration file write permissions

**Credential Manager**:
- Test storing and retrieving credentials
- Test handling missing credentials
- Test credential deletion
- Test keychain access errors

**Meeting Store**:
- Test parsing JSON schedule files
- Test parsing CSV schedule files
- Test parsing ICS calendar files
- Test handling invalid schedule formats
- Test adding individual meetings
- Test retrieving upcoming meetings
- Test marking meetings as completed

**Meeting Joiner**:
- Test URL scheme generation
- Test password extraction from URLs
- Test handling URLs without passwords
- Test browser automation fallback

**Meeting Monitor**:
- Test identifying meetings within join window
- Test skipping completed meetings
- Test handling empty schedules

### Property-Based Testing

Property-based tests will verify universal properties across all inputs using a minimum of 100 iterations per test:

**Testing Framework**: Use `hypothesis` library for Python property-based testing

**Test Configuration**:
- Minimum 100 iterations per property test
- Each test tagged with: `Feature: zoom-meeting-auto-joiner, Property {N}: {property_text}`
- Use custom generators for domain-specific types (Meeting, Config, Zoom URLs)

**Property Test Coverage**:
- Each correctness property (1-17) will have a corresponding property-based test
- Tests will generate random valid inputs to verify properties hold universally
- Edge cases (empty strings, boundary values, special characters) will be included in generators

**Custom Generators**:
- `meeting_generator`: Generates valid Meeting objects with random times and URLs
- `config_generator`: Generates valid Config objects with random settings
- `zoom_url_generator`: Generates valid Zoom URLs with/without passwords
- `schedule_generator`: Generates valid schedules in JSON/CSV/ICS formats

### Integration Testing

Integration tests will verify end-to-end workflows:

**Test Scenarios**:
1. Load schedule → Start monitor → Verify meeting joined at correct time
2. Configure settings → Restart system → Verify settings persisted
3. Store credentials → Join meeting → Verify credentials used
4. Trigger error → Verify system continues monitoring
5. Multiple meetings → Verify all joined in correct order

### Testing Approach

- **Unit tests** focus on specific examples, edge cases, and error conditions for individual functions
- **Property tests** verify universal properties hold across all inputs through randomization
- Together they provide comprehensive coverage: unit tests catch concrete bugs, property tests verify general correctness
- Both types of tests are valuable and complement each other
