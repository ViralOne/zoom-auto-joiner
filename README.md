# Zoom Meeting Auto-Joiner

Automatically join scheduled Zoom meetings at the right time without manual intervention.

## Features

- 📅 Load meeting schedules from JSON, CSV, or ICS calendar files
- 🔐 Secure credential storage using system keychain
- ⚙️ Configurable display name, audio/video settings, and join timing
- 🤖 Automatic meeting joining via native Zoom client or browser fallback
- 📊 Background monitoring service with logging
- 💻 Simple command-line interface
- ⏱️ Automatic meeting end detection and duration tracking
- 📜 Meeting history with join/leave times and durations
- 🔄 Automatic reset of permanent meetings for next occurrence

## Installation

### Install from source

```bash
# Clone the repository
git clone https://github.com/ViralOne/zoom-auto-joiner
cd zoom-auto-joiner

# Install the package
pip install -e .

# For development (includes testing dependencies)
pip install -e ".[dev]"
```

## Quick Start

### 1. Configure your settings

```bash
# Set your display name for meetings
zoom-joiner config set-name "Your Name"

# Configure audio (muted by default)
zoom-joiner config set-audio muted

# Configure video (off by default)
zoom-joiner config set-video off

# Set how many minutes before meeting to join (default: 2)
zoom-joiner config set-advance 2

# Set join method (default: auto)
# Options: auto (try app, fallback to browser), app (app only), browser (browser only)
zoom-joiner config set-method auto
```

### 2. Store your Zoom credentials (optional, but recommended)

Credentials are used to automatically sign into Zoom when joining meetings via browser. This is helpful for:
- Meetings that require you to be logged into a Zoom account
- Avoiding manual sign-in prompts
- Accessing meetings restricted to authenticated users

```bash
zoom-joiner creds set
# You'll be prompted to enter your email and password
```

**Note:** Credentials are stored securely in your system's keychain (macOS Keychain, Windows Credential Manager, or Linux Secret Service). They are only used when joining meetings via browser automation and a sign-in is required.

### 3. Add your meetings

```bash
# Add a recurring daily meeting (only needs time!)
zoom-joiner schedule add \
  --title "Daily Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123456789" \
  --password "abc123" \
  --permanent

# Or add a one-time meeting (needs full date)
zoom-joiner schedule add \
  --title "Team Review" \
  --time "2026-01-20 14:00" \
  --url "https://zoom.us/j/987654321"

# Add a meeting with a custom display name (overrides global config)
zoom-joiner schedule add \
  --title "Client Call" \
  --time "14:00" \
  --url "https://zoom.us/j/555555555" \
  --name "John Smith" \
  --permanent
```

### 4. Start the monitoring service OR join a meeting immediately

```bash
# Option 1: Start automatic monitoring
zoom-joiner start

# Option 2: Join a specific meeting right now
zoom-joiner join "Daily Standup"

# Check status
zoom-joiner status

# View logs
zoom-joiner logs

# Stop monitoring
zoom-joiner stop
```

## Schedule File Formats

### JSON Format

```json
{
  "meetings": [
    {
      "id": "meeting-1",
      "title": "Team Standup",
      "start_time": "2026-01-20T09:00:00",
      "zoom_url": "https://zoom.us/j/123456789?pwd=abc123",
      "password": "abc123"
    },
    {
      "id": "meeting-2",
      "title": "Client Call",
      "start_time": "2026-01-20T14:00:00",
      "zoom_url": "https://zoom.us/j/555555555",
      "display_name": "John Smith"
    }
  ]
}
```

Note: The `display_name` field is optional and overrides the global display name for that specific meeting.

### CSV Format

```csv
title,start_time,zoom_url,password
Team Standup,2026-01-20 09:00:00,https://zoom.us/j/123456789,abc123
Project Review,2026-01-20 14:00:00,https://zoom.us/j/987654321,xyz789
```

### ICS Calendar Format

Standard ICS calendar files are supported. The tool will extract Zoom meeting URLs from calendar entries.

Example ICS file:
```ics
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//My Calendar//EN
BEGIN:VEVENT
UID:meeting-1@example.com
DTSTAMP:20260120T080000Z
DTSTART:20260120T090000Z
SUMMARY:Team Standup
DESCRIPTION:Join Zoom Meeting\nhttps://zoom.us/j/123456789?pwd=abc123
LOCATION:https://zoom.us/j/123456789?pwd=abc123
END:VEVENT
END:VCALENDAR
```

The parser will extract Zoom URLs from the `DESCRIPTION` or `LOCATION` fields.

## How It Works

1. **Schedule Loading**: Load your meeting schedule from a file or add meetings manually
2. **Background Monitoring**: The service checks every 30 seconds for upcoming meetings
3. **Automatic Joining**: When a meeting is within the configured advance time (default 2 minutes), the tool automatically launches Zoom
4. **Join Method**: Respects your configured preference:
   - **auto** (default): Tries native Zoom client first, falls back to browser if needed
   - **app**: Only uses the native Zoom desktop application
   - **browser**: Only uses browser automation (Selenium)
