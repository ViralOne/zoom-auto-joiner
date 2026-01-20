# Zoom Credentials Usage Guide

## Overview
The Zoom Meeting Auto-Joiner can store your Zoom account credentials securely and use them to automatically sign you into Zoom when needed.

## When Are Credentials Used?

### ✅ Credentials ARE Used:
1. **Browser automation joins** - When joining via browser and Zoom requires sign-in
2. **Authenticated meetings** - Meetings that require a logged-in Zoom account
3. **Automatic sign-in** - Eliminates manual authentication prompts

### ❌ Credentials Are NOT Used:
1. **Native Zoom app joins** - The Zoom desktop app handles its own authentication
2. **Public meetings** - Meetings that don't require authentication
3. **Already signed in** - When you're already authenticated in your browser

## How It Works

### 1. Store Your Credentials
```bash
zoom-joiner creds set
```
You'll be prompted to enter:
- Email address (your Zoom account email)
- Password (your Zoom account password)

### 2. Automatic Authentication Flow
When joining a meeting via browser:
1. Tool navigates to the Zoom meeting URL
2. Checks if sign-in is required
3. If credentials are stored and sign-in is needed:
   - Clicks the "Sign In" link
   - Enters your email
   - Enters your password
   - Clicks "Sign In" button
   - Returns to meeting join page
4. Proceeds with joining the meeting

### 3. Check Credential Status
```bash
zoom-joiner creds status
```
Shows whether credentials are currently stored.

### 4. Remove Credentials
```bash
zoom-joiner creds remove
```
Deletes stored credentials from your system keychain.

## Security

### Where Are Credentials Stored?
Credentials are stored in your operating system's secure credential storage:

- **macOS**: Keychain Access (`~/Library/Keychains/`)
- **Windows**: Windows Credential Manager
- **Linux**: GNOME Keyring or KWallet

### Security Features:
- ✅ Encrypted by the operating system
- ✅ Protected by your system login
- ✅ Not stored in plain text
- ✅ Uses the `keyring` Python library (industry standard)
- ✅ Same security as browser password managers

### Viewing Stored Credentials:
- **macOS**: Open "Keychain Access" app, search for "zoom-joiner"
- **Windows**: Open "Credential Manager", look under "Generic Credentials"
- **Linux**: Use your keyring manager (Seahorse for GNOME)

## Join Methods and Credentials

### Auto Mode (Default)
```bash
zoom-joiner config set-method auto
```
- Tries native Zoom app first (no credentials needed)
- Falls back to browser (uses credentials if available)

### App Only Mode
```bash
zoom-joiner config set-method app
```
- Only uses native Zoom desktop app
- Credentials are NOT used (app handles authentication)

### Browser Only Mode
```bash
zoom-joiner config set-method browser
```
- Only uses browser automation
- Credentials ARE used when sign-in is required

## Common Scenarios

### Scenario 1: Public Meeting, No Credentials
```bash
# Meeting doesn't require authentication
zoom-joiner join "Team Standup"
```
**Result**: Joins successfully without credentials

### Scenario 2: Authenticated Meeting, With Credentials
```bash
# Meeting requires Zoom account
zoom-joiner creds set  # Store credentials first
zoom-joiner join "Client Call"
```
**Result**: Automatically signs in and joins

### Scenario 3: Authenticated Meeting, No Credentials
```bash
# Meeting requires Zoom account, but no credentials stored
zoom-joiner join "Client Call"
```
**Result**: Browser opens, you'll need to manually sign in

### Scenario 4: Native App Join
```bash
zoom-joiner config set-method app
zoom-joiner join "Team Meeting"
```
**Result**: Zoom app opens, handles its own authentication

## Troubleshooting

### Credentials Not Working
1. Verify credentials are stored:
   ```bash
   zoom-joiner creds status
   ```

2. Re-enter credentials:
   ```bash
   zoom-joiner creds remove
   zoom-joiner creds set
   ```

3. Check Zoom account:
   - Verify email and password are correct
   - Try logging into zoom.us manually
   - Check if 2FA is enabled (not currently supported)

### Sign-In Still Required
- Some meetings may require additional verification
- Corporate SSO is not supported (use native app instead)
- 2FA/MFA requires manual intervention

### Keyring Access Denied
- **macOS**: Grant keychain access when prompted
- **Windows**: Run as administrator if needed
- **Linux**: Ensure keyring daemon is running

## Best Practices

1. **Use credentials for browser joins**: Store credentials if you frequently join via browser
2. **Use native app for corporate meetings**: SSO and 2FA work better with the Zoom app
3. **Rotate credentials**: Update stored credentials when you change your Zoom password
4. **Remove when not needed**: Delete credentials if you switch to app-only mode

## Privacy Note

Your credentials:
- Are stored locally on your machine only
- Are never sent anywhere except zoom.us
- Are encrypted by your operating system
- Can be deleted at any time with `zoom-joiner creds remove`
