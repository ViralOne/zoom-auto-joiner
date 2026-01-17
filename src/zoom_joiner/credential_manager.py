"""Credential management for secure storage of Zoom credentials."""

import keyring
from keyring.errors import KeyringError


class CredentialManager:
    """Manages secure storage and retrieval of Zoom credentials using system keychain.
    
    Uses the system keychain (macOS Keychain, Windows Credential Manager, Linux Secret Service)
    to securely store Zoom account credentials. Credentials are encrypted by the operating system.
    """
    
    SERVICE_NAME = "zoom-auto-joiner"
    EMAIL_KEY = "email"
    PASSWORD_KEY = "password"
    
    def store_credentials(self, email: str, password: str) -> None:
        """Store Zoom credentials securely in the system keychain.
        
        Args:
            email: Zoom account email address
            password: Zoom account password
            
        Raises:
            ValueError: If email or password is empty
            KeyringError: If keychain access fails
        """
        if not email or not email.strip():
            raise ValueError("Email cannot be empty")
        if not password:
            raise ValueError("Password cannot be empty")
        
        try:
            # Store email as the username and password separately
            keyring.set_password(self.SERVICE_NAME, self.EMAIL_KEY, email)
            keyring.set_password(self.SERVICE_NAME, self.PASSWORD_KEY, password)
        except KeyringError as e:
            raise KeyringError(f"Failed to store credentials: {e}") from e
    
    def get_credentials(self) -> tuple[str, str] | None:
        """Retrieve Zoom credentials from the system keychain.
        
        Returns:
            Tuple of (email, password) if credentials exist, None otherwise
            
        Raises:
            KeyringError: If keychain access fails
        """
        try:
            email = keyring.get_password(self.SERVICE_NAME, self.EMAIL_KEY)
            password = keyring.get_password(self.SERVICE_NAME, self.PASSWORD_KEY)
            
            # Return None if either credential is missing
            if email is None or password is None:
                return None
            
            return (email, password)
        except KeyringError as e:
            raise KeyringError(f"Failed to retrieve credentials: {e}") from e
    
    def delete_credentials(self) -> None:
        """Remove Zoom credentials from the system keychain.
        
        Raises:
            KeyringError: If keychain access fails
        """
        try:
            # Attempt to delete both email and password
            # Don't fail if credentials don't exist
            try:
                keyring.delete_password(self.SERVICE_NAME, self.EMAIL_KEY)
            except keyring.errors.PasswordDeleteError:
                pass  # Credential doesn't exist, that's fine
            
            try:
                keyring.delete_password(self.SERVICE_NAME, self.PASSWORD_KEY)
            except keyring.errors.PasswordDeleteError:
                pass  # Credential doesn't exist, that's fine
        except KeyringError as e:
            raise KeyringError(f"Failed to delete credentials: {e}") from e
    
    def has_credentials(self) -> bool:
        """Check if Zoom credentials exist in the system keychain.
        
        Returns:
            True if both email and password are stored, False otherwise
            
        Raises:
            KeyringError: If keychain access fails
        """
        try:
            email = keyring.get_password(self.SERVICE_NAME, self.EMAIL_KEY)
            password = keyring.get_password(self.SERVICE_NAME, self.PASSWORD_KEY)
            
            # Both must exist for credentials to be considered present
            return email is not None and password is not None
        except KeyringError as e:
            raise KeyringError(f"Failed to check credentials: {e}") from e
