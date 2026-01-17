# Join Method Configuration Feature

## Overview

The Zoom Meeting Auto-Joiner now supports configuring your preferred method for joining meetings. You can choose between:

- **auto** (default): Try native Zoom app first, fall back to browser if it fails
- **app**: Only use the native Zoom desktop application
- **browser**: Only use browser automation (Selenium)

## Usage

### Set Join Method

```bash
# Use auto mode (default) - tries app first, falls back to browser
zoom-joiner config set-method auto

# Use only the native Zoom app
zoom-joiner config set-method app

# Use only browser automation
zoom-joiner config set-method browser
```

### View Current Configuration

```bash
zoom-joiner config show
```

This will display all your settings including the join method:

```
Current Configuration:
  Display Name: Your Name
  Audio: muted
  Video: off
  Advance Join: 2 minutes
  Join Method: auto
  Auto Start: disabled
```

## When to Use Each Method

### Auto (Recommended)
- **Best for**: Most users
- **Behavior**: Tries the native Zoom client first for best performance, automatically falls back to browser if the app isn't available or fails
- **Pros**: Most reliable, works in all scenarios
- **Cons**: None

### App Only
- **Best for**: Users who always have Zoom installed and want to ensure they use the native client
- **Behavior**: Only launches the Zoom desktop application
- **Pros**: Fastest, best performance, native Zoom features
- **Cons**: Will fail if Zoom app isn't installed or can't launch

### Browser Only
- **Best for**: Users without Zoom installed, or in environments where the Zoom app can't be used
- **Behavior**: Only uses Selenium browser automation to join via web
- **Pros**: Works without Zoom app installed
- **Cons**: Slower, requires Chrome/Firefox, limited features compared to native app

## Technical Details

### Configuration Storage

The join method preference is stored in `~/.zoom-joiner/config.json`:

```json
{
  "display_name": "Your Name",
  "audio_muted": true,
  "video_enabled": false,
  "advance_join_minutes": 2,
  "auto_start": false,
  "join_method": "auto"
}
```

### Implementation

The `MeetingJoiner` class respects the configured join method:

- **auto**: Calls `_try_native_client()` first, then `_try_browser_join()` if that fails
- **app**: Only calls `_try_native_client()`
- **browser**: Only calls `_try_browser_join()`

## Examples

### Example 1: Force Browser Mode for Testing

```bash
# Set to browser-only mode
zoom-joiner config set-method browser

# Add a test meeting (one-time, needs full date)
zoom-joiner schedule add \
  --title "Test Meeting" \
  --time "2026-01-20 14:00" \
  --url "https://zoom.us/j/123456789"

# Start monitoring
zoom-joiner start
```

### Example 2: App-Only for Production with Recurring Meetings

```bash
# Set to app-only mode for reliability
zoom-joiner config set-method app

# Add a permanent daily meeting (only needs time!)
zoom-joiner schedule add \
  --title "Daily Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123456789" \
  --password "abc123" \
  --permanent

# Start monitoring
zoom-joiner start
```

### Example 3: Auto Mode (Default)

```bash
# Set to auto mode (or just leave as default)
zoom-joiner config set-method auto

# Add a recurring meeting with just the time
zoom-joiner schedule add \
  --title "Team Sync" \
  --time "14:30" \
  --url "https://zoom.us/j/987654321" \
  --permanent

# This will try the app first, fall back to browser if needed
zoom-joiner start
```

## Troubleshooting

### App mode fails

If you set `join_method` to `app` and meetings aren't joining:

1. Verify Zoom is installed: Check if the Zoom desktop client is installed
2. Check logs: `zoom-joiner logs` to see error messages
3. Try auto mode: `zoom-joiner config set-method auto` to enable browser fallback

### Browser mode is slow

If browser mode is too slow:

1. Install Zoom desktop client
2. Switch to app mode: `zoom-joiner config set-method app`
3. Or use auto mode for best of both worlds

## FAQ

**Q: What's the default join method?**  
A: `auto` - it tries the native app first, then falls back to browser.

**Q: Can I change the join method while the service is running?**  
A: Yes, but you'll need to restart the service for the change to take effect:
```bash
zoom-joiner stop
zoom-joiner config set-method app
zoom-joiner start
```

**Q: Which method is fastest?**  
A: The native Zoom app (`app` mode) is fastest, followed by `auto` (which tries app first), then `browser` mode.

**Q: Which method is most reliable?**  
A: `auto` mode is most reliable because it has a fallback option.
