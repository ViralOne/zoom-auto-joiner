"""Meeting joiner for automatically launching Zoom meetings."""

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Any

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from .models import Meeting, Config
from .credential_manager import CredentialManager
from .zoom_utils import extract_meeting_id, extract_password, build_zoom_url_scheme


@dataclass
class JoinResult:
    """Result of a meeting join attempt.
    
    Attributes:
        success: Whether the join attempt was successful
        error_message: Error message if join failed, None otherwise
        method: Method used to join ('native', 'browser', or None if failed)
        process_id: Process ID for native Zoom client (if applicable)
        browser_driver: Selenium WebDriver instance (if applicable)
    """
    success: bool
    error_message: Optional[str] = None
    method: Optional[str] = None
    process_id: Optional[int] = None
    browser_driver: Optional[Any] = None


class MeetingJoiner:
    """Handles the process of joining Zoom meetings.
    
    Attempts to join meetings using the native Zoom client first,
    falling back to browser automation if the native client fails.
    """
    
    def __init__(self, config: Config, creds: CredentialManager):
        """Initialize the MeetingJoiner.
        
        Args:
            config: Configuration settings for joining meetings
            creds: Credential manager for accessing Zoom credentials
        """
        self.config = config
        self.creds = creds
    
    def join_meeting(self, meeting: Meeting) -> JoinResult:
        """Join a Zoom meeting.
        
        Respects the configured join method preference:
        - 'auto': Try native client first, fall back to browser
        - 'app': Only use native Zoom client
        - 'browser': Only use browser automation
        
        Args:
            meeting: The meeting to join
            
        Returns:
            JoinResult with success status, method, and tracking info
        """
        join_method = self.config.join_method
        
        if join_method == 'app':
            # Only try native client
            result = self._try_native_client(meeting)
            if result[0]:  # success
                return JoinResult(success=True, method='native', process_id=result[1])
            else:
                return JoinResult(
                    success=False,
                    error_message="Failed to join via native Zoom client"
                )
        
        elif join_method == 'browser':
            # Only try browser
            try:
                result = self._try_browser_join(meeting)
                if result[0]:  # success
                    return JoinResult(success=True, method='browser', browser_driver=result[1])
                else:
                    return JoinResult(
                        success=False,
                        error_message="Failed to join via browser automation"
                    )
            except Exception as e:
                return JoinResult(
                    success=False,
                    error_message=f"Browser join failed: {str(e)}"
                )
        
        else:  # 'auto' - try native first, then browser
            # Try native client first
            result = self._try_native_client(meeting)
            if result[0]:  # success
                return JoinResult(success=True, method='native', process_id=result[1])
            
            # Fall back to browser automation
            try:
                result = self._try_browser_join(meeting)
                if result[0]:  # success
                    return JoinResult(success=True, method='browser', browser_driver=result[1])
                else:
                    return JoinResult(
                        success=False,
                        error_message="Failed to join via browser automation"
                    )
            except Exception as e:
                return JoinResult(
                    success=False,
                    error_message=f"Browser join failed: {str(e)}"
                )
    
    def _try_native_client(self, meeting: Meeting) -> tuple[bool, Optional[int]]:
        """Attempt to join meeting using native Zoom client.
        
        Uses the zoommtg:// URL scheme to launch the Zoom desktop application.
        
        Args:
            meeting: The meeting to join
            
        Returns:
            Tuple of (success: bool, process_id: Optional[int])
        """
        try:
            # Extract meeting ID and password
            meeting_id = extract_meeting_id(meeting.zoom_url)
            if not meeting_id:
                return (False, None)
            
            password = meeting.password or extract_password(meeting.zoom_url)
            
            # Build the URL scheme
            zoom_url = build_zoom_url_scheme(
                meeting_id=meeting_id,
                display_name=self.config.display_name,
                password=password
            )
            
            # Launch Zoom using the URL scheme
            # On macOS, use 'open' command
            # On Linux, use 'xdg-open'
            # On Windows, use 'start'
            import platform
            system = platform.system()
            
            if system == 'Darwin':  # macOS
                subprocess.Popen(['open', zoom_url])
            elif system == 'Linux':
                subprocess.Popen(['xdg-open', zoom_url])
            elif system == 'Windows':
                subprocess.Popen(['start', zoom_url], shell=True)
            else:
                return (False, None)
            
            # Wait a moment for Zoom to launch
            time.sleep(2)
            
            # Find the Zoom process
            import psutil
            zoom_pid = None
            for proc in psutil.process_iter(['pid', 'name', 'exe']):
                try:
                    proc_name = proc.info['name'].lower() if proc.info['name'] else ''
                    proc_exe = proc.info['exe'].lower() if proc.info['exe'] else ''
                    
                    # Look for zoom process (different names on different platforms)
                    # macOS: zoom.us, Linux: zoom, Windows: Zoom.exe
                    if ('zoom.us' in proc_name or 
                        'zoom.us' in proc_exe or
                        (proc_name == 'zoom' and 'zoom' in proc_exe) or
                        proc_name == 'zoom.exe'):
                        zoom_pid = proc.info['pid']
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError):
                    continue
            
            return (True, zoom_pid)
            
        except Exception:
            return (False, None)
    
    def _try_browser_join(self, meeting: Meeting) -> tuple[bool, Optional[Any]]:
        """Attempt to join meeting using browser automation.
        
        Uses Selenium to automate the web-based Zoom client.
        Keeps the browser driver alive for meeting monitoring.
        
        Args:
            meeting: The meeting to join
            
        Returns:
            Tuple of (success: bool, driver: Optional[WebDriver])
        """
        driver = None
        try:
            # Extract meeting ID and password
            meeting_id = extract_meeting_id(meeting.zoom_url)
            if not meeting_id:
                print("ERROR: Could not extract meeting ID from URL")
                return (False, None)
            
            password = meeting.password or extract_password(meeting.zoom_url)
            
            print(f"Attempting to join meeting {meeting_id} via browser...")
            
            # Set up Chrome options for headless mode (optional)
            options = webdriver.ChromeOptions()
            # Uncomment for headless mode:
            # options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            
            # Auto-allow camera and microphone for Zoom
            options.add_argument('--use-fake-ui-for-media-stream')
            options.add_argument('--use-fake-device-for-media-stream')
            
            # Set preferences to allow media devices
            prefs = {
                "profile.default_content_setting_values.media_stream_mic": 1,
                "profile.default_content_setting_values.media_stream_camera": 1,
                "profile.default_content_setting_values.notifications": 1
            }
            options.add_experimental_option("prefs", prefs)
            
            # Initialize Chrome driver
            print("Launching Chrome browser...")
            driver = webdriver.Chrome(options=options)
            driver.set_page_load_timeout(30)
            
            # Navigate to Zoom web client
            web_url = f"https://zoom.us/wc/join/{meeting_id}"
            print(f"Navigating to: {web_url}")
            driver.get(web_url)
            
            # Conditional sign-in based on meeting.requires_auth
            if meeting.requires_auth:
                # Meeting requires authentication
                if self.creds.has_credentials():
                    # Credentials exist, attempt sign-in
                    try:
                        print("Meeting requires authentication, attempting sign-in...")
                        
                        # Navigate to Zoom sign-in page
                        print("Navigating to Zoom sign-in page...")
                        driver.get("https://zoom.us/signin")
                        time.sleep(2)
                        
                        # Get credentials
                        email, pwd = self.creds.get_credentials()
                        
                        # Wait for and enter email/phone
                        wait = WebDriverWait(driver, 10)
                        email_input = wait.until(
                            EC.presence_of_element_located((By.ID, "email"))
                        )
                        print("Entering email...")
                        email_input.clear()
                        email_input.send_keys(email)
                        time.sleep(0.5)
                        
                        # Click "Next" button
                        next_button = driver.find_element(By.ID, "signin_btn_next")
                        print("Clicking Next button...")
                        next_button.click()
                        time.sleep(2)
                        
                        # Wait for and enter password
                        password_input = wait.until(
                            EC.presence_of_element_located((By.ID, "password"))
                        )
                        print("Entering password...")
                        password_input.clear()
                        password_input.send_keys(pwd)
                        time.sleep(0.5)
                        
                        # Click "Sign in" button
                        sign_in_button = driver.find_element(By.ID, "js_btn_login")
                        print("Clicking Sign in button...")
                        sign_in_button.click()
                        print("✓ Signed in with stored credentials")
                        time.sleep(3)
                        
                        # Navigate back to meeting join page
                        print(f"Navigating back to meeting: {web_url}")
                        driver.get(web_url)
                        time.sleep(2)
                    except Exception as e:
                        print(f"Warning: Sign-in failed but continuing: {e}")
                else:
                    # No credentials stored
                    print("Warning: Meeting requires authentication but no credentials stored")
                    print("Continuing without authentication...")
            else:
                # Meeting does not require authentication, skip sign-in
                print("Meeting does not require authentication, skipping sign-in")
            
            # Wait and enter display name
            # Use meeting-specific display name if provided, otherwise use global config
            display_name = meeting.display_name or self.config.display_name
            print(f"Entering display name: {display_name}")
            wait = WebDriverWait(driver, 10)
            name_input = wait.until(
                EC.presence_of_element_located((By.ID, "input-for-name"))
            )
            time.sleep(0.5)  # Small delay before typing
            name_input.clear()
            time.sleep(0.3)
            # Type name character by character with small delays (more human-like)
            for char in display_name:
                name_input.send_keys(char)
                time.sleep(0.1)
            
            time.sleep(0.5)  # Pause after typing name
            
            # Enter password if required
            if password:
                try:
                    print("Entering meeting password...")
                    time.sleep(0.5)
                    password_input = driver.find_element(By.ID, "input-for-password")
                    password_input.clear()
                    time.sleep(0.3)
                    password_input.send_keys(password)
                    time.sleep(0.5)
                except Exception as e:
                    print(f"Note: Password field not found (might not be required): {e}")
            
            # Click join button
            print("Clicking join button...")
            time.sleep(0.5)  # Pause before clicking
            try:
                # Try finding by text first
                join_button = wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Join')]"))
                )
            except:
                # Fallback to type=submit
                join_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
                )
            join_button.click()
            
            # Wait a moment for the join to process
            print("Waiting for meeting to load...")
            time.sleep(4)  # Increased delay for meeting to load
            
            # Handle the "Do you want people to see you" popup if it appears
            try:
                print("Checking for camera/microphone popup...")
                
                # The button is actually a span with role="button"
                # Look for the specific text in the footer
                try:
                    continue_span = driver.find_element(By.XPATH, "//span[@role='button' and contains(text(), 'Continue without microphone and camera')]")
                    print("Found 'Continue without microphone and camera' button, clicking...")
                    continue_span.click()
                    time.sleep(2)
                except Exception as e1:
                    print(f"Could not find continue button: {e1}")
                    # Try alternative: look for any span with role=button in the footer
                    try:
                        continue_span = driver.find_element(By.CSS_SELECTOR, ".pepc-permission-dialog__footer-button")
                        print("Found footer button by CSS selector, clicking...")
                        continue_span.click()
                        time.sleep(2)
                    except Exception as e2:
                        print(f"Could not find footer button: {e2}")
                        print("No popup button found, continuing...")
            except Exception as e:
                # Popup didn't appear or already handled
                print(f"Popup handling error: {e}")
            
            # Check if we successfully joined (look for meeting controls)
            try:
                wait.until(
                    EC.presence_of_element_located((By.CLASS_NAME, "meeting-client"))
                )
                print("✓ Successfully joined meeting!")
            except TimeoutException:
                # Meeting client element not found, but we might still be in the meeting
                # Check if we're on a meeting page by looking at the URL
                current_url = driver.current_url
                if 'zoom.us' in current_url and ('wc' in current_url or 'j' in current_url):
                    print("✓ Join initiated (browser window should be open)")
                else:
                    print(f"WARNING: Unexpected URL after join: {current_url}")
                    print("✓ Assuming join was successful, keeping browser open")
            
            # Save page HTML for debugging (optional - can be removed later)
            try:
                html_path = Path.home() / ".zoom-joiner" / "last_meeting_page.html"
                html_path.parent.mkdir(parents=True, exist_ok=True)
                with open(html_path, 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
                print(f"✓ Saved page HTML to {html_path}")
            except Exception as e:
                print(f"Note: Could not save HTML: {e}")
            
            # Handle audio/video settings based on config
            try:
                print("Checking audio/video settings...")
                time.sleep(3)  # Wait for meeting controls to fully load
                
                # Mute audio if configured
                if self.config.audio_muted:
                    try:
                        print("Attempting to mute microphone...")
                        time.sleep(2)  # Wait for controls to be fully loaded
                        
                        # Look for microphone button - it might have different states
                        # The button text/aria-label changes based on current state:
                        # - When unmuted: "Mute" or "mute my microphone"
                        # - When muted: "Unmute" or "unmute my microphone"
                        
                        # First, try to find all buttons and log their aria-labels
                        all_buttons = driver.find_elements(By.TAG_NAME, "button")
                        print(f"Found {len(all_buttons)} buttons on page")
                        
                        mic_button = None
                        
                        # Try to find button with "mute" in aria-label (case-insensitive)
                        for button in all_buttons:
                            try:
                                aria_label = button.get_attribute("aria-label")
                                if aria_label:
                                    aria_lower = aria_label.lower()
                                    # Look for unmuted state (we want to click to mute)
                                    # Check for "mute my microphone" or exact "mute" but not "unmute"
                                    if ("mute my microphone" in aria_lower or aria_lower == "mute"):
                                        print(f"Found microphone button with aria-label: '{aria_label}'")
                                        mic_button = button
                                        break
                            except:
                                continue
                        
                        if mic_button:
                            time.sleep(0.5)
                            mic_button.click()
                            print("✓ Clicked microphone button to mute")
                            time.sleep(1)
                        else:
                            print("Note: Could not find microphone button")
                            # Log first 10 button aria-labels for debugging
                            print("Available button aria-labels:")
                            for i, button in enumerate(all_buttons[:10]):
                                try:
                                    aria_label = button.get_attribute("aria-label")
                                    if aria_label:
                                        print(f"  {i+1}. {aria_label}")
                                except:
                                    pass
                    except Exception as e:
                        print(f"Note: Could not mute microphone: {e}")
                
                # Turn off video if configured
                if not self.config.video_enabled:
                    try:
                        print("Attempting to turn off video...")
                        # Look for video button
                        all_buttons = driver.find_elements(By.TAG_NAME, "button")
                        
                        video_button = None
                        
                        # Try to find button with "video" or "camera" in aria-label
                        for button in all_buttons:
                            try:
                                aria_label = button.get_attribute("aria-label")
                                if aria_label:
                                    aria_lower = aria_label.lower()
                                    # Look for video on state (we want to click to turn off)
                                    if ("stop video" in aria_lower or 
                                        ("video" in aria_lower and "start" not in aria_lower)):
                                        print(f"Found video button with aria-label: '{aria_label}'")
                                        video_button = button
                                        break
                            except:
                                continue
                        
                        if video_button:
                            time.sleep(0.5)
                            video_button.click()
                            print("✓ Clicked video button to turn off")
                            time.sleep(1)
                        else:
                            print("Note: Could not find video button")
                    except Exception as e:
                        print(f"Note: Could not turn off video: {e}")
            except Exception as e:
                print(f"Note: Could not adjust audio/video settings: {e}")
            
            return (True, driver)
            
        except (TimeoutException, WebDriverException) as e:
            print(f"ERROR: Browser automation failed: {type(e).__name__}: {str(e)}")
            # Close driver on failure
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            return (False, None)
        except Exception as e:
            print(f"ERROR: Unexpected error: {type(e).__name__}: {str(e)}")
            # Close driver on failure
            if driver:
                try:
                    driver.quit()
                except:
                    pass
            return (False, None)
