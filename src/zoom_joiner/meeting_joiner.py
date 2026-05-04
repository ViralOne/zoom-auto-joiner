"""Meeting joiner for automatically launching Zoom meetings."""

import os
import platform
import subprocess
import time
from dataclasses import dataclass
from typing import Optional, Any

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

from .models import Meeting, Config
from .credential_manager import CredentialManager
from .zoom_utils import extract_meeting_id, extract_password, build_zoom_url_scheme
from .logger import get_logger


@dataclass
class JoinResult:
    """Result of a meeting join attempt."""
    success: bool
    error_message: Optional[str] = None
    method: Optional[str] = None
    process_id: Optional[int] = None
    browser_driver: Optional[Any] = None


class MeetingJoiner:
    """Handles the process of joining Zoom meetings."""

    def __init__(self, config: Config, creds: CredentialManager):
        self.config = config
        self.creds = creds
        self.logger = get_logger()

    def join_meeting(self, meeting: Meeting) -> JoinResult:
        """Join a Zoom meeting respecting configured join method."""
        join_method = self.config.join_method

        if join_method == 'app':
            result = self._try_native_client(meeting)
            if result[0]:
                return JoinResult(success=True, method='native', process_id=result[1])
            return JoinResult(success=False, error_message="Failed to join via native Zoom client")

        elif join_method == 'browser':
            return self._attempt_browser(meeting)

        else:  # 'auto'
            result = self._try_native_client(meeting)
            if result[0]:
                return JoinResult(success=True, method='native', process_id=result[1])
            return self._attempt_browser(meeting)

    def _attempt_browser(self, meeting: Meeting) -> JoinResult:
        try:
            result = self._try_browser_join(meeting)
            if result[0]:
                return JoinResult(success=True, method='browser', browser_driver=result[1])
            return JoinResult(success=False, error_message="Failed to join via browser automation")
        except Exception as e:
            return JoinResult(success=False, error_message=f"Browser join failed: {e}")

    def _try_native_client(self, meeting: Meeting) -> tuple[bool, Optional[int]]:
        """Attempt to join meeting using native Zoom client."""
        try:
            meeting_id = extract_meeting_id(meeting.zoom_url)
            if not meeting_id:
                return (False, None)

            password = meeting.password or extract_password(meeting.zoom_url)
            zoom_url = build_zoom_url_scheme(
                meeting_id=meeting_id,
                display_name=self.config.display_name,
                password=password,
            )

            system = platform.system()
            if system == 'Darwin':
                subprocess.Popen(['open', zoom_url])
            elif system == 'Linux':
                subprocess.Popen(['xdg-open', zoom_url])
            elif system == 'Windows':
                os.startfile(zoom_url)  # safe, no shell=True
            else:
                return (False, None)

            time.sleep(2)

            import psutil
            zoom_pid = None
            for proc in psutil.process_iter(['pid', 'name', 'exe']):
                try:
                    proc_name = (proc.info['name'] or '').lower()
                    proc_exe = (proc.info['exe'] or '').lower()
                    if ('zoom.us' in proc_name or 'zoom.us' in proc_exe
                            or (proc_name == 'zoom' and 'zoom' in proc_exe)
                            or proc_name == 'zoom.exe'):
                        zoom_pid = proc.info['pid']
                        break
                except (psutil.NoSuchProcess, psutil.AccessDenied, KeyError):
                    continue

            return (True, zoom_pid)
        except Exception:
            return (False, None)

    def _try_browser_join(self, meeting: Meeting) -> tuple[bool, Optional[Any]]:
        """Attempt to join meeting using browser automation."""
        driver = None
        try:
            meeting_id = extract_meeting_id(meeting.zoom_url)
            if not meeting_id:
                self.logger.error("Could not extract meeting ID from URL")
                return (False, None)

            password = meeting.password or extract_password(meeting.zoom_url)
            self.logger.info(f"Attempting to join meeting {meeting_id} via browser...")

            options = webdriver.ChromeOptions()
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--use-fake-ui-for-media-stream')
            options.add_argument('--use-fake-device-for-media-stream')
            options.add_experimental_option("prefs", {
                "profile.default_content_setting_values.media_stream_mic": 1,
                "profile.default_content_setting_values.media_stream_camera": 1,
                "profile.default_content_setting_values.notifications": 1,
            })

            self.logger.info("Launching Chrome browser...")
            driver = webdriver.Chrome(options=options)
            driver.set_page_load_timeout(30)

            web_url = f"https://zoom.us/wc/join/{meeting_id}"
            self.logger.info(f"Navigating to: {web_url}")
            driver.get(web_url)

            # Conditional sign-in
            if meeting.requires_auth:
                self._handle_sign_in(driver)
                driver.get(web_url)
                time.sleep(2)
            else:
                self.logger.info("Meeting does not require authentication, skipping sign-in")

            # Enter display name
            display_name = meeting.display_name or self.config.display_name
            self.logger.info(f"Entering display name: {display_name}")
            wait = WebDriverWait(driver, 10)
            name_input = wait.until(EC.presence_of_element_located((By.ID, "input-for-name")))
            time.sleep(0.5)
            name_input.clear()
            time.sleep(0.3)
            for char in display_name:
                name_input.send_keys(char)
                time.sleep(0.1)
            time.sleep(0.5)

            # Enter password if required
            if password:
                try:
                    self.logger.info("Entering meeting password...")
                    time.sleep(0.5)
                    password_input = driver.find_element(By.ID, "input-for-password")
                    password_input.clear()
                    time.sleep(0.3)
                    password_input.send_keys(password)
                    time.sleep(0.5)
                except Exception as e:
                    self.logger.debug(f"Password field not found (might not be required): {e}")

            # Click join button
            self.logger.info("Clicking join button...")
            time.sleep(0.5)
            try:
                join_button = wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Join')]"))
                )
            except Exception:
                join_button = wait.until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[type='submit']"))
                )
            join_button.click()

            self.logger.info("Waiting for meeting to load...")
            time.sleep(4)

            # Handle camera/microphone popup
            self._dismiss_media_popup(driver)

            # Check if we successfully joined
            try:
                wait.until(EC.presence_of_element_located((By.CLASS_NAME, "meeting-client")))
                self.logger.info("Successfully joined meeting!")
            except TimeoutException:
                current_url = driver.current_url
                if 'zoom.us' in current_url and ('wc' in current_url or 'j' in current_url):
                    self.logger.info("Join initiated (browser window should be open)")
                else:
                    self.logger.warning(f"Unexpected URL after join: {current_url}")

            # Handle audio/video settings
            self._configure_audio_video(driver)

            return (True, driver)

        except (TimeoutException, WebDriverException) as e:
            self.logger.error(f"Browser automation failed: {type(e).__name__}: {e}")
            self._safe_quit_driver(driver)
            return (False, None)
        except Exception as e:
            self.logger.error(f"Unexpected error: {type(e).__name__}: {e}")
            self._safe_quit_driver(driver)
            return (False, None)

    def _handle_sign_in(self, driver) -> None:
        """Attempt Zoom sign-in if credentials are available."""
        if self.creds.has_credentials():
            try:
                self.logger.info("Meeting requires authentication, attempting sign-in...")
                driver.get("https://zoom.us/signin")
                time.sleep(2)

                email, pwd = self.creds.get_credentials()
                wait = WebDriverWait(driver, 10)

                email_input = wait.until(EC.presence_of_element_located((By.ID, "email")))
                self.logger.info("Entering email...")
                email_input.clear()
                email_input.send_keys(email)
                time.sleep(0.5)

                next_button = driver.find_element(By.ID, "signin_btn_next")
                next_button.click()
                time.sleep(2)

                password_input = wait.until(EC.presence_of_element_located((By.ID, "password")))
                password_input.clear()
                password_input.send_keys(pwd)
                time.sleep(0.5)

                sign_in_button = driver.find_element(By.ID, "js_btn_login")
                sign_in_button.click()
                self.logger.info("Signed in with stored credentials")
                time.sleep(3)
            except Exception as e:
                self.logger.warning(f"Sign-in failed but continuing: {e}")
        else:
            self.logger.warning("Meeting requires authentication but no credentials stored")
            self.logger.info("Continuing without authentication...")

    def _dismiss_media_popup(self, driver) -> None:
        """Dismiss the camera/microphone permission popup if present."""
        try:
            try:
                span = driver.find_element(
                    By.XPATH,
                    "//span[@role='button' and contains(text(), 'Continue without microphone and camera')]",
                )
                span.click()
                time.sleep(2)
            except Exception:
                try:
                    span = driver.find_element(By.CSS_SELECTOR, ".pepc-permission-dialog__footer-button")
                    span.click()
                    time.sleep(2)
                except Exception:
                    pass
        except Exception:
            pass

    def _configure_audio_video(self, driver) -> None:
        """Mute audio / disable video based on config."""
        try:
            time.sleep(3)
            if self.config.audio_muted:
                self._click_button_by_aria(driver, ["mute my microphone", "mute"], exclude=["unmute"])
            if not self.config.video_enabled:
                self._click_button_by_aria(driver, ["stop video"], exclude=["start video"])
        except Exception as e:
            self.logger.debug(f"Could not adjust audio/video settings: {e}")

    def _click_button_by_aria(self, driver, labels: list[str], exclude: list[str] | None = None) -> None:
        """Click a button matching one of the aria-label patterns."""
        exclude = exclude or []
        for button in driver.find_elements(By.TAG_NAME, "button"):
            try:
                aria = (button.get_attribute("aria-label") or "").lower()
                if any(l in aria for l in labels) and not any(e in aria for e in exclude):
                    button.click()
                    self.logger.info(f"Clicked button with aria-label containing '{aria}'")
                    return
            except Exception:
                continue
        self.logger.debug(f"No button found matching {labels}")

    @staticmethod
    def _safe_quit_driver(driver) -> None:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass
