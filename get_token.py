import os

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/calendar.events",
]

client_id = os.getenv("GOOGLE_CALENDAR_CLIENT_ID")
client_secret = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET")
if not client_id or not client_secret:
    raise SystemExit("Set GOOGLE_CALENDAR_CLIENT_ID and GOOGLE_CALENDAR_CLIENT_SECRET in .env")

client_config = {
    "installed": {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uris": ["http://localhost"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
    }
}

flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
creds = flow.run_local_server(port=0, access_type='offline', prompt='consent')

token = creds.refresh_token
print("\nDone! Refresh token:")
print(token)

with open("refresh_token.txt", "w") as f:
    f.write(token)
print("\nAlso saved to refresh_token.txt")
