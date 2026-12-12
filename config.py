"""Settings shared across the whole app, kept in one place."""

DB_FILE = "steam_login_file.db"

STEAM_API_URL = "https://api.steampowered.com"
REQUEST_TIMEOUT = 10  # seconds to wait for Steam before giving up

MAX_ACTIVITIES = 20  # how many recent activities are kept per user.

# How often (in milliseconds) the library screen checks for changes
CURRENT_GAME_POLL_MS = 5_000
FRIEND_ACTIVITY_POLL_MS = 30_000
ACTIVITY_REFRESH_MS = 60_000
