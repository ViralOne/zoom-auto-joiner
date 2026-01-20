# Meeting Authentication Requirement Feature

## Overview
Add the ability to specify whether a meeting requires Zoom account authentication when adding it to the schedule. This allows users to control when stored credentials are used, making the join process more efficient and predictable.

## User Stories

### Story 1: Specify Authentication Requirement
**As a** user scheduling meetings  
**I want to** specify if a meeting requires authentication when adding it  
**So that** the tool only attempts to sign in when necessary

**Acceptance Criteria:**
1.1. User can add `--requires-auth` flag when creating a meeting  
1.2. Flag is optional and defaults to `False` (no authentication required)  
1.3. Meeting model stores the `requires_auth` boolean field  
1.4. The flag is persisted in the schedule storage (JSON)

### Story 2: Conditional Credential Usage
**As a** user joining meetings  
**I want to** have credentials used only for meetings marked as requiring authentication  
**So that** join times are faster for public meetings and authentication is automatic for private ones

**Acceptance Criteria:**
2.1. When joining a meeting with `requires_auth=True`, attempt sign-in if credentials are stored  
2.2. When joining a meeting with `requires_auth=False`, skip sign-in attempt entirely  
2.3. If `requires_auth=True` but no credentials stored, log a warning but continue  
2.4. Sign-in attempt only happens for browser-based joins (not native app)

### Story 3: Display Authentication Status
**As a** user reviewing my schedule  
**I want to** see which meetings require authentication  
**So that** I know which meetings need my Zoom account credentials

**Acceptance Criteria:**
3.1. `schedule list` command shows authentication requirement for each meeting  
3.2. Display uses clear indicator (e.g., "🔐 Auth Required" or "○ Public")  
3.3. JSON export includes the `requires_auth` field

### Story 4: Update Existing Meetings
**As a** user managing my schedule  
**I want to** update the authentication requirement for existing meetings  
**So that** I can correct mistakes or adapt to meeting access changes

**Acceptance Criteria:**
4.1. Provide a way to update `requires_auth` for existing meetings  
4.2. Changes are persisted to storage  
4.3. User receives confirmation of the update

## Non-Functional Requirements

### Performance
- Sign-in check should add no more than 2 seconds to join time for auth-required meetings
- Public meetings (requires_auth=False) should skip sign-in entirely, saving 2-3 seconds

### Usability
- Default behavior (no flag) should match current behavior for backward compatibility
- Clear error messages when auth is required but credentials are missing
- Visual indicators in schedule list should be intuitive

### Compatibility
- Existing meetings without `requires_auth` field should default to `False`
- JSON format should remain backward compatible
- No breaking changes to existing CLI commands

## Technical Considerations

### Data Model Changes
- Add `requires_auth: bool = False` to Meeting dataclass
- Update meeting validation to accept the new field
- Ensure JSON serialization/deserialization handles the field

### CLI Changes
- Add `--requires-auth` flag to `schedule add` command
- Update `schedule list` to display auth status
- Consider adding `schedule update` command for modifying existing meetings

### Join Logic Changes
- Modify `_try_browser_join` to check `meeting.requires_auth` before attempting sign-in
- Keep current behavior for backward compatibility (treat missing field as False)
- Log appropriate messages for debugging

## Examples

### Adding a meeting that requires authentication:
```bash
zoom-joiner schedule add \
  --title "Client Call" \
  --time "14:00" \
  --url "https://zoom.us/j/555" \
  --requires-auth \
  --permanent
```

### Adding a public meeting (no auth):
```bash
zoom-joiner schedule add \
  --title "Team Standup" \
  --time "09:00" \
  --url "https://zoom.us/j/123" \
  --permanent
```

### Schedule list output:
```
Scheduled Meetings (3):
--------------------------------------------------------------------------------

♾️  Permanent Client Call
  Time: 2026-01-20 14:00
  URL: https://zoom.us/j/555
  🔐 Authentication Required
  ID: meeting-abc123

○ Pending Team Standup
  Time: 2026-01-20 09:00
  URL: https://zoom.us/j/123
  ○ Public (No Auth)
  ID: meeting-def456
```

### JSON format:
```json
{
  "meetings": [
    {
      "id": "meeting-1",
      "title": "Client Call",
      "start_time": "2026-01-20T14:00:00",
      "zoom_url": "https://zoom.us/j/555",
      "requires_auth": true
    },
    {
      "id": "meeting-2",
      "title": "Team Standup",
      "start_time": "2026-01-20T09:00:00",
      "zoom_url": "https://zoom.us/j/123",
      "requires_auth": false
    }
  ]
}
```

## Out of Scope
- Automatic detection of whether a meeting requires authentication
- Per-meeting credential storage (different credentials for different meetings)
- SSO or 2FA support
- Updating authentication requirement via web interface

## Success Metrics
- Users can successfully mark meetings as requiring authentication
- Join time for public meetings is not impacted by credential checking
- Authenticated meetings automatically sign in when credentials are available
- No regression in existing functionality

## Dependencies
- Existing credential management system
- Meeting model and storage
- CLI command structure
- Browser automation join logic

## Risks and Mitigations

### Risk: Breaking existing meetings
**Mitigation:** Default `requires_auth` to `False` for backward compatibility

### Risk: User confusion about when to use the flag
**Mitigation:** Clear documentation and examples in README

### Risk: Credentials not working for auth-required meetings
**Mitigation:** Clear error messages and troubleshooting guide

## Open Questions
1. Should we add a `schedule update` command or just allow re-adding meetings?
2. Should we validate that credentials exist when adding a meeting with `--requires-auth`?
3. Should we add a warning if joining an auth-required meeting without stored credentials?
4. Should the default be `True` or `False` for new meetings?

## Recommended Answers
1. Add a simple update mechanism (can be part of future enhancement)
2. No validation - allow flexibility, just warn at join time
3. Yes - warn but continue with join attempt
4. Default to `False` for backward compatibility and because most meetings are public
