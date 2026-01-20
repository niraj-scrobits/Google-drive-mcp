"""OAuth token generator script.

Starts a local HTTP server, opens browser for Google authentication,
captures authorization code, and saves tokens to token.json.

Port of: src/scripts/tokenGenerator.ts
"""

import json
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials

from ..config.settings import get_settings


class CallbackHandler(BaseHTTPRequestHandler):
    """HTTP request handler for OAuth callback."""

    authorization_code: str = None

    def do_GET(self):
        """Handle GET request from OAuth callback."""
        # Parse query parameters
        query_components = parse_qs(urlparse(self.path).query)
        code = query_components.get("code")

        if code:
            CallbackHandler.authorization_code = code[0]

            # Send success response
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(
                b"<h1>Authentication successful!</h1><p>You can close this tab.</p>"
            )
        else:
            # Send error response
            self.send_response(400)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Authentication failed!</h1><p>No code received.</p>")

    def log_message(self, format, *args):
        """Suppress HTTP server logs."""
        pass


def main():
    """Generate OAuth token using browser flow."""
    settings = get_settings()

    # OAuth configuration
    client_config = {
        "installed": {
            "client_id": settings.client_id,
            "client_secret": settings.client_secret,
            "redirect_uris": [settings.redirect_uri],
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }

    # Create OAuth flow
    flow = Flow.from_client_config(
        client_config,
        scopes=["https://www.googleapis.com/auth/drive.readonly"],
        redirect_uri=settings.redirect_uri,
    )

    # Generate authorization URL
    auth_url, _ = flow.authorization_url(
        access_type="offline", include_granted_scopes="true"
    )

    # Extract port from redirect URI
    port = int(urlparse(settings.redirect_uri).port or 3000)

    # Start local server
    server = HTTPServer(("localhost", port), CallbackHandler)

    print(f"Server listening on {settings.redirect_uri}")
    print(f"Opening browser for authentication...")

    # Open browser
    webbrowser.open(auth_url)

    # Wait for one request (the callback)
    server.handle_request()

    # Get authorization code
    if not CallbackHandler.authorization_code:
        print("Error: No authorization code received")
        return

    # Exchange code for tokens
    try:
        flow.fetch_token(code=CallbackHandler.authorization_code)
        credentials = flow.credentials

        # Prepare token data
        token_data = {
            "access_token": credentials.token,
            "refresh_token": credentials.refresh_token,
            "token_uri": credentials.token_uri,
            "client_id": credentials.client_id,
            "client_secret": credentials.client_secret,
            "scopes": credentials.scopes,
        }

        # Add expiry if available
        if credentials.expiry:
            token_data["expiry_date"] = int(credentials.expiry.timestamp() * 1000)

        # Save to file
        token_path = settings.token_path
        with open(token_path, "w") as token_file:
            json.dump(token_data, token_file, indent=2)

        print(f"Token stored to {token_path}")

    except Exception as e:
        print(f"Error retrieving access token: {e}")


if __name__ == "__main__":
    main()
