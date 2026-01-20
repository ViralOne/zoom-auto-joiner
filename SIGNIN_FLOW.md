# Zoom Sign-In Flow

## Updated Sign-In Process

The sign-in flow has been updated to match Zoom's current authentication page structure at `https://zoom.us/signin`.

### Flow Steps

1. **Navigate to Sign-In Page**
   - URL: `https://zoom.us/signin`

2. **Enter Email/Phone**
   - Field ID: `email`
   - Input: User's email or phone number

3. **Click Next Button**
   - Button ID: `signin_btn_next`
   - This advances to the password entry screen

4. **Enter Password**
   - Field ID: `password`
   - Input: User's password

5. **Click Sign In Button**
   - Button ID: `js_btn_login`
   - Completes the authentication

6. **Navigate to Meeting**
   - After successful sign-in, navigate back to the meeting join URL
   - The session is now authenticated

## Implementation

The sign-in logic is implemented in `src/zoom_joiner/meeting_joiner.py` in the `_try_browser_join()` method. It only attempts sign-in when:

- `meeting.requires_auth` is `True`
- Credentials are stored in the credential manager

If credentials are not available but authentication is required, a warning is logged and the join continues without authentication.

## Testing

The sign-in flow is tested in `tests/test_meeting_joiner_requires_auth.py` with mocked browser automation to verify:

- Sign-in is attempted when `requires_auth=True` with credentials
- Warning is logged when `requires_auth=True` without credentials
- Sign-in is skipped when `requires_auth=False`
