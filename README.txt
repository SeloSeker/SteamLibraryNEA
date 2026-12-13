Steam Game Library
==================

Started this as my A level computer science NEA. its a desktop app (Python + tkinter)
that shows your whole Steam library, playtime and achievements in one place, and you
can add your own non steam games too with achievements and a stopwatch to track
how long you play them.


What it does
------------
- Log in with your steam api key + Steam ID (the key gets hashed with PBKDF2, never
  saved as plain text)
- shows all your games with total playtime and total achievements
- Search games/achievements (wrote my own Binary Search for this)
- sort by name, playtime or last played (my own merge sort)
- click a Steam game to see your achievements + which friends have them too
- Custom games: add/remove them, make your own achievements, time sessions
- activity feed on the left showing what you and your friends are playing
- Friends list on the right with whos online


how to run it
-------------
    pip install requests
    python main.py

tkinter and sqlite3 already come with python so requests is the only thing to install.

You need a Steam Web API key (get one at https://steamcommunity.com/dev) and your
17 digit steam id.


How its split up
----------------
main.py                    starts the app, switches between login and library
config.py                  Settings (db file, steam url, how often stuff refreshes)
steam_api.py               all the requests to the Steam API
database.py                all the SQLite stuff
algorithms.py              Binary search + merge sort
utils.py                   hashing and formatting playtime/dates
ui/login_frame.py          Login screen
ui/library_frame.py        main library screen
ui/achievements_frame.py   achievements screen for steam games
ui/custom_game_window.py   Popup for custom games + the stopwatch

the screens never touch the database or steam directly, They just call functions
from database.py and steam_api.py. Originally it was all one massive file so i
split it up to make it easier to work on.


how the steam stuff works
-------------------------
The steam web api is a REST api, so basically every type of data has its own url
(like GetOwnedGames gives you someones games). steam_api.py sends a GET request to
that url with the api key and Steam ID, and steam sends back JSON which turns into
python dicts. If the key is wrong Steam sends back a 401/403 and the app shows an
error.
