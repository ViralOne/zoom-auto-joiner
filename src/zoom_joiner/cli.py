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
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def get_credential_manager():
    global _credential_manager
    if _credential_manager is None:
        _credential_manager = CredentialManager()
    return _credential_manager


def get_meeting_store():
    global _meeting_store
    if _meeting_store is None:
        _meeting_store = MeetingStore()
    return _meeting_store


def get_monitor():
    global _monitor
    if _monitor is None:
        config_mgr = get_config_manager()
        cred_mgr = get_credential_manager()
        store = get_meeting_store()
        config = config_mgr.load_config()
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
    """Set the display name for meetings."""
    try:
        get_config_manager().set_display_name(name)
        click.echo(f"Display name set to: {name}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-audio')
@click.argument('setting', type=click.Choice(['muted', 'unmuted']))
def set_audio(setting):
    """Set the default audio setting."""
    try:
        get_config_manager().set_audio_default(setting == 'muted')
        click.echo(f"Audio default set to: {setting}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-video')
@click.argument('setting', type=click.Choice(['on', 'off']))
def set_video(setting):
    """Set the default video setting."""
    try:
        get_config_manager().set_video_default(setting == 'on')
        click.echo(f"Video default set to: {setting}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-advance')
@click.argument('minutes', type=int)
def set_advance(minutes):
    """Set the advance join time in minutes."""
    try:
        if minutes < 0:
            click.echo("Error: Minutes cannot be negative", err=True)
            sys.exit(1)
        get_config_manager().set_advance_join_minutes(minutes)
        click.echo(f"Advance join time set to: {minutes} minutes")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('set-method')
@click.argument('method', type=click.Choice(['auto', 'app', 'browser']))
def set_method(method):
    """Set the preferred join method."""
    try:
        get_config_manager().set_join_method(method)
        desc = {'auto': 'auto (native app with browser fallback)', 'app': 'native Zoom app only', 'browser': 'browser automation only'}
        click.echo(f"Join method set to: {desc[method]}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@config.command('show')
def show_config():
    """Display current configuration settings."""
    try:
        cfg = get_config_manager().load_config()
        click.echo("\nCurrent Configuration:")
        click.echo(f"  Display Name: {cfg.display_name}")
        click.echo(f"  Audio: {'muted' if cfg.audio_muted else 'unmuted'}")
        click.echo(f"  Video: {'on' if cfg.video_enabled else 'off'}")
        click.echo(f"  Advance Join: {cfg.advance_join_minutes} minutes")
        click.echo(f"  Join Method: {cfg.join_method}")
        click.echo(f"  Auto Start: {'enabled' if cfg.auto_start else 'disabled'}")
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
    """Store Zoom credentials securely."""
    try:
        click.echo("Enter your Zoom credentials:")
        email = click.prompt("Email")
        password = getpass("Password: ")
        if not email or not password:
            click.echo("Error: Email and password cannot be empty", err=True)
            sys.exit(1)
        get_credential_manager().store_credentials(email, password)
        click.echo("Credentials stored successfully")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@creds.command('remove')
def remove_creds():
    """Remove stored Zoom credentials."""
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
        if get_credential_manager().has_credentials():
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
    """Load a schedule from a file (JSON, CSV, or ICS)."""
    try:
        store = get_meeting_store()
        store.load_schedule(file_path)
        click.echo(f"Successfully loaded {len(store.get_all_meetings())} meeting(s)")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('add')
@click.option('--title', required=True, help='Meeting title')
@click.option('--time', required=True, help='Start time (HH:MM for permanent, YYYY-MM-DD HH:MM for one-time)')
@click.option('--url', required=True, help='Zoom meeting URL')
@click.option('--password', help='Meeting password (optional)')
@click.option('--name', help='Display name for this meeting (overrides global config)')
@click.option('--permanent', is_flag=True, help='Make this a permanent meeting')
@click.option('--requires-auth', is_flag=True, help='Require Zoom authentication for this meeting')
def add_meeting(title, time, url, password, name, permanent, requires_auth):
    """Add a meeting to the schedule."""
    try:
        try:
            if ':' in time and len(time) <= 5:
                time_obj = datetime.strptime(time, "%H:%M").time()
                now = datetime.now().astimezone()
                start_time = datetime.combine(now.date(), time_obj).astimezone()
                if start_time < now:
                    start_time += timedelta(days=1)
            else:
                start_time = datetime.strptime(time, "%Y-%m-%d %H:%M").astimezone()
        except ValueError:
            click.echo("Error: Invalid time format. Use HH:MM or YYYY-MM-DD HH:MM", err=True)
            sys.exit(1)

        import uuid
        meeting = Meeting(
            id=f"meeting-{uuid.uuid4().hex[:8]}",
            title=title,
            start_time=start_time,
            zoom_url=url,
            password=password,
            permanent=permanent,
            display_name=name,
            requires_auth=requires_auth,
        )
        get_meeting_store().add_meeting(meeting)

        perm_text = " (permanent)" if permanent else ""
        time_display = start_time.strftime('%H:%M' if permanent else '%Y-%m-%d %H:%M')
        click.echo(f"Meeting '{title}' added successfully{perm_text} at {time_display}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('list')
def list_meetings():
    """Display all scheduled meetings."""
    try:
        meetings = get_meeting_store().get_all_meetings()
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
    """Remove completed past meetings."""
    try:
        store = get_meeting_store()
        before = len(store.get_all_meetings())
        store.clear_past_meetings()
        removed = before - len(store.get_all_meetings())
        click.echo(f"Removed {removed} past meeting(s)")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@schedule.command('clear-all')
@click.confirmation_option(prompt='Are you sure you want to delete ALL meetings?')
def clear_all():
    """Remove ALL meetings from the schedule."""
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
    """Remove a specific meeting by name."""
    try:
        store = get_meeting_store()
        matching = [m for m in store.get_all_meetings() if meeting_name.lower() in m.title.lower()]

        if not matching:
            click.echo(f"No meeting found matching: {meeting_name}")
            return
        if len(matching) > 1:
            click.echo(f"Multiple meetings match '{meeting_name}':")
            for i, m in enumerate(matching, 1):
                click.echo(f"  {i}. {m.title}")
            click.echo("\nPlease be more specific")
            return

        store.remove_meeting(matching[0].id)
        click.echo(f"Removed meeting: {matching[0].title}")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


# Monitor control commands
@cli.command()
@click.option('--dry-run', is_flag=True, help='Preview what would be joined without actually joining')
def start(dry_run):
    """Start the meeting monitor service.

    Use --dry-run to preview upcoming meetings without joining them.
    """
    try:
        if dry_run:
            config_mgr = get_config_manager()
            store = get_meeting_store()
            advance = config_mgr.get_advance_join_minutes()
            upcoming = store.get_upcoming_meetings(advance)

            click.echo(f"\n[DRY RUN] Advance join window: {advance} minutes")
            if not upcoming:
                click.echo("[DRY RUN] No meetings would be joined right now")
            else:
                click.echo(f"[DRY RUN] Would join {len(upcoming)} meeting(s):")
                for m in upcoming:
                    click.echo(f"  - {m.title} at {m.start_time.strftime('%H:%M')} ({m.zoom_url})")

            # Also show next upcoming meetings outside the window
            all_pending = [m for m in store.get_all_meetings() if not m.completed]
            future = [m for m in all_pending if m not in upcoming]
            if future:
                click.echo(f"\nNext pending meetings:")
                for m in future[:5]:
                    click.echo(f"  - {m.title} at {m.start_time.strftime('%Y-%m-%d %H:%M')}")
            click.echo()
            return

        monitor = get_monitor()
        if monitor.is_running():
            click.echo("Monitor is already running")
            return

        monitor.start()
        click.echo("Monitor started successfully")
        click.echo("Press Ctrl+C to stop\n")

        try:
            import time
            last_active_count = -1
            while monitor.is_running():
                snapshot = monitor.process_monitor.get_active_snapshot()
                active_count = len(snapshot)
                if active_count != last_active_count:
                    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    if active_count == 0:
                        click.echo(f"[{ts}] No active meetings - monitoring for scheduled meetings...")
                    else:
                        names = [m.title for m in snapshot.values()]
                        click.echo(f"[{ts}] Active meetings: {', '.join(names)}")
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
    """Stop the meeting monitor service."""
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
    """Join a specific meeting by name immediately."""
    try:
        store = get_meeting_store()
        config_mgr = get_config_manager()
        cred_mgr = get_credential_manager()
        config = config_mgr.load_config()

        pending = [m for m in store.get_all_meetings() if not m.completed]
        if not pending:
            click.echo("No meetings available to join")
            return

        if not meeting_name:
            click.echo("\nAvailable meetings:")
            for i, m in enumerate(pending, 1):
                click.echo(f"  {i}. {m.title} - {m.start_time.strftime('%Y-%m-%d %H:%M')}")
            click.echo('\nUsage: zoom-joiner join "<meeting name>"')
            return

        matching = [m for m in pending if meeting_name.lower() in m.title.lower()]
        if not matching:
            click.echo(f"No meeting found matching: {meeting_name}")
            return
        if len(matching) > 1:
            click.echo(f"Multiple meetings match '{meeting_name}':")
            for i, m in enumerate(matching, 1):
                click.echo(f"  {i}. {m.title} - {m.start_time.strftime('%Y-%m-%d %H:%M')}")
            click.echo("\nPlease be more specific")
            return

        meeting = matching[0]
        click.echo(f"Joining meeting: {meeting.title}")
        joiner = MeetingJoiner(config, cred_mgr)
        result = joiner.join_meeting(meeting)

        if result.success:
            click.echo(f"✓ Successfully joined via {result.method}")
            store.mark_completed(meeting.id)
        else:
            click.echo(f"✗ Failed to join: {result.error_message}", err=True)
            sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
def status():
    """Display the status of the monitor service."""
    try:
        monitor = get_monitor()
        store = get_meeting_store()
        config_mgr = get_config_manager()
        advance = config_mgr.get_advance_join_minutes()

        click.echo("\nMonitor Status:")
        click.echo(f"  Status: {'Running ✓' if monitor.is_running() else 'Stopped ○'}")

        upcoming = store.get_upcoming_meetings(advance)
        if upcoming:
            click.echo(f"\n  Upcoming meetings (within {advance} minutes):")
            for m in upcoming:
                click.echo(f"    - {m.title} at {m.start_time.strftime('%H:%M')}")
        else:
            click.echo(f"\n  No meetings within {advance} minutes")

        pending = [m for m in store.get_all_meetings() if not m.completed]
        click.echo(f"\n  Total pending meetings: {len(pending)}\n")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--lines', '-n', default=20, help='Number of log lines to display')
def logs(lines):
    """Display recent log entries."""
    try:
        log_file = Path.home() / ".zoom-joiner" / "logs.txt"
        if not log_file.exists():
            click.echo("No log file found")
            return
        with open(log_file, 'r') as f:
            all_lines = f.readlines()
        recent = all_lines[-lines:] if len(all_lines) > lines else all_lines
        click.echo(f"\nRecent Log Entries (last {len(recent)} lines):")
        click.echo("-" * 80)
        for line in recent:
            click.echo(line.rstrip())
        click.echo()
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--days', '-d', default=7, help='Number of days to look back (default: 7)')
@click.option('--meeting', '-m', help='Filter by meeting title (partial match)')
def history(days, meeting):
    """Display meeting history."""
    try:
        from .meeting_history import MeetingHistory

        history_file = Path.home() / ".zoom-joiner" / "meeting_history.json"
        mh = MeetingHistory(history_file)

        if meeting:
            entries = mh.get_by_title(meeting)
            cutoff = datetime.now().astimezone() - timedelta(days=days)
            entries = [e for e in entries if e.join_time >= cutoff]
        else:
            entries = mh.get_recent(days)

        if not entries:
            target = f"for '{meeting}' " if meeting else ""
            click.echo(f"No meeting history found {target}in the last {days} days")
            return

        click.echo(f"\nMeeting History (Last {days} Days):")
        if meeting:
            click.echo(f"Filtered by: '{meeting}'")
        click.echo("─" * 80)

        for entry in entries:
            click.echo(f"\n{entry.title}")
            click.echo(f"  Joined:   {entry.join_time.strftime('%Y-%m-%d %H:%M:%S')} ({entry.join_method})")
            click.echo(f"  Left:     {entry.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
            click.echo(f"  Duration: {entry.duration_minutes:.1f} minutes")
            if entry.end_reason != 'normal':
                click.echo(f"  End:      {entry.end_reason}")

        click.echo(f"\nTotal: {len(entries)} meeting(s)\n")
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
