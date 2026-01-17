# Meeting End Detection Feature

## Overview

The Zoom Meeting Auto-Joiner now automatically detects when meetings end, tracks meeting duration, maintains a history of completed meetings, and automatically resets permanent/recurring meetings for the next day.

## How It Works

### 1. Meeting End Detection

When you join a meeting, the tool now monitors it in the background:

**For Native Zoom Client:**
- Tracks the Zoom process ID
- Detects when the Zoom window closes or process ends
- Typically detects within 5 seconds of leaving

**For Browser Sessions:**
- Keeps the browser driver reference
- Monitors the browser session
- Automatically closes the browser when meeting ends

### 2. Meeting Duration Tracking

Every meeting is tracked from join to end:
- Records exact join time
- Records exact end time
- Calculates duration in minutes
- Logs all information for your records

### 3. Meeting History

All completed meetings are stored in a history log:
- Location: `~/.zoom-joiner/meeting_history.json`
- Includes: title, join time, end time, duration, join method
- Persisted immediately when meeting ends
- Queryable via CLI command

### 4. Permanent Meeting Reset

For meetings marked as `--permanent`:
- When the meeting ends, it's automatically reset
- Start time updated to tomorrow at the same time
- Completed status reset to `false`
- Ready to join again the next day

## Usage

### View Meeting History

```bash
# View last 7 days (default)
zoom-joiner history

# View last 30 days
zoom-joiner history --days 30

# Filter by meeting title
zoom-joiner history --meeting "Standup"

# Combine filters
zoom-joiner history --days 14 --meeting "Team"
```

### Example Output

```
Meeting History (Last 7 Days):
────────────────────────────────────────────────────────────────────────────────

Daily Standup
  Joined:   2026-01-17 09:00:15 (native)
  Left:     2026-01-17 09:15:23
  Duration: 15.1 minutes

Team Review
  Joined:   2026-01-16 14:00:05 (browser)
  Left:     2026-01-16 15:30:42
  Duration: 90.6 minutes

Project Sync
  Joined:   2026-01-15 10:00:00 (native)
  Left:     2026-01-15 10:45:18
  Duration: 45.3 minutes

Total: 3 meeting(s)
```

## Permanent Meeting Workflow

Here's how permanent meetings work with end detection:

```bash
# 1. Add a permanent daily meeting
zoom-joiner schedule add \
  --title "Daily Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123456789" \
  --permanent

# 2. Start monitoring
zoom-joiner start

# 3. At 09:00, the tool joins automatically
# 4. You attend the meeting
# 5. When you leave, the tool detects the end
# 6. Meeting is automatically reset for tomorrow at 09:00
# 7. Tomorrow, repeat from step 3!
```

## Technical Details

### Process Monitoring

The `ProcessMonitor` runs in a background thread:
- Checks meeting status every 5 seconds
- Uses `psutil` library for cross-platform process checking
- Handles multiple concurrent meetings independently
- Invokes callbacks when meetings end

### Meeting History Storage

History is stored in JSON format:

```json
{
  "entries": [
    {
      "meeting_id": "meeting-abc123",
      "title": "Daily Standup",
      "join_time": "2026-01-17T09:00:15",
      "end_time": "2026-01-17T09:15:23",
      "duration_minutes": 15.1,
      "join_method": "native",
      "end_reason": "normal"
    }
  ]
}
```

### End Reasons

Meetings can end for different reasons:
- `normal` - User left meeting normally
- `crash` - Process crashed or terminated unexpectedly
- `timeout` - Session timed out
- `unknown` - Could not determine reason

## Benefits

### Time Tracking
- See exactly how long you spent in each meeting
- Review your meeting history
- Track time for billing or reporting

### Automatic Cleanup
- Browser windows automatically close when meetings end
- No lingering browser tabs
- Clean system state

### Permanent Meeting Convenience
- Set up once, works forever
- No need to re-add daily meetings
- Automatically ready for next occurrence

### Multiple Meeting Support
- Track multiple overlapping meetings independently
- Each meeting monitored separately
- No interference between meetings

## Troubleshooting

### Meeting end not detected

**Problem**: Meeting ended but tool didn't detect it.

**Solutions:**
- Check logs: `zoom-joiner logs`
- Verify psutil is installed: `pip list | grep psutil`
- For native client: Ensure Zoom process actually ended
- For browser: Check if browser window is still open

### History not showing meetings

**Problem**: No history entries appear.

**Solutions:**
- Check history file exists: `ls ~/.zoom-joiner/meeting_history.json`
- Verify meetings were actually joined (not just scheduled)
- Check file permissions: `ls -la ~/.zoom-joiner/`
- View logs for errors: `zoom-joiner logs`

### Permanent meeting not resetting

**Problem**: Permanent meeting stays completed.

**Solutions:**
- Check logs for reset errors: `zoom-joiner logs`
- Verify meeting has `permanent: true` flag: `zoom-joiner schedule list`
- Ensure meeting actually ended (check history)
- Restart monitoring service: `zoom-joiner stop && zoom-joiner start`

### Browser not closing

**Problem**: Browser window stays open after meeting ends.

**Solutions:**
- This is expected behavior - browser closes automatically when meeting ends
- If browser stays open, the meeting may still be active
- Check if you're still in the meeting
- Manually close browser if needed

## FAQ

**Q: Does this work for all meeting types?**  
A: Yes, works for both native Zoom client and browser-based meetings.

**Q: Can I disable end detection?**  
A: No, it's always enabled. But it runs in the background and doesn't interfere with meetings.

**Q: How much disk space does history use?**  
A: Very little. Each entry is ~200 bytes. 1000 meetings = ~200KB.

**Q: Can I export history to CSV?**  
A: Not yet, but the history file is JSON which can be easily converted.

**Q: What happens if I force-quit Zoom?**  
A: The tool detects this as a crash and logs it with `end_reason: crash`.

**Q: Does this work on all operating systems?**  
A: Yes, uses `psutil` which works on macOS, Linux, and Windows.

**Q: Can I clear my meeting history?**  
A: Yes, delete the file: `rm ~/.zoom-joiner/meeting_history.json`

**Q: Does this affect meeting join performance?**  
A: No, monitoring happens after joining completes.

## Dependencies

This feature requires:
- `psutil>=5.9.0` - For cross-platform process monitoring

Already included in the package dependencies.