5. **Meeting End Detection**: Monitors active meetings and detects when they end
6. **Duration Tracking**: Records join time, end time, and duration for each meeting
7. **Automatic Cleanup**: Closes browser windows and resets permanent meetings when they end
8. **Completion Tracking**: Marks meetings as completed to prevent duplicate joins

## Configuration Files

All configuration and data files are stored in `~/.zoom-joiner/`:

- `config.json` - User preferences and settings
- `schedule.json` - Stored meeting schedule
- `meeting_history.json` - Meeting history with join/end times and durations
- `logs.txt` - Join attempt logs and errors

## Frequently Asked Questions

### Can I use this without storing my Zoom credentials?

Yes! Credentials are optional. They are only used when:
- Joining meetings via browser automation (not needed for native Zoom app)
- The meeting requires you to be signed into a Zoom account
- Zoom prompts for authentication

If you don't store credentials:
- Native Zoom app joins will work normally (Zoom app handles authentication)
- Browser joins will work for public meetings
- You may need to manually sign in for meetings requiring authentication

To store credentials for automatic sign-in:
```bash
zoom-joiner creds set
```

### How do I stop the service from running?

Use `zoom-joiner stop` to stop the monitoring service at any time.

### Can I join meetings earlier than 2 minutes before start time?

Yes, use `zoom-joiner config set-advance <minutes>` to set a different advance join time. For example, `zoom-joiner config set-advance 5` will join meetings 5 minutes early.

### What happens if I have overlapping meetings?

The tool will join the first scheduled meeting and mark it as completed. You'll need to manually join any overlapping meetings.

### Does this work on all operating systems?

Yes, the tool is designed to work on macOS, Linux, and Windows. Platform-specific features:

- **macOS**: Uses macOS Keychain for credential storage, `open` command for launching Zoom
- **Linux**: Uses GNOME Keyring or KWallet for credentials, `xdg-open` for launching Zoom
- **Windows**: Uses Windows Credential Manager (requires `pywin32` package, installed automatically), `start` command for launching Zoom

The package automatically installs platform-specific dependencies during installation.

### Can I run this as a system service?

Yes, you can set up the tool to run as a system service using systemd (Linux), launchd (macOS), or Task Scheduler (Windows). The tool provides `zoom-joiner start` which runs in the foreground, suitable for service managers.

### How do I update my meeting schedule?

You can reload a schedule file with `zoom-joiner schedule load <file>` or add individual meetings with `zoom-joiner schedule add`. To remove old meetings, use `zoom-joiner schedule clear-past`.

### Can I have a recurring meeting that I can join daily?

Yes! Use the `--permanent` flag and just specify the time (no date needed):

```bash
zoom-joiner schedule add \
  --title "Daily Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123456789" \
  --password "abc123" \
  --permanent
```

Permanent meetings are never marked as completed, so you can join them repeatedly. They'll show up with a ♾️ symbol in the meeting list. You only need to specify the hour and minute - the tool automatically handles the date!

### Can I use a different display name for specific meetings?

Yes! Use the `--name` option when adding a meeting to override the global display name for that specific meeting:

```bash
# Use a different name for client calls
zoom-joiner schedule add \
  --title "Client Call" \
  --time "14:00" \
  --url "https://zoom.us/j/555555555" \
  --name "John Smith" \
  --permanent
```

If you don't specify `--name`, the meeting will use the global display name from your config (`zoom-joiner config set-name "Your Name"`). This is useful when you need to join meetings with different professional identities or client-facing names.

### How do stored credentials work?

Stored credentials are used for automatic authentication when joining meetings via browser:

**When credentials are used:**
- Browser automation detects a sign-in prompt
- Automatically enters your email and password
- Signs you into Zoom before joining the meeting

**When credentials are NOT needed:**
- Native Zoom app joins (app handles its own authentication)
- Public meetings that don't require sign-in
- When you're already signed into Zoom in your browser

**Security:**
- Credentials are stored in your system's secure keychain
- macOS: Keychain Access
- Windows: Credential Manager
- Linux: GNOME Keyring or KWallet

**To manage credentials:**
```bash
zoom-joiner creds set      # Store credentials
zoom-joiner creds status   # Check if stored
zoom-joiner creds remove   # Delete credentials
```

### Can I join a meeting immediately without waiting?

Yes! Use the `join` command with the meeting name:

```bash
# Join a specific meeting right now
zoom-joiner join "Team Standup"

# List available meetings
zoom-joiner join
```

The tool will find the meeting by name (case-insensitive partial match) and join it immediately.

### Can I force the tool to only use the browser or only use the app?

Yes! Use `zoom-joiner config set-method <method>` where method is:
- `auto` - Try native app first, fall back to browser (default)
- `app` - Only use the native Zoom desktop application
- `browser` - Only use browser automation

For example: `zoom-joiner config set-method app` will only use the Zoom desktop client.

### Where are the logs stored?

Logs are stored in `~/.zoom-joiner/logs.txt`. You can view recent logs with `zoom-joiner logs` or open the file directly.

### How do I view my meeting history?

Use the `zoom-joiner history` command to view your meeting history. By default, it shows the last 7 days:

