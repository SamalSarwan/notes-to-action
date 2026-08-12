"""
One-time interactive OAuth consent for Google Tasks access. Writes a local
token.json that the backend then reads/refreshes on its own.
Usage: uv run python setup_google_auth.py
"""

from google_auth_oauthlib.flow import InstalledAppFlow

from app.core.config import get_settings
from app.services.google_tasks_client import SCOPES


def main() -> None:
    settings = get_settings()
    flow = InstalledAppFlow.from_client_secrets_file(settings.google_credentials_path, SCOPES)
    # prompt="consent" forces Google to reissue a refresh_token every run, even
    # if this account already granted access before (Google otherwise only
    # returns a refresh_token on the very first consent for a given client +
    # scope combination).
    credentials = flow.run_local_server(port=0, access_type="offline", prompt="consent")

    with open(settings.google_token_path, "w", encoding="utf-8") as f:
        f.write(credentials.to_json())

    print(f"Authorization complete. Wrote {settings.google_token_path}")


if __name__ == "__main__":
    main()
