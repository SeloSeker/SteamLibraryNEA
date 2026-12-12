# Steam Game Library

A desktop app (Python + Tkinter) that shows your Steam library, playtime and achievements in one place, and lets you add your own non-Steam games with achievements and a play-time stopwatch.

## Features

- Log in with a Steam API key and Steam ID; the key is stored only as a salted PBKDF2-HMAC-SHA256 hash
- Game list with total playtime and total achievements
- Search games and achievements with a hand-written binary search
- Sort by name, playtime or last played with a hand-written merge sort
- Achievements for each Steam game, showing which friends also unlocked them
- Custom games: add or remove, create achievements, time sessions with a stopwatch
- Live feed of your and your friends' activity, and a friends list with online status

## Running it

```
pip install -r requirements.txt
python main.py
```

You need a Steam Web API key from https://steamcommunity.com/dev and your 17-digit Steam ID.

## Project structure

| File | What it does |
| --- | --- |
| `main.py` | Starts the app and switches between the login and library screens |
| `config.py` | Settings: database file, Steam URL, polling intervals |
| `steam_api.py` | All requests to the Steam Web API |
| `database.py` | All SQLite queries |
| `algorithms.py` | Binary search and merge sort |
| `utils.py` | API-key hashing, and formatting of playtime and dates |
| `ui/login_frame.py` | Login screen |
| `ui/library_frame.py` | Main library screen |
| `ui/achievements_frame.py` | Achievements view for a Steam game |
| `ui/custom_game_window.py` | Options and stopwatch for custom games |

The screens never run SQL or call Steam directly; they call functions in `database.py` and `steam_api.py`. That keeps each file focused on one job.

## How the Steam calls work

The Steam Web API is a REST API: each kind of data has its own URL. For example, `GetOwnedGames` returns a player's games. `steam_api.py` sends an HTTP GET request to that URL with the API key and the Steam ID as parameters. Steam replies with JSON, which becomes Python dictionaries. If the key is wrong, Steam replies with HTTP 401 or 403, and the app shows an "invalid key" error.