```bash
# View last 7 days (default)
zoom-joiner history

# View last 30 days
zoom-joiner history --days 30

# View history for a specific meeting
zoom-joiner history --meeting "Daily Standup"
```

The history includes join time, end time, duration, and join method for each meeting.

### How long does the tool track meeting duration?

The tool automatically detects when you leave a meeting and records the duration. It monitors:
- **Native client meetings**: Tracks the Zoom process to detect when it closes
- **Browser meetings**: Monitors the browser session to detect when you leave

Meeting history is stored in `~/.zoom-joiner/meeting_history.json`.

### What happens to permanent meetings after they end?

Permanent meetings are automatically reset after they end. The tool:
1. Detects when the meeting ends
2. Records the meeting in history
3. Updates the meeting's start time to the next occurrence (tomorrow at the same time)
4. Resets the completed status so you can join again

This means you only need to add a permanent meeting once, and it will be available every day!

### Does meeting end detection work for all join methods?

Yes! The tool detects meeting ends for both:
- **Native Zoom client**: Monitors the Zoom process
- **Browser sessions**: Monitors the browser window

The detection happens automatically in the background while the monitoring service is running.

## Troubleshooting

### Zoom client not launching

**Problem**: The Zoom desktop client doesn't open when a meeting should start.

**Solutions**:
- Ensure the Zoom desktop client is installed from [zoom.us](https://zoom.us/download)
- Check that Zoom is set as the default handler for `zoommtg://` URLs
- Try the browser fallback by ensuring Chrome or Firefox is installed
- Check logs for specific errors: `zoom-joiner logs`

### Credentials not working

**Problem**: Authentication fails or credentials are not found.

**Solutions**:
- Verify credentials are correct: `zoom-joiner creds set`
- Check system keychain permissions
- On macOS, grant keychain access when prompted in System Preferences
- On Linux, ensure `gnome-keyring` or `kwallet` is installed
- On Windows, ensure `pywin32` is installed: `pip install pywin32>=305`
- On Windows, credentials are stored in Windows Credential Manager - you can verify them there
- Try removing and re-adding credentials: `zoom-joiner creds remove` then `zoom-joiner creds set`

### Meetings not joining automatically

**Problem**: The service is running but meetings aren't being joined.

**Solutions**:
- Check service status: `zoom-joiner status`
- View logs for errors: `zoom-joiner logs`
- Verify meeting times are in the future: `zoom-joiner schedule list`
- Ensure advance join time is appropriate: `zoom-joiner config set-advance 2`
- Check that meetings aren't already marked as completed
- Verify the system time is correct

### Schedule file not loading

**Problem**: Error when loading a schedule file.

**Solutions**:
- Verify the file format matches one of the supported formats (JSON, CSV, ICS)
- Check that all required fields are present (title, start_time, zoom_url)
- Ensure date/time format is correct: `YYYY-MM-DD HH:MM:SS` or ISO 8601
- Validate JSON syntax using a JSON validator
- Check file permissions and path

### Permission errors

**Problem**: Cannot write to configuration directory.

**Solutions**:
- Ensure `~/.zoom-joiner/` directory exists and is writable
- Check file permissions: `ls -la ~/.zoom-joiner/`
- On Unix systems, ensure the directory is owned by your user
- Try creating the directory manually: `mkdir -p ~/.zoom-joiner`

### Meeting end detection not working

**Problem**: Meetings are joined but end detection doesn't work, or history is not recorded.

**Solutions**:
- Ensure the monitoring service is running: `zoom-joiner status`
- Check that `psutil` is installed: `pip install psutil>=5.9.0`
- Verify meeting history file is writable: `~/.zoom-joiner/meeting_history.json`
- Check logs for process monitoring errors: `zoom-joiner logs`
- For native client: Ensure Zoom process is visible to the system
- For browser sessions: Ensure browser window stays open during the meeting

### Process monitoring consuming too much CPU

**Problem**: High CPU usage from the monitoring service.

**Solutions**:
- This is unusual - the monitor checks every 5 seconds and should use <1% CPU
- Check for multiple instances running: `ps aux | grep zoom-joiner`
- Stop and restart the service: `zoom-joiner stop && zoom-joiner start`
- Check logs for errors that might cause rapid retries: `zoom-joiner logs`
- Report the issue with logs if problem persists

### Meeting history not showing recent meetings

**Problem**: History command doesn't show meetings you just attended.

**Solutions**:
- Ensure the monitoring service was running when you joined: `zoom-joiner status`
- Check that the meeting ended properly (you left the meeting, not just minimized it)
- Verify history file exists and is readable: `cat ~/.zoom-joiner/meeting_history.json`
- For native client: Ensure you fully quit Zoom after the meeting
- For browser: Ensure you clicked "Leave Meeting" rather than just closing the tab
- Check logs for any errors during meeting end detection: `zoom-joiner logs`

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run all tests
pytest

# Run with coverage
pytest --cov=zoom_joiner --cov-report=html

# Run property-based tests
pytest -k property
```

## License

MIT License - See LICENSE file for details
