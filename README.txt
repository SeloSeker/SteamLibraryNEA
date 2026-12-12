Steam Game Library
==================

started this as my a level computer science NEA. its a desktop app (python + tkinter)
that shows your whole steam library, playtime and achievements in one place, and you
can add your own non steam games too with achievements and a stopwatch to track
how long you play them.


what it does
------------
- log in with your steam api key + steam id (the key gets hashed with PBKDF2, never
  saved as plain text)
- shows all your games with total playtime and total achievements
- search games/achievements (wrote my own binary search for this)
- sort by name, playtime or last played (my own merge sort)
- click a steam game to see your achievements + which friends have them too
- custom games: add/remove them, make your own achievements, time sessions
- activity feed on the left showing what you and your friends are playing
- friends list on the right with whos online


how to run it
-------------
    pip install -r requirements.txt
    python main.py

you need a steam web api key (get one at https://steamcommunity.com/dev) and your
17 digit steam id.


how its split up
----------------
main.py                    starts the app, switches between login and library
config.py                  settings (db file, steam url, how often stuff refreshes)
steam_api.py               all the requests to the steam api
database.py                all the sqlite stuff
algorithms.py              binary search + merge sort
utils.py                   hashing and formatting playtime/dates
ui/login_frame.py          login screen
ui/library_frame.py        main library screen
ui/achievements_frame.py   achievements screen for steam games
ui/custom_game_window.py   popup for custom games + the stopwatch

the screens never touch the database or steam directly, they just call functions
from database.py and steam_api.py. originally it was all one massive file so i
split it up to make it easier to work on.


how the steam stuff works
-------------------------
the steam web api is a REST api, so basically every type of data has its own url
(like GetOwnedGames gives you someones games). steam_api.py sends a GET request to
that url with the api key and steam id, and steam sends back json which turns into
python dicts. if the key is wrong steam sends back a 401/403 and the app shows an
error.
