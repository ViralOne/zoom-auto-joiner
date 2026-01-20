"""Command-line interface for Zoom Meeting Auto-Joiner."""

import click
import sys
from datetime import datetime, timedelta
from pathlib import Path
from getpass import getpass

from .config_manager import ConfigManager
from .credential_manager import CredentialManager
from .meeting_store import MeetingStore
from .meeting_monitor import MeetingMonitor
from .meeting_joiner import MeetingJoiner
from .models import Meeting, Config
from .logger import get_logger


# Global instances (initialized on first use)
_config_manager = None
_credential_manager = None
_meeting_store = None
_monitor = None


def get_config_manager():
    """Get or create the ConfigManager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def get_credential_manager():
    """Get or create the CredentialManager instance."""
    global _credential_manager
    if _credential_manager is None:
        _credential_manager = CredentialManager()
    return _credential_manager


def get_meeting_store():
    """Get or create the MeetingStore instance."""
    global _meeting_store
    if _meeting_store is None:
        _meeting_store = MeetingStore()
    return _meeting_store


def get_monitor():
    """Get or create the MeetingMonitor instance."""
    global _monitor
    if _monitor is None:
        config_mgr = get_config_manager()
        cred_mgr = get_credential_manager()
        store = get_meeting_store()
        
        # Load config
        config = config_mgr.load_config()
        
        # Create joiner and monitor
        joiner = MeetingJoiner(config, cred_mgr)
        _monitor = MeetingMonitor(store, joiner, config_mgr)
    return _monitor


@click.group()
def cli():
    """Zoom Meeting Auto-Joiner - Automatically join scheduled Zoom meetings."""
    pass


# Config command group
@cli.group()
def config():
    """Manage configuration settings."""
    pass


@config.command('set-name')
@click.argument('name')
def set_name(name):
    """Set the display name for meetings.
    
    Example: zoom-joiner config set-name "John Doe"
    """
    try:
        config_mgr = get_config_manager()
        config_mgr.set_display_name(name)
        click.echo(f"Display name set to: {name}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-audio')
@click.argument('setting', type=click.Choice(['muted', 'unmuted']))
def set_audio(setting):
    """Set the default audio setting.
    
    Example: zoom-joiner config set-audio muted
    """
    try:
        config_mgr = get_config_manager()
        muted = (setting == 'muted')
        config_mgr.set_audio_default(muted)
        click.echo(f"Audio default set to: {setting}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-video')
@click.argument('setting', type=click.Choice(['on', 'off']))
def set_video(setting):
    """Set the default video setting.
    
    Example: zoom-joiner config set-video off
    """
    try:
        config_mgr = get_config_manager()
        enabled = (setting == 'on')
        config_mgr.set_video_default(enabled)
        click.echo(f"Video default set to: {setting}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-advance')
@click.argument('minutes', type=int)
def set_advance(minutes):
    """Set the advance join time in minutes.
    
    Example: zoom-joiner config set-advance 2
    """
    try:
        if minutes < 0:
            click.echo("Error: Minutes cannot be negative", err=True)
            sys.exit(1)
        
        config_mgr = get_config_manager()
        config_mgr.set_advance_join_minutes(minutes)
        click.echo(f"Advance join time set to: {minutes} minutes")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-method')
@click.argument('method', type=click.Choice(['auto', 'app', 'browser']))
def set_method(method):
    """Set the preferred join method.
    
    Options:
      auto    - Try native app first, fall back to browser (default)
      app     - Only use native Zoom application
      browser - Only use browser automation
    
    Example: zoom-joiner config set-method app
    """
    try:
        config_mgr = get_config_manager()
        config_mgr.set_join_method(method)
        
        method_desc = {
            'auto': 'auto (native app with browser fallback)',
            'app': 'native Zoom app only',
            'browser': 'browser automation only'
        }
        click.echo(f"Join method set to: {method_desc[method]}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('show')
def show_config():
    """Display current configuration settings."""
    try:
        config_mgr = get_config_manager()
        config = config_mgr.load_config()
        
        click.echo("\nCurrent Configuration:")
        click.echo(f"  Display Name: {config.display_name}")
        click.echo(f"  Audio: {'muted' if config.audio_muted else 'unmuted'}")
        click.echo(f"  Video: {'on' if config.video_enabled else 'off'}")
        click.echo(f"  Advance Join: {config.advance_join_minutes} minutes")
        click.echo(f"  Join Method: {config.join_method}")
        click.echo(f"  Auto Start: {'enabled' if config.auto_start else 'disabled'}")
        click.echo()
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


# Credentials command group
@cli.group()
def creds():
    """Manage Zoom credentials."""
    pass


@creds.command('set')
def set_creds():
    """Store Zoom credentials securely.
    
    Example: zoom-joiner creds set
    """
    try:
        click.echo("Enter your Zoom credentials:")
        email = click.prompt("Email")
        password = getpass("Password: ")
        
        if not email or not password:
            click.echo("Error: Email and password cannot be empty", err=True)
            sys.exit(1)
        
        cred_mgr = get_credential_manager()
        cred_mgr.store_credentials(email, password)
        click.echo("Credentials stored successfully")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@creds.command('remove')
def remove_creds():
    """Remove stored Zoom credentials.
    
    Example: zoom-joiner creds remove
    """
    try:
        cred_mgr = get_credential_manager()
        
        if not cred_mgr.has_credentials():
            click.echo("No credentials found")
            return
        
        if click.confirm("Are you sure you want to remove stored credentials?"):
            cred_mgr.delete_credentials()
            click.echo("Credentials removed successfully")
        else:
            click.echo("Operation cancelled")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@creds.command('status')
def creds_status():
    """Check if credentials are stored."""
    try:
        cred_mgr = get_credential_manager()
        if cred_mgr.has_credentials():
            click.echo("Credentials are stored")
        else:
            click.echo("No credentials found")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


# Schedule command group
@cli.group()
def schedule():
    """Manage meeting schedule."""
    pass


@schedule.command('load')
@click.argument('file_path', type=click.Path(exists=True))
def load_schedule(file_path):
    """Load a schedule from a file (JSON, CSV, or ICS).
    
    Example: zoom-joiner schedule load meetings.json
    """
    try:
        store = get_meeting_store()
        store.load_schedule(file_path)
        
        meetings = store.get_all_meetings()
        click.echo(f"Successfully loaded {len(meetings)} meeting(s)")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('add')
@click.option('--title', required=True, help='Meeting title')
@click.option('--time', required=True, help='Start time (HH:MM for permanent, YYYY-MM-DD HH:MM for one-time)')
@click.option('--url', required=True, help='Zoom meeting URL')
@click.option('--password', help='Meeting password (optional)')
@click.option('--name', help='Display name for this meeting (overrides global config)')
@click.option('--permanent', is_flag=True, help='Make this a permanent meeting (never marked as completed)')
@click.option('--requires-auth', is_flag=True, help='Require Zoom authentication for this meeting')
def add_meeting(title, time, url, password, name, permanent, requires_auth):
    """Add a meeting to the schedule.
    
    Use --permanent for recurring meetings that you want to join daily.
    For permanent meetings, you only need to specify the time (HH:MM).
    Use --name to override the global display name for this specific meeting.
    
    Examples:
      # One-time meeting (needs full date)
      zoom-joiner schedule add --title "Team Review" --time "2026-01-20 14:00" --url "https://zoom.us/j/123"
      
      # Permanent/recurring meeting (only needs time)
      zoom-joiner schedule add --title "Daily Standup" --time "09:00" --url "https://zoom.us/j/123" --permanent
      
      # Meeting with custom display name
      zoom-joiner schedule add --title "Client Call" --time "14:00" --url "https://zoom.us/j/123" --name "John Smith"
    """
    try:
        # Parse the time string
        try:
            # Try parsing as just time (HH:MM) for permanent meetings
            if ':' in time and len(time) <= 5:
                # Just time provided (HH:MM)
                time_obj = datetime.strptime(time, "%H:%M").time()
                # Use today's date with the specified time
                now = datetime.now()
                start_time = datetime.combine(now.date(), time_obj)
                
                # If the time has already passed today, use tomorrow
                if start_time < now:
                    from datetime import timedelta
                    start_time = start_time + timedelta(days=1)
            else:
                # Full datetime provided
                start_time = datetime.strptime(time, "%Y-%m-%d %H:%M")
        except ValueError:
            click.echo("Error: Invalid time format. Use HH:MM for permanent meetings or YYYY-MM-DD HH:MM for one-time meetings", err=True)
            sys.exit(1)
        
        # Generate a unique ID
        import uuid
        meeting_id = f"meeting-{uuid.uuid4().hex[:8]}"
        
        # Create meeting object
        meeting = Meeting(
            id=meeting_id,
            title=title,
            start_time=start_time,
            zoom_url=url,
            password=password,
            completed=False,
            permanent=permanent,
            display_name=name,
            requires_auth=requires_auth
        )
        
        # Add to store
        store = get_meeting_store()
        store.add_meeting(meeting)
        
        perm_text = " (permanent)" if permanent else ""
        time_display = start_time.strftime('%H:%M' if permanent else '%Y-%m-%d %H:%M')
        click.echo(f"Meeting '{title}' added successfully{perm_text} at {time_display}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('list')
def list_meetings():
    """Display all scheduled meetings.
    
    Example: zoom-joiner schedule list
    """
    try:
        store = get_meeting_store()
        meetings = store.get_all_meetings()
        
        if not meetings:
            click.echo("No meetings scheduled")
            return
        
        click.echo(f"\nScheduled Meetings ({len(meetings)}):")
        click.echo("-" * 80)
        
        for meeting in meetings:
            if meeting.permanent:
                status = "♾️  Permanent"
            elif meeting.completed:
                status = "✓ Completed"
            else:
                status = "○ Pending"
            
            click.echo(f"\n{status} {meeting.title}")
            click.echo(f"  Time: {meeting.start_time.strftime('%Y-%m-%d %H:%M')}")
            click.echo(f"  URL: {meeting.zoom_url}")
            if meeting.password:
                click.echo(f"  Password: {meeting.password}")
            if meeting.display_name:
                click.echo(f"  Display Name: {meeting.display_name}")
            
            # Display authentication requirement
            if meeting.requires_auth:
                click.echo(f"  🔐 Authentication Required")
            else:
                click.echo(f"  ○ Public (No Auth)")
            
            click.echo(f"  ID: {meeting.id}")
        
        click.echo()
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('clear-past')
def clear_past():
    """Remove meetings that have already occurred.
    
    Example: zoom-joiner schedule clear-past
    """
    try:
        store = get_meeting_store()
        
        # Get count before clearing
        before_count = len(store.get_all_meetings())
        
        store.clear_past_meetings()
        
        # Get count after clearing
        after_count = len(store.get_all_meetings())
        removed_count = before_count - after_count
        
        click.echo(f"Removed {removed_count} past meeting(s)")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('clear-all')
@click.confirmation_option(prompt='Are you sure you want to delete ALL meetings?')
def clear_all():
    """Remove ALL meetings from the schedule.
    
    This will delete all meetings including permanent ones.
    
    Example: zoom-joiner schedule clear-all
    """
    try:
        store = get_meeting_store()
        count = len(store.get_all_meetings())
        store.clear_all_meetings()
        click.echo(f"Removed all {count} meeting(s)")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('remove')
@click.argument('meeting_name')
def remove_meeting(meeting_name):
    """Remove a specific meeting by name.
    
    Example: zoom-joiner schedule remove "Team Standup"
    """
    try:
        store = get_meeting_store()
        all_meetings = store.get_all_meetings()
        
        # Find meeting by name (case-insensitive partial match)
        matching_meetings = [
            m for m in all_meetings 
            if meeting_name.lower() in m.title.lower()
        ]
        
        if not matching_meetings:
            click.echo(f"No meeting found matching: {meeting_name}")
            return
        
        if len(matching_meetings) > 1:
            click.echo(f"Multiple meetings match '{meeting_name}':")
            for i, meeting in enumerate(matching_meetings, 1):
                click.echo(f"  {i}. {meeting.title}")
            click.echo("\nPlease be more specific with the meeting name")
            return
        
        meeting = matching_meetings[0]
        store.remove_meeting(meeting.id)
        click.echo(f"Removed meeting: {meeting.title}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


# Monitor control commands
@cli.command()
def start():
    """Start the meeting monitor service.
    
    Example: zoom-joiner start
    """
    try:
        monitor = get_monitor()
        
        if monitor.is_running():
            click.echo("Monitor is already running")
            return
        
        monitor.start()
        click.echo("Monitor started successfully")
        click.echo("Press Ctrl+C to stop")
        click.echo("")
        
        # Keep the process running
        try:
            import time
            last_active_count = -1
            
            while monitor.is_running():
                # Check if there are active meetings and report status changes
                active_count = len(monitor.process_monitor.active_meetings)
                
                if active_count != last_active_count:
                    if active_count == 0:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        click.echo(f"[{timestamp}] No active meetings - monitoring for scheduled meetings...")
                    else:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        meeting_names = [m.title for m in monitor.process_monitor.active_meetings.values()]
                        click.echo(f"[{timestamp}] Active meetings: {', '.join(meeting_names)}")
                    last_active_count = active_count
                
                time.sleep(1)
        except KeyboardInterrupt:
            click.echo("\nStopping monitor...")
            monitor.stop()
            click.echo("Monitor stopped")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def stop():
    """Stop the meeting monitor service.
    
    Example: zoom-joiner stop
    """
    try:
        monitor = get_monitor()
        
        if not monitor.is_running():
            click.echo("Monitor is not running")
            return
        
        monitor.stop()
        click.echo("Monitor stopped successfully")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('meeting_name', required=False)
def join(meeting_name):
    """Join a specific meeting by name immediately.
    
    If no name is provided, lists available meetings.
    
    Examples:
      zoom-joiner join "Team Standup"
      zoom-joiner join                    # List available meetings
    """
    try:
        store = get_meeting_store()
        config_mgr = get_config_manager()
        cred_mgr = get_credential_manager()
        
        # Load config
        config = config_mgr.load_config()
        
        # Get all pending meetings
        all_meetings = store.get_all_meetings()
        pending_meetings = [m for m in all_meetings if not m.completed]
        
        if not pending_meetings:
            click.echo("No meetings available to join")
            click.echo("Add meetings with: zoom-joiner schedule add")
            return
        
        # If no name provided, list available meetings
        if not meeting_name:
            click.echo("\nAvailable meetings:")
            for i, meeting in enumerate(pending_meetings, 1):
                time_str = meeting.start_time.strftime('%Y-%m-%d %H:%M')
                click.echo(f"  {i}. {meeting.title} - {time_str}")
            click.echo("\nUsage: zoom-joiner join \"<meeting name>\"")
            return
        
        # Find meeting by name (case-insensitive partial match)
        matching_meetings = [
            m for m in pending_meetings 
            if meeting_name.lower() in m.title.lower()
        ]
        
        if not matching_meetings:
            click.echo(f"No meeting found matching: {meeting_name}")
            click.echo("\nAvailable meetings:")
            for meeting in pending_meetings:
                click.echo(f"  - {meeting.title}")
            return
        
        if len(matching_meetings) > 1:
            click.echo(f"Multiple meetings match '{meeting_name}':")
            for i, meeting in enumerate(matching_meetings, 1):
                time_str = meeting.start_time.strftime('%Y-%m-%d %H:%M')
                click.echo(f"  {i}. {meeting.title} - {time_str}")
            click.echo("\nPlease be more specific with the meeting name")
            return
        
        # Join the meeting
        meeting = matching_meetings[0]
        click.echo(f"Joining meeting: {meeting.title}")
        
        joiner = MeetingJoiner(config, cred_mgr)
        result = joiner.join_meeting(meeting)
        
        if result.success:
            click.echo(f"✓ Successfully joined via {result.method}")
            # Mark as completed
            store.mark_completed(meeting.id)
        else:
            click.echo(f"✗ Failed to join: {result.error_message}", err=True)
            sys.exit(1)
            
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def status():
    """Display the status of the monitor service.
    
    Example: zoom-joiner status
    """
    try:
        monitor = get_monitor()
        
        click.echo("\nMonitor Status:")
        if monitor.is_running():
            click.echo("  Status: Running ✓")
        else:
            click.echo("  Status: Stopped ○")
        
        # Show upcoming meetings
        store = get_meeting_store()
        config_mgr = get_config_manager()
        advance_minutes = config_mgr.get_advance_join_minutes()
        
        upcoming = store.get_upcoming_meetings(advance_minutes)
        
        if upcoming:
            click.echo(f"\n  Upcoming meetings (within {advance_minutes} minutes):")
            for meeting in upcoming:
                click.echo(f"    - {meeting.title} at {meeting.start_time.strftime('%H:%M')}")
        else:
            click.echo(f"\n  No meetings within {advance_minutes} minutes")
        
        # Show total meetings
        all_meetings = store.get_all_meetings()
        pending = [m for m in all_meetings if not m.completed]
        click.echo(f"\n  Total pending meetings: {len(pending)}")
        click.echo()
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--lines', '-n', default=20, help='Number of log lines to display')
def logs(lines):
    """Display recent log entries.
    
    Example: zoom-joiner logs
    Example: zoom-joiner logs --lines 50
    """
    try:
        log_file = Path.home() / ".zoom-joiner" / "logs.txt"
        
        if not log_file.exists():
            click.echo("No log file found")
            return
        
        # Read the last N lines from the log file
        with open(log_file, 'r') as f:
            all_lines = f.readlines()
            recent_lines = all_lines[-lines:] if len(all_lines) > lines else all_lines
        
        click.echo(f"\nRecent Log Entries (last {len(recent_lines)} lines):")
        click.echo("-" * 80)
        for line in recent_lines:
            click.echo(line.rstrip())
        click.echo()
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


def main():
    """Main entry point for the CLI."""
    try:
        cli()
    except Exception as e:
        click.echo(f"Unexpected error: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()



@cli.command()
@click.option('--days', '-d', default=7, help='Number of days to look back (default: 7)')
@click.option('--meeting', '-m', help='Filter by meeting title (partial match)')
def history(days, meeting):
    """Display meeting history.
    
    Shows completed meetings with join time, end time, and duration.
    
    Examples:
      zoom-joiner history                    # Last 7 days
      zoom-joiner history --days 30          # Last 30 days
      zoom-joiner history --meeting "Standup"  # Filter by title
    """
    try:
        from .meeting_history import MeetingHistory
        
        # Initialize history
        history_file = Path.home() / ".zoom-joiner" / "meeting_history.json"
        meeting_history = MeetingHistory(history_file)
        
        # Get entries based on filters
        if meeting:
            entries = meeting_history.get_by_title(meeting)
            # Further filter by days
            from datetime import datetime, timedelta
            cutoff = datetime.now() - timedelta(days=days)
            entries = [e for e in entries if e.join_time >= cutoff]
        else:
            entries = meeting_history.get_recent(days)
        
        if not entries:
            if meeting:
                click.echo(f"No meeting history found for '{meeting}' in the last {days} days")
            else:
                click.echo(f"No meeting history found in the last {days} days")
            return
        
        # Display header
        click.echo(f"\nMeeting History (Last {days} Days):")
        if meeting:
            click.echo(f"Filtered by: '{meeting}'")
        click.echo("─" * 80)
        
        # Display each entry
        for entry in entries:
            click.echo(f"\n{entry.title}")
            click.echo(f"  Joined:   {entry.join_time.strftime('%Y-%m-%d %H:%M:%S')} ({entry.join_method})")
            click.echo(f"  Left:     {entry.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            click.echo(f"  Duration: {entry.duration_minutes:.1f} minutes")
            if entry.end_reason != 'normal':
                click.echo(f"  End:      {entry.end_reason}")
        
        click.echo(f"\nTotal: {len(entries)} meeting(s)")
        click.echo()
        
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
