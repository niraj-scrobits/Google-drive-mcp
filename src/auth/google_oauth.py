"""Google OAuth 2.0 authentication and Drive API client.

This module handles OAuth authentication with Google Drive API,
token management (load, refresh, save), and provides an initialized
Drive service client.

Port of: src/google/googleClient.ts
"""

import json
import os
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build, Resource

from ..config.settings import get_settings


class GoogleDriveClient:
    """Google Drive API client with OAuth 2.0 authentication."""

    def __init__(self, settings=None):
        """Initialize the Drive client.

        Args:
            settings: Optional Settings instance. If None, uses global settings.
        """
        self.settings = settings or get_settings()
        self.credentials: Optional[Credentials] = None
        self._drive_service: Optional[Resource] = None
        self._load_credentials()

    def _load_credentials(self) -> None:
        """Load credentials from token file."""
        token_path = self.settings.token_path

        if not token_path.exists():
            raise FileNotFoundError(
                f"Token file not found at {token_path}. "
                "Please run 'python -m src.scripts.generate_token' first."
            )

        try:
            with open(token_path, "r") as token_file:
                token_data = json.load(token_file)

            # Create credentials from token data
            self.credentials = Credentials(
                token=token_data.get("access_token"),
                refresh_token=token_data.get("refresh_token"),
                token_uri="https://oauth2.googleapis.com/token",
                client_id=self.settings.client_id,
                client_secret=self.settings.client_secret,
                scopes=["https://www.googleapis.com/auth/drive.readonly"],
            )

            # Set expiry if available
            if "expiry_date" in token_data:
                # Note: Python's google-auth uses expiry (datetime) not expiry_date (timestamp)
                # We'll let it auto-refresh if needed
                pass

        except Exception as e:
            raise RuntimeError(f"Failed to load credentials from {token_path}: {e}")

    def _refresh_credentials(self) -> None:
        """Refresh credentials if expired."""
        if self.credentials and self.credentials.expired and self.credentials.refresh_token:
            try:
                self.credentials.refresh(Request())
                self._save_credentials()
            except Exception as e:
                raise RuntimeError(f"Failed to refresh credentials: {e}")

    def _save_credentials(self) -> None:
        """Save credentials to token file."""
        if not self.credentials:
            return

        token_data = {
            "access_token": self.credentials.token,
            "refresh_token": self.credentials.refresh_token,
            "token_uri": self.credentials.token_uri,
            "client_id": self.credentials.client_id,
            "client_secret": self.credentials.client_secret,
            "scopes": self.credentials.scopes,
        }

        # Add expiry if available
        if self.credentials.expiry:
            token_data["expiry_date"] = int(self.credentials.expiry.timestamp() * 1000)

        try:
            with open(self.settings.token_path, "w") as token_file:
                json.dump(token_data, token_file, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save credentials: {e}")

    def get_drive_service(self) -> Resource:
        """Get authenticated Google Drive service.

        Returns:
            Google Drive API service resource.

        Raises:
            RuntimeError: If credentials are not valid or cannot be refreshed.
        """
        # Refresh credentials if needed
        if self.credentials:
            self._refresh_credentials()

        # Create or return cached service
        if self._drive_service is None:
            if not self.credentials or not self.credentials.valid:
                raise RuntimeError("Invalid credentials. Please re-authenticate.")

            self._drive_service = build("drive", "v3", credentials=self.credentials)

        return self._drive_service


# Global client instance
_drive_client: Optional[GoogleDriveClient] = None


def get_drive_client(settings=None) -> GoogleDriveClient:
    """Get or create global Drive client instance.

    Args:
        settings: Optional Settings instance.

    Returns:
        GoogleDriveClient instance.
    """
    global _drive_client
    if _drive_client is None:
        _drive_client = GoogleDriveClient(settings)
    return _drive_client


def get_drive_service(settings=None) -> Resource:
    """Get authenticated Google Drive service.

    Convenience function that creates/retrieves the client and returns the service.

    Args:
        settings: Optional Settings instance.

    Returns:
        Google Drive API service resource.
    """
    client = get_drive_client(settings)
    return client.get_drive_service()
